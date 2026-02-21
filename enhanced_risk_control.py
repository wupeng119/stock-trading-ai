"""
增强风控系统
- 动态止损止盈（基于ATR）
- 凯利公式仓位管理
- 多级风险预警
"""

import numpy as np
import pandas as pd
import logging
from typing import Dict, List, Tuple, Optional
from datetime import datetime
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class Position:
    """持仓数据类"""
    symbol: str
    quantity: int
    entry_price: float
    entry_time: datetime
    current_price: float = 0
    stop_loss: float = 0
    take_profit: float = 0
    trailing_stop: float = 0
    highest_price: float = 0


class EnhancedRiskController:
    """增强风控系统"""

    def __init__(self, config: Dict = None):
        self.config = config or {}

        # 仓位限制
        self.max_total_position = self.config.get('max_total_position', 0.7)
        self.max_single_position = self.config.get('max_single_position', 0.1)
        self.min_cash_reserve = self.config.get('min_cash_reserve', 0.1)

        # 止损止盈
        self.default_stop_loss = self.config.get('stop_loss', 0.05)
        self.default_take_profit = self.config.get('take_profit', 0.15)
        self.use_dynamic_stop = self.config.get('use_dynamic_stop', True)
        self.atr_stop_multiplier = self.config.get('atr_stop_multiplier', 2.0)
        self.atr_profit_multiplier = self.config.get('atr_profit_multiplier', 4.0)

        # 移动止损
        self.use_trailing_stop = self.config.get('use_trailing_stop', True)
        self.trailing_stop_activation = self.config.get('trailing_stop_activation', 0.05)
        self.trailing_stop_distance = self.config.get('trailing_stop_distance', 0.03)

        # 风险预警阈值
        self.warning_thresholds = {
            'single_loss': 0.03,      # 单笔亏损3%预警
            'daily_loss': 0.05,       # 日亏损5%预警
            'total_loss': 0.10,       # 总亏损10%预警
            'max_drawdown': 0.15,     # 最大回撤15%预警
        }

        # 状态
        self.positions: Dict[str, Position] = {}
        self.daily_pnl = 0
        self.total_pnl = 0
        self.peak_value = 0
        self.alerts = []

        logger.info("增强风控系统初始化完成")

    def check_pre_trade(self, order: Dict, account: Dict) -> Tuple[bool, str]:
        """
        事前风控检查

        参数:
            order: {'symbol': str, 'side': str, 'quantity': int, 'price': float}
            account: {'cash': float, 'total_value': float, 'positions': list}

        返回:
            (是否通过, 原因)
        """
        symbol = order['symbol']
        side = order['side']
        quantity = order['quantity']
        price = order['price']
        order_value = quantity * price

        cash = account['cash']
        total_value = account['total_value']
        current_positions = account.get('positions', [])

        # 1. 资金检查
        if side == 'buy':
            if order_value > cash * (1 - self.min_cash_reserve):
                return False, f"资金不足: 需要{order_value:.2f}, 可用{cash * (1 - self.min_cash_reserve):.2f}"

        # 2. 单笔仓位检查
        position_ratio = order_value / total_value
        if position_ratio > self.max_single_position:
            return False, f"单笔仓位过大: {position_ratio:.1%} > {self.max_single_position:.1%}"

        # 3. 总仓位检查
        if side == 'buy':
            current_position_value = sum(p.get('market_value', 0) for p in current_positions)
            new_total_ratio = (current_position_value + order_value) / total_value
            if new_total_ratio > self.max_total_position:
                return False, f"总仓位过大: {new_total_ratio:.1%} > {self.max_total_position:.1%}"

        # 4. 风险状态检查
        if self.daily_pnl / total_value < -self.warning_thresholds['daily_loss']:
            return False, f"日亏损超限: {self.daily_pnl / total_value:.1%}"

        return True, "通过"

    def calculate_position_size_kelly(self, win_rate: float, win_loss_ratio: float,
                                       capital: float, price: float) -> int:
        """
        凯利公式计算仓位

        参数:
            win_rate: 胜率
            win_loss_ratio: 盈亏比
            capital: 可用资金
            price: 股票价格

        返回:
            建议买入数量
        """
        # 凯利公式: f = (p * b - q) / b
        # p = 胜率, q = 1-p, b = 盈亏比
        p = win_rate
        q = 1 - p
        b = win_loss_ratio

        kelly_fraction = (p * b - q) / b if b > 0 else 0

        # 限制凯利比例（半凯利更保守）
        kelly_fraction = max(0, min(kelly_fraction * 0.5, self.max_single_position))

        # 计算金额和数量
        position_value = capital * kelly_fraction
        quantity = int(position_value / price / 100) * 100  # 整百股

        logger.info(f"凯利仓位: 胜率={win_rate:.1%}, 盈亏比={win_loss_ratio:.2f}, "
                   f"凯利比例={kelly_fraction:.1%}, 数量={quantity}")

        return quantity

    def calculate_dynamic_stop_loss(self, entry_price: float, atr: float) -> float:
        """
        计算动态止损价（基于ATR）

        参数:
            entry_price: 入场价格
            atr: ATR值

        返回:
            止损价格
        """
        if not self.use_dynamic_stop or atr <= 0:
            return entry_price * (1 - self.default_stop_loss)

        # ATR止损
        atr_stop = entry_price - self.atr_stop_multiplier * atr

        # 限制止损范围
        min_stop = entry_price * (1 - 0.10)  # 最大止损10%
        max_stop = entry_price * (1 - 0.02)  # 最小止损2%

        stop_price = max(min_stop, min(atr_stop, max_stop))

        logger.info(f"动态止损: 入场={entry_price:.2f}, ATR={atr:.2f}, 止损={stop_price:.2f}")

        return stop_price

    def calculate_dynamic_take_profit(self, entry_price: float, atr: float) -> float:
        """
        计算动态止盈价（基于ATR）

        参数:
            entry_price: 入场价格
            atr: ATR值

        返回:
            止盈价格
        """
        if not self.use_dynamic_stop or atr <= 0:
            return entry_price * (1 + self.default_take_profit)

        # ATR止盈
        atr_profit = entry_price + self.atr_profit_multiplier * atr

        # 限制止盈范围
        min_profit = entry_price * (1 + 0.05)  # 最小止盈5%
        max_profit = entry_price * (1 + 0.30)  # 最大止盈30%

        profit_price = max(min_profit, min(atr_profit, max_profit))

        logger.info(f"动态止盈: 入场={entry_price:.2f}, ATR={atr:.2f}, 止盈={profit_price:.2f}")

        return profit_price

    def update_trailing_stop(self, position: Position) -> float:
        """
        更新移动止损

        参数:
            position: 持仓对象

        返回:
            新的止损价格
        """
        if not self.use_trailing_stop:
            return position.stop_loss

        current_price = position.current_price
        entry_price = position.entry_price
        highest_price = max(position.highest_price, current_price)

        # 更新最高价
        position.highest_price = highest_price

        # 计算收益率
        profit_rate = (current_price - entry_price) / entry_price

        # 激活移动止损
        if profit_rate >= self.trailing_stop_activation:
            # 移动止损价 = 最高价 * (1 - 回撤距离)
            trailing_stop = highest_price * (1 - self.trailing_stop_distance)

            # 只能上移，不能下移
            if trailing_stop > position.stop_loss:
                position.trailing_stop = trailing_stop
                logger.info(f"{position.symbol} 移动止损更新: {position.stop_loss:.2f} -> {trailing_stop:.2f}")
                return trailing_stop

        return position.stop_loss

    def check_position(self, position: Position) -> Dict:
        """
        检查持仓风险

        参数:
            position: 持仓对象

        返回:
            {'action': 'hold'/'close', 'reason': str, 'alert_level': int}
        """
        current_price = position.current_price
        entry_price = position.entry_price
        stop_loss = position.trailing_stop if position.trailing_stop > 0 else position.stop_loss
        take_profit = position.take_profit

        # 计算收益率
        pnl_rate = (current_price - entry_price) / entry_price

        result = {
            'action': 'hold',
            'reason': '',
            'alert_level': 0,
            'pnl_rate': pnl_rate
        }

        # 1. 止损检查
        if current_price <= stop_loss:
            result['action'] = 'close'
            result['reason'] = f'触发止损: 当前{current_price:.2f} <= 止损{stop_loss:.2f}'
            result['alert_level'] = 2
            return result

        # 2. 止盈检查
        if current_price >= take_profit:
            result['action'] = 'close'
            result['reason'] = f'触发止盈: 当前{current_price:.2f} >= 止盈{take_profit:.2f}'
            result['alert_level'] = 1
            return result

        # 3. 更新移动止损
        self.update_trailing_stop(position)

        # 4. 预警检查
        if pnl_rate < -self.warning_thresholds['single_loss']:
            result['alert_level'] = 1
            result['reason'] = f'单笔亏损预警: {pnl_rate:.1%}'

        return result

    def add_position(self, symbol: str, quantity: int, entry_price: float,
                     atr: float = None) -> Position:
        """添加持仓"""
        stop_loss = self.calculate_dynamic_stop_loss(entry_price, atr or 0)
        take_profit = self.calculate_dynamic_take_profit(entry_price, atr or 0)

        position = Position(
            symbol=symbol,
            quantity=quantity,
            entry_price=entry_price,
            entry_time=datetime.now(),
            current_price=entry_price,
            stop_loss=stop_loss,
            take_profit=take_profit,
            highest_price=entry_price
        )

        self.positions[symbol] = position
        logger.info(f"添加持仓: {symbol}, 数量={quantity}, 入场={entry_price:.2f}, "
                   f"止损={stop_loss:.2f}, 止盈={take_profit:.2f}")

        return position

    def remove_position(self, symbol: str, exit_price: float) -> float:
        """移除持仓，返回盈亏"""
        if symbol not in self.positions:
            return 0

        position = self.positions[symbol]
        pnl = (exit_price - position.entry_price) * position.quantity

        self.daily_pnl += pnl
        self.total_pnl += pnl

        del self.positions[symbol]

        logger.info(f"平仓: {symbol}, 盈亏={pnl:.2f}")

        return pnl

    def update_prices(self, prices: Dict[str, float]):
        """更新持仓价格"""
        for symbol, price in prices.items():
            if symbol in self.positions:
                self.positions[symbol].current_price = price

    def get_risk_report(self, total_value: float) -> Dict:
        """生成风险报告"""
        # 计算回撤
        if total_value > self.peak_value:
            self.peak_value = total_value
        drawdown = (self.peak_value - total_value) / self.peak_value if self.peak_value > 0 else 0

        # 持仓统计
        position_value = sum(p.quantity * p.current_price for p in self.positions.values())
        position_ratio = position_value / total_value if total_value > 0 else 0

        # 盈亏统计
        unrealized_pnl = sum(
            (p.current_price - p.entry_price) * p.quantity
            for p in self.positions.values()
        )

        report = {
            'timestamp': datetime.now().isoformat(),
            'total_value': total_value,
            'position_value': position_value,
            'position_ratio': position_ratio,
            'cash_ratio': 1 - position_ratio,
            'daily_pnl': self.daily_pnl,
            'total_pnl': self.total_pnl,
            'unrealized_pnl': unrealized_pnl,
            'drawdown': drawdown,
            'position_count': len(self.positions),
            'alerts': self.alerts[-10:],  # 最近10条预警
        }

        # 风险等级
        if drawdown > self.warning_thresholds['max_drawdown']:
            report['risk_level'] = 'HIGH'
        elif drawdown > self.warning_thresholds['daily_loss']:
            report['risk_level'] = 'MEDIUM'
        else:
            report['risk_level'] = 'LOW'

        return report

    def reset_daily(self):
        """重置日统计"""
        self.daily_pnl = 0
        self.alerts = []


