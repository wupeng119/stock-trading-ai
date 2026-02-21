"""
增强版量化交易策略 - 集成新闻情绪分析
在原有策略基础上，根据新闻情绪动态调整仓位和风险参数
"""

import backtrader as bt
import logging
import config
import os
import json
from datetime import datetime
from news_integration_example import NewsIntegration

# 配置日志
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format=config.LOG_FORMAT,
    datefmt=config.LOG_DATE_FORMAT
)
logger = logging.getLogger(__name__)


class NewsEnhancedStrategy(bt.Strategy):
    """集成新闻情绪的增强策略"""

    params = (
        ('short_period', config.SHORT_MA_PERIOD),
        ('long_period', config.LONG_MA_PERIOD),
        ('volume_period', config.VOLUME_MA_PERIOD),
        ('volume_threshold', config.VOLUME_THRESHOLD),
        ('stop_loss', config.STOP_LOSS_PCT),
        ('take_profit', config.TAKE_PROFIT_PCT),
        ('max_single_position', config.MAX_SINGLE_POSITION),
        ('max_total_position', config.MAX_TOTAL_POSITION),
        ('profit_add_position', config.PROFIT_ADD_POSITION),
        ('use_news_sentiment', True),  # 是否使用新闻情绪
        ('printlog', True),
    )

    def __init__(self):
        """初始化策略"""
        # 保存数据引用
        self.dataclose = self.datas[0].close
        self.dataopen = self.datas[0].open
        self.datahigh = self.datas[0].high
        self.datalow = self.datas[0].low
        self.volume = self.datas[0].volume

        # 计算技术指标
        self.short_ma = bt.indicators.SimpleMovingAverage(
            self.dataclose, period=self.params.short_period)
        self.long_ma = bt.indicators.SimpleMovingAverage(
            self.dataclose, period=self.params.long_period)
        self.volume_ma = bt.indicators.SimpleMovingAverage(
            self.volume, period=self.params.volume_period)
        self.crossover = bt.indicators.CrossOver(self.short_ma, self.long_ma)
        self.atr = bt.indicators.ATR(self.datas[0], period=config.ATR_PERIOD)

        # 订单和持仓
        self.order = None
        self.buy_price = None
        self.buy_comm = None
        self.trailing_stop_price = None

        # 交易统计
        self.trade_count = 0
        self.win_count = 0
        self.loss_count = 0

        # 新闻情绪集成
        self.news_integration = NewsIntegration()
        self.sentiment_score = 0
        self.position_adjustment = 1.0
        self.last_sentiment_update = None

        # 初始化日志
        self.log('增强策略初始化完成')
        self.log(f'参数: MA({self.params.short_period},{self.params.long_period}), '
                f'止损{self.params.stop_loss*100:.1f}%, 止盈{self.params.take_profit*100:.1f}%')
        if self.params.use_news_sentiment:
            self.log('新闻情绪分析: 已启用')
            self.update_sentiment()

    def log(self, txt, dt=None, do_print=None):
        """日志输出"""
        if do_print is None:
            do_print = self.params.printlog

        if do_print:
            dt = dt or self.datas[0].datetime.date(0)
            logger.info(f'{dt.isoformat()} - {txt}')

    def update_sentiment(self):
        """更新新闻情绪"""
        try:
            sentiment = self.news_integration.get_market_sentiment()
            self.sentiment_score = sentiment.get('overall_score', 0)
            self.position_adjustment = self.news_integration.get_position_adjustment()
            self.last_sentiment_update = datetime.now()

            self.log(f'新闻情绪更新: 得分={self.sentiment_score:.2f}, '
                    f'仓位调整={self.position_adjustment:.2%}')
        except Exception as e:
            self.log(f'新闻情绪更新失败: {e}')
            self.sentiment_score = 0
            self.position_adjustment = 1.0

    def get_adjusted_position_size(self, base_size):
        """根据新闻情绪调整仓位大小"""
        if not self.params.use_news_sentiment:
            return base_size

        adjusted_size = base_size * self.position_adjustment

        # 限制调整范围（最多增加30%，最多减少40%）
        min_size = base_size * 0.6
        max_size = base_size * 1.3
        adjusted_size = max(min_size, min(max_size, adjusted_size))

        return adjusted_size

    def get_adjusted_stop_loss(self):
        """根据新闻情绪调整止损"""
        base_stop_loss = self.params.stop_loss

        if not self.params.use_news_sentiment:
            return base_stop_loss

        # 情绪好时放宽止损，情绪差时收紧止损
        if self.sentiment_score > 0.3:
            # 正面情绪，放宽止损10%
            return base_stop_loss * 1.1
        elif self.sentiment_score < -0.3:
            # 负面情绪，收紧止损20%
            return base_stop_loss * 0.8
        else:
            return base_stop_loss

    def get_adjusted_take_profit(self):
        """根据新闻情绪调整止盈"""
        base_take_profit = self.params.take_profit

        if not self.params.use_news_sentiment:
            return base_take_profit

        # 情绪好时提高止盈目标，情绪差时降低止盈目标
        if self.sentiment_score > 0.3:
            # 正面情绪，提高止盈20%
            return base_take_profit * 1.2
        elif self.sentiment_score < -0.3:
            # 负面情绪，降低止盈（快速止盈）
            return base_take_profit * 0.8
        else:
            return base_take_profit

    def should_skip_trading(self):
        """判断是否应该跳过交易"""
        if not self.params.use_news_sentiment:
            return False

        # 极度负面情绪时暂停交易
        if self.sentiment_score < -0.7:
            return True

        return False

    def notify_order(self, order):
        """订单状态通知"""
        if order.status in [order.Submitted, order.Accepted]:
            return

        if order.status in [order.Completed]:
            if order.isbuy():
                self.buy_price = order.executed.price
                self.buy_comm = order.executed.comm
                self.log(f'买入执行, 价格: {order.executed.price:.2f}, '
                        f'数量: {order.executed.size:.0f}, '
                        f'手续费: {order.executed.comm:.2f}, '
                        f'情绪得分: {self.sentiment_score:.2f}')
            else:
                self.log(f'卖出执行, 价格: {order.executed.price:.2f}, '
                        f'数量: {order.executed.size:.0f}, '
                        f'手续费: {order.executed.comm:.2f}')

            self.bar_executed = len(self)

        elif order.status in [order.Canceled, order.Margin, order.Rejected]:
            self.log(f'订单取消/保证金不足/拒绝')

        self.order = None

    def notify_trade(self, trade):
        """交易完成通知"""
        if not trade.isclosed:
            return

        self.trade_count += 1
        profit_loss_pct = (trade.pnl / trade.price) * 100

        if trade.pnl > 0:
            self.win_count += 1
            result = '盈利'
        else:
            self.loss_count += 1
            result = '亏损'

        self.log(f'交易平仓 - {result}, 毛利润: {trade.pnl:.2f}, '
                f'净利润: {trade.pnlcomm:.2f}, 收益率: {profit_loss_pct:.2f}%')

    def next(self):
        """策略主逻辑"""
        # 每天更新一次新闻情绪
        current_date = self.datas[0].datetime.date(0)
        if (self.params.use_news_sentiment and
            (self.last_sentiment_update is None or
             self.last_sentiment_update.date() != datetime.now().date())):
            self.update_sentiment()

        # 检查是否应该暂停交易
        if self.should_skip_trading():
            self.log('市场情绪极度悲观，暂停交易')
            return

        current_price = self.dataclose[0]
        current_value = self.broker.getvalue()
        current_cash = self.broker.getcash()

        if self.order:
            return

        position = self.broker.getposition(self.datas[0])
        position_size = position.size
        position_value = position.size * current_price

        if current_value > 0:
            position_ratio = position_value / current_value
        else:
            position_ratio = 0

        # ==================== 平仓逻辑 ====================
        if position_size > 0:
            if self.buy_price:
                profit_loss_pct = (current_price - self.buy_price) / self.buy_price

                # 获取调整后的止损止盈
                adjusted_stop_loss = self.get_adjusted_stop_loss()
                adjusted_take_profit = self.get_adjusted_take_profit()

                # 止损
                if profit_loss_pct <= -adjusted_stop_loss:
                    self.log(f'触发止损 (调整后: {adjusted_stop_loss*100:.1f}%), '
                            f'亏损: {profit_loss_pct*100:.2f}%')
                    self.order = self.sell(size=position_size)
                    return

                # 止盈
                if profit_loss_pct >= adjusted_take_profit:
                    self.log(f'触发止盈 (调整后: {adjusted_take_profit*100:.1f}%), '
                            f'盈利: {profit_loss_pct*100:.2f}%')
                    self.order = self.sell(size=position_size)
                    return

                # 死叉平仓
                if self.crossover[0] < 0:
                    self.log(f'死叉信号，平仓, 盈亏: {profit_loss_pct*100:.2f}%')
                    self.order = self.sell(size=position_size)
                    return

        # ==================== 开仓逻辑 ====================
        if position_size == 0:
            # 金叉信号
            if self.crossover[0] > 0:
                # 成交量验证
                if self.volume[0] > self.volume_ma[0] * self.params.volume_threshold:
                    # 计算基础仓位
                    base_position_value = current_value * self.params.max_single_position

                    # 根据新闻情绪调整仓位
                    adjusted_position_value = self.get_adjusted_position_size(base_position_value)

                    # 计算可买入股数
                    size = int(adjusted_position_value / current_price)

                    if size > 0 and adjusted_position_value <= current_cash:
                        self.log(f'金叉信号，买入, 价格: {current_price:.2f}, '
                                f'基础仓位: {base_position_value:.0f}, '
                                f'调整后仓位: {adjusted_position_value:.0f}, '
                                f'调整系数: {self.position_adjustment:.2f}')
                        self.order = self.buy(size=size)
                    else:
                        self.log(f'金叉信号，但资金不足')

    def stop(self):
        """策略结束时调用"""
        win_rate = (self.win_count / self.trade_count * 100) if self.trade_count > 0 else 0

        self.log('=' * 80)
        self.log('策略运行结束')
        self.log(f'总交易次数: {self.trade_count}')
        self.log(f'盈利次数: {self.win_count}')
        self.log(f'亏损次数: {self.loss_count}')
        self.log(f'胜率: {win_rate:.2f}%')
        self.log(f'最终资金: {self.broker.getvalue():.2f}')
        if self.params.use_news_sentiment:
            self.log(f'最后情绪得分: {self.sentiment_score:.2f}')
        self.log('=' * 80)
