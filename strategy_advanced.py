"""
量化交易系统 - 高级策略模块
提供更复杂的交易策略和策略组合功能

新增策略:
1. RSI策略 - 相对强弱指标
2. 均值回归策略 - 统计套利
3. 多因子策略 - 综合多个指标
4. 自适应策略 - 根据市场状态动态调整
5. 策略组合管理器 - 多策略组合
"""

import backtrader as bt
import logging
import numpy as np
from collections import deque
import config

# 配置日志
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format=config.LOG_FORMAT,
    datefmt=config.LOG_DATE_FORMAT
)
logger = logging.getLogger(__name__)


class RSIStrategy(bt.Strategy):
    """
    RSI策略 - 相对强弱指标策略

    原理:
    - RSI < 30: 超卖，买入信号
    - RSI > 70: 超买，卖出信号
    - 结合趋势过滤，避免逆势交易

    适用场景: 震荡市场
    """

    params = (
        ('rsi_period', 14),           # RSI周期
        ('rsi_oversold', 30),         # 超卖阈值
        ('rsi_overbought', 70),       # 超买阈值
        ('ma_filter_period', 50),     # 趋势过滤均线周期
        ('stop_loss', 0.05),          # 止损5%
        ('take_profit', 0.10),        # 止盈10%
        ('max_position', 0.30),       # 最大仓位30%
        ('printlog', True),
    )

    def __init__(self):
        """初始化策略"""
        self.dataclose = self.datas[0].close
        self.order = None
        self.buy_price = None

        # RSI指标
        self.rsi = bt.indicators.RSI(
            self.dataclose,
            period=self.params.rsi_period
        )

        # 趋势过滤均线
        self.ma_filter = bt.indicators.SimpleMovingAverage(
            self.dataclose,
            period=self.params.ma_filter_period
        )

        # ATR用于动态止损
        self.atr = bt.indicators.ATR(self.datas[0], period=14)

    def notify_order(self, order):
        """订单状态通知"""
        if order.status in [order.Submitted, order.Accepted]:
            return

        if order.status in [order.Completed]:
            if order.isbuy():
                self.buy_price = order.executed.price
                self.buy_comm = order.executed.comm
                self.log(f'买入执行, 价格: {order.executed.price:.2f}, '
                        f'成本: {order.executed.value:.2f}, '
                        f'手续费: {order.executed.comm:.2f}')
            else:
                self.log(f'卖出执行, 价格: {order.executed.price:.2f}, '
                        f'成本: {order.executed.value:.2f}, '
                        f'手续费: {order.executed.comm:.2f}')

        self.order = None

    def next(self):
        """策略主逻辑"""
        if self.order:
            return

        # 获取当前仓位
        position_size = self.position.size
        current_value = self.broker.getvalue()

        # 持仓时检查止损止盈
        if position_size > 0:
            pnl_pct = (self.dataclose[0] - self.buy_price) / self.buy_price

            # 止损
            if pnl_pct <= -self.params.stop_loss:
                self.log(f'止损卖出, 亏损: {pnl_pct*100:.2f}%')
                self.order = self.sell()
                return

            # 止盈
            if pnl_pct >= self.params.take_profit:
                self.log(f'止盈卖出, 盈利: {pnl_pct*100:.2f}%')
                self.order = self.sell()
                return

            # RSI超买卖出
            if self.rsi[0] > self.params.rsi_overbought:
                self.log(f'RSI超买卖出, RSI: {self.rsi[0]:.2f}')
                self.order = self.sell()
                return

        # 无仓位时检查买入信号
        else:
            # RSI超卖 + 价格在均线上方（趋势过滤）
            if (self.rsi[0] < self.params.rsi_oversold and
                self.dataclose[0] > self.ma_filter[0]):

                # 计算买入数量
                position_value = current_value * self.params.max_position
                size = int(position_value / self.dataclose[0] / 100) * 100

                if size > 0:
                    self.log(f'RSI超卖买入, RSI: {self.rsi[0]:.2f}, '
                            f'价格: {self.dataclose[0]:.2f}')
                    self.order = self.buy(size=size)

    def log(self, txt, dt=None):
        """日志输出"""
        if self.params.printlog:
            dt = dt or self.datas[0].datetime.date(0)
            logger.info(f'[{dt.isoformat()}] {txt}')


