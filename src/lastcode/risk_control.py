"""
量化交易系统 - 风险控制模块
提供 RiskControlSystem 类，实现事前/事中/事后全流程风控
"""

import pandas as pd
import numpy as np
from datetime import datetime
from config import Config
from utils import logger


class RiskControlSystem:
    """风险控制系统"""

    def __init__(self):
        self.max_position_per_trade = Config.RISK_CONTROL['max_position_per_trade']
        self.max_total_position = Config.RISK_CONTROL['max_total_position']
        self.single_stop_loss = Config.RISK_CONTROL['single_position_stop_loss']
        self.account_stop_loss = Config.RISK_CONTROL['account_stop_loss']
        self.initial_capital = Config.INITIAL_CAPITAL
        self.alerts = []
        logger.info("风险控制系统初始化完成")

    def pre_trade_check(self, symbol: str, price: float,
                        shares: int, action: str) -> tuple:
        """事前风控检查，返回 (是否通过, 原因)"""
        if action == 'buy':
            trade_amount = price * shares
            max_allowed = self.initial_capital * self.max_position_per_trade
            if trade_amount > max_allowed * 2:
                return False, f"单笔交易金额 {trade_amount:.0f} 超过限制 {max_allowed * 2:.0f}"
            if shares <= 0:
                return False, "交易数量必须大于0"
            if price <= 0:
                return False, "价格必须大于0"
        elif action == 'sell':
            if shares <= 0:
                return False, "卖出数量必须大于0"
        return True, "风控检查通过"

    def during_trade_monitor(self, positions: dict, prices: dict) -> list:
        """事中风控监控，返回风控事件列表"""
        events = []
        total_value = 0
        total_cost = 0

        for symbol, pos in positions.items():
            current_price = prices.get(symbol, 0)
            qty = pos.get('quantity', 0)
            avg_price = pos.get('avg_price', 0)

            if avg_price <= 0 or qty <= 0:
                continue

            market_value = current_price * qty
            cost_value = avg_price * qty
            total_value += market_value
            total_cost += cost_value

            # 单标的止损检查
            pnl_pct = (current_price - avg_price) / avg_price
            if pnl_pct <= -self.single_stop_loss:
                events.append({
                    'type': 'single_position_stop_loss',
                    'symbol': symbol,
                    'current_price': current_price,
                    'avg_price': avg_price,
                    'loss_pct': pnl_pct,
                    'action': f'建议平仓 {symbol}，浮亏 {pnl_pct*100:.1f}%',
                })

        # 账户总浮亏检查
        if total_cost > 0:
            account_pnl = (total_value - total_cost) / self.initial_capital
            if account_pnl <= -self.account_stop_loss:
                events.append({
                    'type': 'max_drawdown_reached',
                    'loss_pct': account_pnl,
                    'action': '账户浮亏超限，建议停止交易',
                })
            elif account_pnl <= -0.10:
                events.append({
                    'type': 'account_floating_loss',
                    'loss_pct': account_pnl,
                    'action': f'账户浮亏 {account_pnl*100:.1f}%，建议减仓',
                })

        return events

    def post_trade_analysis(self, trades: list, daily: bool = True) -> dict:
        """事后风控分析"""
        report = {
            'report_type': '日报' if daily else '周报',
            'time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'total_trades': len(trades),
            'risk_events': len(self.alerts),
        }
        if trades:
            buy_count = sum(1 for t in trades if t.get('action') == 'buy')
            sell_count = sum(1 for t in trades if t.get('action') in ('sell', 'stop_loss', 'take_profit'))
            report['buy_count'] = buy_count
            report['sell_count'] = sell_count
        logger.info(f"风控{report['report_type']}已生成，交易数: {len(trades)}")
        return report

    def generate_risk_report(self, report_type: str = "system_check") -> dict:
        """生成风险报告"""
        report = {
            'report_type': report_type,
            'time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'risk_level': '低',
            'max_position_per_trade': f"{self.max_position_per_trade*100}%",
            'max_total_position': f"{self.max_total_position*100}%",
            'single_stop_loss': f"{self.single_stop_loss*100}%",
            'account_stop_loss': f"{self.account_stop_loss*100}%",
            'alerts_count': len(self.alerts),
        }
        logger.info(f"风险报告已生成，风险等级: {report['risk_level']}")
        return report
