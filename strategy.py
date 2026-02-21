"""
量化交易系统 - 策略逻辑模块
策略类型：均线交叉 + 成交量验证的趋势跟踪策略

开仓条件：
1. 5日均线上穿20日均线（金叉）
2. 当日成交量 > 5日平均成交量的1.2倍

平仓条件（满足任一即平仓）：
1. 浮亏达到5%（止损）
2. 5日均线下穿20日均线（死叉）
3. 浮盈达到15%（止盈）

仓位管理：
- 单次开仓不超过总资金的5%
- 总仓位不超过70%
- 浮盈10%时可加仓
"""

import backtrader as bt
import logging
import config

# 配置日志
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format=config.LOG_FORMAT,
    datefmt=config.LOG_DATE_FORMAT
)
logger = logging.getLogger(__name__)


class BaseStrategy(bt.Strategy):
    """策略基类 - 提取公共代码"""

    # 通用参数
    params = (
        ('stop_loss', config.STOP_LOSS_PCT),
        ('take_profit', config.TAKE_PROFIT_PCT),
        ('max_single_position', config.MAX_SINGLE_POSITION),
        ('max_total_position', config.MAX_TOTAL_POSITION),
        ('profit_add_position', config.PROFIT_ADD_POSITION),
        ('printlog', True),
    )

    def __init__(self):
        """初始化基类"""
        self.dataclose = self.datas[0].close
        self.dataopen = self.datas[0].open
        self.datahigh = self.datas[0].high
        self.datalow = self.datas[0].low
        self.volume = self.datas[0].volume

        # ATR指标（用于动态止损）
        self.atr = bt.indicators.ATR(self.datas[0], period=config.ATR_PERIOD)

        # 订单和持仓状态
        self.order = None
        self.buy_price = None
        self.buy_comm = None
        self.trailing_stop_price = None

        # 交易统计
        self.trade_count = 0
        self.win_count = 0
        self.loss_count = 0

        # 子类初始化指标
        self._init_indicators()

    def _init_indicators(self):
        """子类实现：初始化策略特定指标"""
        pass

    def _check_open_signals(self) -> bool:
        """子类实现：检测开仓信号，返回True表示应该开仓"""
        return False

    def _check_close_signals(self) -> bool:
        """子类实现：检测平仓信号，返回True表示应该平仓"""
        return False

    def log(self, txt, dt=None, do_print=None):
        """日志输出"""
        if do_print is None:
            do_print = self.params.printlog
        if do_print:
            dt = dt or self.datas[0].datetime.date(0)
            logger.info(f'{dt.isoformat()} - {txt}')

    def notify_order(self, order):
        """订单通知"""
        if order.status in [order.Submitted, order.Accepted]:
            return

        if order.status in [order.Completed]:
            if order.isbuy():
                self.buy_price = order.executed.price
                self.buy_comm = order.executed.comm
                self.log(f'买入执行, 价格: {order.executed.price:.2f}, '
                        f'数量: {order.executed.size:.0f}, '
                        f'手续费: {order.executed.comm:.2f}')
            else:
                self.log(f'卖出执行, 价格: {order.executed.price:.2f}, '
                        f'数量: {order.executed.size:.0f}')
        elif order.status in [order.Canceled, order.Margin, order.Rejected]:
            self.log(f'订单取消/保证金不足/拒绝')

        self.order = None

    def notify_trade(self, trade):
        """交易通知"""
        if not trade.isclosed:
            return

        self.trade_count += 1
        if trade.pnl > 0:
            self.win_count += 1
        else:
            self.loss_count += 1

        self.log(f'交易利润, 毛利: {trade.pnl:.2f}, 净利: {trade.pnlcomm:.2f}')

    def _calculate_position_size(self, current_price, current_value, current_cash):
        """计算开仓数量"""
        max_position_value = current_value * self.params.max_single_position
        available_cash = min(current_cash, max_position_value)
        size = int(available_cash / current_price / config.LOT_SIZE) * config.LOT_SIZE
        return size

    def _get_stop_take_profit_pct(self):
        """获取止损止盈比例（支持动态调整）"""
        if config.USE_DYNAMIC_STOP_LOSS and self.atr[0] > 0 and self.buy_price:
            stop_loss_price = self.buy_price - (self.atr[0] * config.ATR_STOP_MULTIPLIER)
            stop_loss_pct = (self.buy_price - stop_loss_price) / self.buy_price
            stop_loss_pct = max(config.MIN_STOP_LOSS_PCT, min(config.MAX_STOP_LOSS_PCT, stop_loss_pct))

            take_profit_price = self.buy_price + (self.atr[0] * config.ATR_PROFIT_MULTIPLIER)
            take_profit_pct = (take_profit_price - self.buy_price) / self.buy_price
        else:
            stop_loss_pct = self.params.stop_loss
            take_profit_pct = self.params.take_profit
        return stop_loss_pct, take_profit_pct

    def _check_trailing_stop(self, current_price, profit_loss_pct, stop_loss_pct):
        """检查移动止损，返回True表示触发止损"""
        if not config.USE_TRAILING_STOP or profit_loss_pct < config.TRAILING_STOP_ACTIVATION:
            return False

        if self.trailing_stop_price is None:
            self.trailing_stop_price = self.buy_price
            self.log(f'移动止损激活，止损价: {self.trailing_stop_price:.2f}')
        else:
            new_trailing_stop = current_price - (
                self.atr[0] * config.ATR_STOP_MULTIPLIER if config.USE_DYNAMIC_STOP_LOSS
                else current_price * stop_loss_pct
            )
            if new_trailing_stop > self.trailing_stop_price:
                self.trailing_stop_price = new_trailing_stop
                self.log(f'移动止损更新，止损价: {self.trailing_stop_price:.2f}')

        if current_price <= self.trailing_stop_price:
            self.log(f'触发移动止损 (止损价: {self.trailing_stop_price:.2f}), 卖出')
            return True
        return False

    def _check_stop_loss_take_profit(self, profit_loss_pct, stop_loss_pct, take_profit_pct):
        """检查止损止盈，返回 'stop_loss', 'take_profit' 或 None"""
        if profit_loss_pct <= -stop_loss_pct:
            self.log(f'触发止损 ({profit_loss_pct*100:.2f}%, 阈值{stop_loss_pct*100:.1f}%), 卖出')
            return 'stop_loss'
        if profit_loss_pct >= take_profit_pct:
            self.log(f'触发止盈 ({profit_loss_pct*100:.2f}%, 阈值{take_profit_pct*100:.1f}%), 卖出')
            return 'take_profit'
        return None

    def _execute_sell(self, size):
        """执行卖出并重置状态"""
        self.order = self.sell(size=size)
        self.trailing_stop_price = None

    def next(self):
        """每个bar执行的逻辑"""
        if self.order:
            return

        current_price = self.dataclose[0]
        position = self.getposition()

        if position.size > 0:
            # 持仓中 - 检查平仓条件
            profit_loss_pct = (current_price - self.buy_price) / self.buy_price
            stop_loss_pct, take_profit_pct = self._get_stop_take_profit_pct()

            # 移动止损
            if self._check_trailing_stop(current_price, profit_loss_pct, stop_loss_pct):
                self._execute_sell(position.size)
                return

            # 止损止盈
            result = self._check_stop_loss_take_profit(profit_loss_pct, stop_loss_pct, take_profit_pct)
            if result:
                self._execute_sell(position.size)
                return

            # 策略特定平仓信号
            if self._check_close_signals():
                self.log(f'策略信号平仓 (浮动盈亏: {profit_loss_pct*100:.2f}%)')
                self._execute_sell(position.size)
                return
        else:
            # 空仓 - 检查开仓条件
            if self._check_open_signals():
                current_value = self.broker.getvalue()
                current_cash = self.broker.getcash()
                size = self._calculate_position_size(current_price, current_value, current_cash)
                if size > 0:
                    self.log(f'开仓信号, 买入 {size} 份')
                    self.order = self.buy(size=size)