class MultiFactorStrategy(bt.Strategy):
    """
    多因子策略 - 综合多个技术指标

    因子:
    1. 趋势因子: MA交叉
    2. 动量因子: RSI
    3. 波动因子: ATR
    4. 成交量因子: 成交量放大

    评分系统:
    - 每个因子给出信号得分 (-1, 0, 1)
    - 总分 >= 2: 买入
    - 总分 <= -2: 卖出

    适用场景: 全市场环境
    """

    params = (
        ('ma_short', 10),             # 短期均线
        ('ma_long', 20),              # 长期均线
        ('rsi_period', 14),           # RSI周期
        ('rsi_low', 40),              # RSI低位
        ('rsi_high', 60),             # RSI高位
        ('volume_period', 20),        # 成交量均线周期
        ('volume_threshold', 1.5),    # 成交量阈值
        ('score_threshold', 2),       # 买入得分阈值
        ('stop_loss', 0.06),          # 止损6%
        ('take_profit', 0.12),        # 止盈12%
        ('max_position', 0.35),       # 最大仓位35%
        ('printlog', True),
    )

    def __init__(self):
        """初始化策略"""
        self.dataclose = self.datas[0].close
        self.volume = self.datas[0].volume
        self.order = None
        self.buy_price = None

        # 趋势因子: 均线
        self.ma_short = bt.indicators.SMA(self.dataclose, period=self.params.ma_short)
        self.ma_long = bt.indicators.SMA(self.dataclose, period=self.params.ma_long)

        # 动量因子: RSI
        self.rsi = bt.indicators.RSI(self.dataclose, period=self.params.rsi_period)

class MeanReversionStrategy(bt.Strategy):
    """
    均值回归策略 - 统计套利策略

    原理:
    - 计算价格偏离均值的标准差
    - 当价格偏离超过阈值时，预期回归均值
    - 买入: 价格低于均值-2σ
    - 卖出: 价格高于均值+2σ 或回归到均值

    适用场景: 震荡市场，横盘整理
    """

    params = (
        ('period', 20),               # 均值计算周期
        ('devfactor', 2.0),           # 标准差倍数
        ('exit_devfactor', 0.5),      # 出场标准差倍数
        ('stop_loss', 0.08),          # 止损8%
        ('max_position', 0.40),       # 最大仓位40%
        ('printlog', True),
    )

    def __init__(self):
        """初始化策略"""
        self.dataclose = self.datas[0].close
        self.order = None
        self.buy_price = None

        # 移动平均线
        self.sma = bt.indicators.SimpleMovingAverage(
            self.dataclose,
            period=self.params.period
        )

        # 标准差
        self.stddev = bt.indicators.StandardDeviation(
            self.dataclose,
            period=self.params.period
        )

        # 计算上下轨
        self.upper_band = self.sma + self.stddev * self.params.devfactor
        self.lower_band = self.sma - self.stddev * self.params.devfactor
        self.exit_upper = self.sma + self.stddev * self.params.exit_devfactor
        self.exit_lower = self.sma - self.stddev * self.params.exit_devfactor

    def notify_order(self, order):
        """订单状态通知"""
        if order.status in [order.Completed]:
            if order.isbuy():
                self.buy_price = order.executed.price
                self.log(f'买入执行, 价格: {order.executed.price:.2f}')
            else:
                self.log(f'卖出执行, 价格: {order.executed.price:.2f}')
        self.order = None

    def next(self):
        """策略主逻辑"""
        if self.order:
            return

        position_size = self.position.size
        current_value = self.broker.getvalue()

        # 持仓时检查出场条件
        if position_size > 0:
            pnl_pct = (self.dataclose[0] - self.buy_price) / self.buy_price

            # 止损
            if pnl_pct <= -self.params.stop_loss:
                self.log(f'止损卖出, 亏损: {pnl_pct*100:.2f}%')
                self.order = self.sell()
                return

            # 价格回归到均值附近或超过上轨
            if (self.dataclose[0] >= self.exit_upper[0] or
                self.dataclose[0] >= self.upper_band[0]):
                self.log(f'均值回归卖出, 价格: {self.dataclose[0]:.2f}, '
                        f'均值: {self.sma[0]:.2f}')
                self.order = self.sell()
                return

        # 无仓位时检查买入信号
        else:
            # 价格跌破下轨，预期回归
            if self.dataclose[0] < self.lower_band[0]:
                position_value = current_value * self.params.max_position
                size = int(position_value / self.dataclose[0] / 100) * 100

                if size > 0:
                    deviation = (self.dataclose[0] - self.sma[0]) / self.stddev[0]
                    self.log(f'均值回归买入, 价格: {self.dataclose[0]:.2f}, '
                            f'均值: {self.sma[0]:.2f}, 偏离: {deviation:.2f}σ')
                    self.order = self.buy(size=size)

    def log(self, txt, dt=None):
        """日志输出"""
        if self.params.printlog:
            dt = dt or self.datas[0].datetime.date(0)
            logger.info(f'[{dt.isoformat()}] {txt}')