def main():
    """测试风控系统"""
    print("=" * 60)
    print("增强风控系统测试")
    print("=" * 60)

    # 创建风控器
    rc = EnhancedRiskController({
        'max_total_position': 0.7,
        'max_single_position': 0.1,
        'use_dynamic_stop': True,
        'use_trailing_stop': True,
    })

    # 测试凯利仓位
    quantity = rc.calculate_position_size_kelly(
        win_rate=0.6,
        win_loss_ratio=2.0,
        capital=100000,
        price=10.0
    )
    print(f"凯利仓位: {quantity} 股")

    # 测试动态止损止盈
    entry_price = 10.0
    atr = 0.3
    stop_loss = rc.calculate_dynamic_stop_loss(entry_price, atr)
    take_profit = rc.calculate_dynamic_take_profit(entry_price, atr)
    print(f"动态止损: {stop_loss:.2f}, 动态止盈: {take_profit:.2f}")

    # 测试事前风控
    order = {'symbol': '600000', 'side': 'buy', 'quantity': 1000, 'price': 10.0}
    account = {'cash': 100000, 'total_value': 100000, 'positions': []}
    passed, reason = rc.check_pre_trade(order, account)
    print(f"事前风控: {passed}, {reason}")

    # 添加持仓
    position = rc.add_position('600000', 1000, 10.0, atr=0.3)

    # 模拟价格变动
    position.current_price = 10.5
    result = rc.check_position(position)
    print(f"持仓检查: {result}")

    # 风险报告
    report = rc.get_risk_report(100000)
    print(f"风险等级: {report['risk_level']}")

    print("\n测试完成!")


if __name__ == '__main__':
    main()