class MACrossStrategy(BaseStrategy):
    """均线交叉策略类"""

    params = (
        ('stop_loss', config.STOP_LOSS_PCT),
        ('take_profit', config.TAKE_PROFIT_PCT),
        ('max_single_position', config.MAX_SINGLE_POSITION),
        ('max_total_position', config.MAX_TOTAL_POSITION),
        ('profit_add_position', config.PROFIT_ADD_POSITION),
        ('printlog', True),
        ('short_period', config.SHORT_MA_PERIOD),
        ('long_period', config.LONG_MA_PERIOD),
        ('volume_period', config.VOLUME_MA_PERIOD),
        ('volume_threshold', config.VOLUME_THRESHOLD),
    )

    def _init_indicators(self):
        """初始化均线交叉指标"""
        self.short_ma = bt.indicators.SimpleMovingAverage(
            self.dataclose, period=self.params.short_period)
        self.long_ma = bt.indicators.SimpleMovingAverage(
            self.dataclose, period=self.params.long_period)
        self.volume_ma = bt.indicators.SimpleMovingAverage(
            self.volume, period=self.params.volume_period)
        self.crossover = bt.indicators.CrossOver(self.short_ma, self.long_ma)

        self.log('均线交叉策略初始化完成')
        self.log(f'参数: MA({self.params.short_period},{self.params.long_period}), '
                f'止损{self.params.stop_loss*100:.1f}%, 止盈{self.params.take_profit*100:.1f}%')

    def _check_open_signals(self):
        """检测开仓信号：金叉 + 成交量放大"""
        if self.crossover[0] > 0:
            if self.volume[0] > self.volume_ma[0] * self.params.volume_threshold:
                self.log(f'均线金叉 + 成交量放大')
                return True
        return False

    def _check_close_signals(self):
        """检测平仓信号：死叉"""
        if self.crossover[0] < 0:
            self.log('均线死叉, 卖出')
            return True
        return False