class MultiFactorStrategy(bt.Strategy):
    """
    多因子策略 - 综合多个技术指标

    因子:
    1. 趋势因子: MA交叉
    2. 动量因子: RSI
    3. 波动因子: ATR
    4. 成交量因子: 成交量放大

    评分系统:
    - 每个因子给出信号得分 (-1, 0, 1)
    - 总分 >= 2: 买入
    - 总分 <= -2: 卖出

    适用场景: 全市场环境
    """

    params = (
        ('ma_short', 10),             # 短期均线
        ('ma_long', 20),              # 长期均线
        ('rsi_period', 14),           # RSI周期
        ('rsi_low', 40),              # RSI低位
        ('rsi_high', 60),             # RSI高位
        ('volume_period', 20),        # 成交量均线周期
        ('volume_threshold', 1.5),    # 成交量阈值
        ('score_threshold', 2),       # 买入得分阈值
        ('stop_loss', 0.06),          # 止损6%
        ('take_profit', 0.12),        # 止盈12%
        ('max_position', 0.35),       # 最大仓位35%
        ('printlog', True),
    )

    def __init__(self):
        """初始化策略"""
        self.dataclose = self.datas[0].close
        self.volume = self.datas[0].volume
        self.order = None
        self.buy_price = None

        # 趋势因子: 均线
        self.ma_short = bt.indicators.SMA(self.dataclose, period=self.params.ma_short)
        self.ma_long = bt.indicators.SMA(self.dataclose, period=self.params.ma_long)

        # 动量因子: RSI
        self.rsi = bt.indicators.RSI(self.dataclose, period=self.params.rsi_period)



        # 波动因子: ATR
        self.atr = bt.indicators.ATR(self.datas[0], period=14)

        # 成交量因子
        self.volume_ma = bt.indicators.SMA(self.volume, period=self.params.volume_period)

    def calculate_score(self):
        """计算多因子得分"""
        score = 0

        # 趋势因子得分
        if self.ma_short[0] > self.ma_long[0]:
            score += 1
        elif self.ma_short[0] < self.ma_long[0]:
            score -= 1

        # 动量因子得分
        if self.rsi[0] < self.params.rsi_low:
            score += 1
        elif self.rsi[0] > self.params.rsi_high:
            score -= 1

        # 成交量因子得分
        if self.volume[0] > self.volume_ma[0] * self.params.volume_threshold:
            score += 1
        elif self.volume[0] < self.volume_ma[0]:
            score -= 1

        return score

    def notify_order(self, order):
        """订单状态通知"""
        if order.status in [order.Completed]:
            if order.isbuy():
                self.buy_price = order.executed.price
                self.log(f'买入执行, 价格: {order.executed.price:.2f}')
            else:
                self.log(f'卖出执行, 价格: {order.executed.price:.2f}')
        self.order = None

    def next(self):
        """策略主逻辑"""
        if self.order:
            return

        position_size = self.position.size
        current_value = self.broker.getvalue()

        # 持仓时检查出场条件
        if position_size > 0:
            pnl_pct = (self.dataclose[0] - self.buy_price) / self.buy_price

            # 止损
            if pnl_pct <= -self.params.stop_loss:
                self.log(f'止损卖出, 亏损: {pnl_pct*100:.2f}%')
                self.order = self.sell()
                return

            # 止盈
            if pnl_pct >= self.params.take_profit:
                self.log(f'止盈卖出, 盈利: {pnl_pct*100:.2f}%')
                self.order = self.sell()
                return

            # 计算得分，决定是否卖出
            score = self.calculate_score()
            if score <= -self.params.score_threshold:
                self.log(f'多因子卖出信号, 得分: {score}')
                self.order = self.sell()
                return

        # 无仓位时检查买入信号
        else:
            score = self.calculate_score()
            if score >= self.params.score_threshold:
                position_value = current_value * self.params.max_position
                size = int(position_value / self.dataclose[0] / 100) * 100

                if size > 0:
                    self.log(f'多因子买入信号, 得分: {score}, 价格: {self.dataclose[0]:.2f}')
                    self.order = self.buy(size=size)

    def log(self, txt, dt=None):
        """日志输出"""
        if self.params.printlog:
            dt = dt or self.datas[0].datetime.date(0)
            logger.info(f'[{dt.isoformat()}] {txt}')


# ==================== 策略工厂函数 ====================

def get_advanced_strategy(strategy_name):
    """
    获取高级策略类

    参数:
        strategy_name: 策略名称

    返回:
        策略类
    """
    strategies = {
        'rsi': RSIStrategy,
        'mean_reversion': MeanReversionStrategy,
        'multi_factor': MultiFactorStrategy,
    }

    return strategies.get(strategy_name, RSIStrategy)


# ==================== 测试代码 ====================
if __name__ == '__main__':
    import sys
    import io

    # 设置UTF-8编码
    if sys.platform == 'win32':
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

    print("=" * 60)
    print("高级策略模块测试")
    print("=" * 60)

    print("\n可用高级策略:")
    print("1. rsi - RSI相对强弱指标策略（震荡市）")
    print("2. mean_reversion - 均值回归策略（横盘整理）")
    print("3. multi_factor - 多因子综合策略（全市场）")

    print("\n策略特点:")
    print("- RSI策略: 超买超卖判断 + 趋势过滤")
    print("- 均值回归: 统计套利 + 标准差判断")
    print("- 多因子策略: 综合评分 + 多维度判断")

    print("\n✓ 高级策略模块加载成功")