class BollingerBandsStrategy(BaseStrategy):
    """布林带策略（用于震荡市）"""

    params = (
        ('stop_loss', config.STOP_LOSS_PCT),
        ('take_profit', config.TAKE_PROFIT_PCT),
        ('max_single_position', config.MAX_SINGLE_POSITION),
        ('max_total_position', config.MAX_TOTAL_POSITION),
        ('profit_add_position', config.PROFIT_ADD_POSITION),
        ('printlog', True),
        ('period', 20),
        ('devfactor', 2),
    )

    def _init_indicators(self):
        """初始化布林带指标"""
        self.boll = bt.indicators.BollingerBands(
            self.dataclose, period=self.params.period, devfactor=self.params.devfactor)

        self.log('布林带策略初始化完成')
        self.log(f'参数: 周期{self.params.period}, 标准差{self.params.devfactor}倍')

    def _check_open_signals(self):
        """检测开仓信号：价格触及下轨"""
        if self.dataclose[0] <= self.boll.lines.bot[0]:
            self.log('价格触及下轨, 买入')
            return True
        return False

    def _check_close_signals(self):
        """检测平仓信号：价格触及上轨"""
        if self.dataclose[0] >= self.boll.lines.top[0]:
            self.log('价格触及上轨, 卖出')
            return True
        return False


class MACDStrategy(BaseStrategy):
    """MACD策略（趋势跟踪）"""

    params = (
        ('stop_loss', config.STOP_LOSS_PCT),
        ('take_profit', config.TAKE_PROFIT_PCT),
        ('max_single_position', config.MAX_SINGLE_POSITION),
        ('max_total_position', config.MAX_TOTAL_POSITION),
        ('profit_add_position', config.PROFIT_ADD_POSITION),
        ('printlog', True),
        ('fast', 12),
        ('slow', 26),
        ('signal', 9),
    )

    def _init_indicators(self):
        """初始化MACD指标"""
        self.macd = bt.indicators.MACD(
            self.dataclose,
            period_me1=self.params.fast,
            period_me2=self.params.slow,
            period_signal=self.params.signal)
        self.macd_cross = bt.indicators.CrossOver(self.macd.macd, self.macd.signal)

        self.log('MACD策略初始化完成')
        self.log(f'参数: MACD({self.params.fast},{self.params.slow},{self.params.signal})')

    def _check_open_signals(self):
        """检测开仓信号：MACD金叉"""
        if self.macd_cross[0] > 0:
            self.log('MACD金叉, 买入')
            return True
        return False

    def _check_close_signals(self):
        """检测平仓信号：MACD死叉"""
        if self.macd_cross[0] < 0:
            self.log('MACD死叉, 卖出')
            return True
        return False


class KDJStrategy(BaseStrategy):
    """KDJ策略（超买超卖）"""

    params = (
        ('stop_loss', config.STOP_LOSS_PCT),
        ('take_profit', config.TAKE_PROFIT_PCT),
        ('max_single_position', config.MAX_SINGLE_POSITION),
        ('max_total_position', config.MAX_TOTAL_POSITION),
        ('profit_add_position', config.PROFIT_ADD_POSITION),
        ('printlog', True),
        ('period', 14),
        ('oversold', 20),
        ('overbought', 80),
    )

    def _init_indicators(self):
        """初始化KDJ指标"""
        self.stoch = bt.indicators.Stochastic(
            self.datas[0], period=self.params.period)

        self.log('KDJ策略初始化完成')
        self.log(f'参数: 周期{self.params.period}, 超卖{self.params.oversold}, 超买{self.params.overbought}')

    def _check_open_signals(self):
        """检测开仓信号：K线进入超卖区"""
        if self.stoch.percK[0] < self.params.oversold:
            self.log(f'KDJ超卖({self.stoch.percK[0]:.1f}), 买入')
            return True
        return False

    def _check_close_signals(self):
        """检测平仓信号：K线进入超买区"""
        if self.stoch.percK[0] > self.params.overbought:
            self.log(f'KDJ超买({self.stoch.percK[0]:.1f}), 卖出')
            return True
        return False


class TurtleStrategy(BaseStrategy):
    """海龟策略（趋势突破）"""

    params = (
        ('stop_loss', config.STOP_LOSS_PCT),
        ('take_profit', config.TAKE_PROFIT_PCT),
        ('max_single_position', config.MAX_SINGLE_POSITION),
        ('max_total_position', config.MAX_TOTAL_POSITION),
        ('profit_add_position', config.PROFIT_ADD_POSITION),
        ('printlog', True),
        ('entry_period', 20),
        ('exit_period', 10),
    )

    def _init_indicators(self):
        """初始化海龟指标"""
        self.entry_high = bt.indicators.Highest(self.datahigh, period=self.params.entry_period)
        self.entry_low = bt.indicators.Lowest(self.datalow, period=self.params.entry_period)
        self.exit_high = bt.indicators.Highest(self.datahigh, period=self.params.exit_period)
        self.exit_low = bt.indicators.Lowest(self.datalow, period=self.params.exit_period)

        self.log('海龟策略初始化完成')
        self.log(f'参数: 入场周期{self.params.entry_period}, 出场周期{self.params.exit_period}')

    def _check_open_signals(self):
        """检测开仓信号：突破N日高点"""
        if self.dataclose[0] > self.entry_high[-1]:
            self.log(f'突破{self.params.entry_period}日高点, 买入')
            return True
        return False

    def _check_close_signals(self):
        """检测平仓信号：跌破N日低点"""
        if self.dataclose[0] < self.exit_low[-1]:
            self.log(f'跌破{self.params.exit_period}日低点, 卖出')
            return True
        return False


class RSIStrategy(BaseStrategy):
    """RSI策略（相对强弱）"""

    params = (
        ('stop_loss', config.STOP_LOSS_PCT),
        ('take_profit', config.TAKE_PROFIT_PCT),
        ('max_single_position', config.MAX_SINGLE_POSITION),
        ('max_total_position', config.MAX_TOTAL_POSITION),
        ('profit_add_position', config.PROFIT_ADD_POSITION),
        ('printlog', True),
        ('period', 14),
        ('oversold', 30),
        ('overbought', 70),
    )

    def _init_indicators(self):
        """初始化RSI指标"""
        self.rsi = bt.indicators.RSI(self.dataclose, period=self.params.period)

        self.log('RSI策略初始化完成')
        self.log(f'参数: 周期{self.params.period}, 超卖{self.params.oversold}, 超买{self.params.overbought}')

    def _check_open_signals(self):
        """检测开仓信号：RSI进入超卖区"""
        if self.rsi[0] < self.params.oversold:
            self.log(f'RSI超卖({self.rsi[0]:.1f}), 买入')
            return True
        return False

    def _check_close_signals(self):
        """检测平仓信号：RSI进入超买区"""
        if self.rsi[0] > self.params.overbought:
            self.log(f'RSI超买({self.rsi[0]:.1f}), 卖出')
            return True
        return False


class CCIStrategy(BaseStrategy):
    """CCI策略（顺势指标）"""

    params = (
        ('stop_loss', config.STOP_LOSS_PCT),
        ('take_profit', config.TAKE_PROFIT_PCT),
        ('max_single_position', config.MAX_SINGLE_POSITION),
        ('max_total_position', config.MAX_TOTAL_POSITION),
        ('profit_add_position', config.PROFIT_ADD_POSITION),
        ('printlog', True),
        ('period', 20),
        ('oversold', -100),
        ('overbought', 100),
    )

    def _init_indicators(self):
        """初始化CCI指标"""
        self.cci = bt.indicators.CCI(self.datas[0], period=self.params.period)

        self.log('CCI策略初始化完成')
        self.log(f'参数: 周期{self.params.period}, 超卖{self.params.oversold}, 超买{self.params.overbought}')

    def _check_open_signals(self):
        """检测开仓信号：CCI进入超卖区"""
        if self.cci[0] < self.params.oversold:
            self.log(f'CCI超卖({self.cci[0]:.1f}), 买入')
            return True
        return False

    def _check_close_signals(self):
        """检测平仓信号：CCI进入超买区"""
        if self.cci[0] > self.params.overbought:
            self.log(f'CCI超买({self.cci[0]:.1f}), 卖出')
            return True
        return False


class WilliamsRStrategy(BaseStrategy):
    """威廉指标策略（超买超卖）"""

    params = (
        ('stop_loss', config.STOP_LOSS_PCT),
        ('take_profit', config.TAKE_PROFIT_PCT),
        ('max_single_position', config.MAX_SINGLE_POSITION),
        ('max_total_position', config.MAX_TOTAL_POSITION),
        ('profit_add_position', config.PROFIT_ADD_POSITION),
        ('printlog', True),
        ('period', 14),
        ('oversold', -80),
        ('overbought', -20),
    )

    def _init_indicators(self):
        """初始化威廉指标"""
        self.willr = bt.indicators.WilliamsR(self.datas[0], period=self.params.period)

        self.log('威廉指标策略初始化完成')
        self.log(f'参数: 周期{self.params.period}, 超卖{self.params.oversold}, 超买{self.params.overbought}')

    def _check_open_signals(self):
        """检测开仓信号：威廉指标进入超卖区"""
        if self.willr[0] < self.params.oversold:
            self.log(f'威廉指标超卖({self.willr[0]:.1f}), 买入')
            return True
        return False

    def _check_close_signals(self):
        """检测平仓信号：威廉指标进入超买区"""
        if self.willr[0] > self.params.overbought:
            self.log(f'威廉指标超买({self.willr[0]:.1f}), 卖出')
            return True
        return False


# ==================== 策略工厂函数 ====================
def get_strategy(strategy_name='ma_cross'):
    """
    获取策略类

    参数:
        strategy_name: 策略名称 ('ma_cross', 'bollinger', 'macd', 'kdj', 'turtle', 'rsi', 'cci', 'williams')

    返回:
        策略类
    """
    strategies = {
        'ma_cross': MACrossStrategy,
        'bollinger': BollingerBandsStrategy,
        'macd': MACDStrategy,
        'kdj': KDJStrategy,
        'turtle': TurtleStrategy,
        'rsi': RSIStrategy,
        'cci': CCIStrategy,
        'williams': WilliamsRStrategy
    }

    return strategies.get(strategy_name, MACrossStrategy)


# ==================== 测试代码 ====================
if __name__ == '__main__':
    print("=" * 60)
    print("策略逻辑模块测试")
    print("=" * 60)

    print("\n可用策略:")
    print("1. ma_cross - 均线交叉策略（趋势市）")
    print("2. bollinger - 布林带策略（震荡市）")
    print("3. macd - MACD策略（趋势跟踪）")
    print("4. kdj - KDJ策略（超买超卖）")
    print("5. turtle - 海龟策略（趋势突破）")
    print("6. rsi - RSI策略（相对强弱）")
    print("7. cci - CCI策略（顺势指标）")
    print("8. williams - 威廉指标策略（超买超卖）")

    print("\n策略参数:")
    print(f"- 短期均线: {config.SHORT_MA_PERIOD}日")
    print(f"- 长期均线: {config.LONG_MA_PERIOD}日")
    print(f"- 成交量阈值: {config.VOLUME_THRESHOLD}倍")
    print(f"- 止损: {config.STOP_LOSS_PCT*100}%")
    print(f"- 止盈: {config.TAKE_PROFIT_PCT*100}%")
    print(f"- 单次开仓: {config.MAX_SINGLE_POSITION*100}%")
    print(f"- 总仓位上限: {config.MAX_TOTAL_POSITION*100}%")

    print("\n✓ 策略逻辑模块加载成功")

