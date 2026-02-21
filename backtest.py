"""
量化交易系统 - 回测验证模块
使用Backtrader框架进行策略回测

功能：
1. 回测策略表现
2. 计算关键指标：年化收益率、最大回撤、夏普比率、胜率、盈亏比
3. 生成净值曲线和回撤曲线
4. 输出详细的回测报告
"""

import backtrader as bt
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib
from datetime import datetime
import logging
import os
import config
from data_get import get_stock_data
from strategy import get_strategy

# 配置中文字体
matplotlib.rcParams['font.sans-serif'] = [config.FONT_CONFIG['family']]
matplotlib.rcParams['axes.unicode_minus'] = False

# 配置日志
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format=config.LOG_FORMAT,
    datefmt=config.LOG_DATE_FORMAT
)
logger = logging.getLogger(__name__)


class BacktestEngine:
    """回测引擎类"""

    def __init__(self, strategy_name='ma_cross', start_date=None, end_date=None):
        """
        初始化回测引擎

        参数:
            strategy_name: 策略名称
            start_date: 回测开始日期
            end_date: 回测结束日期
        """
        self.strategy_name = strategy_name
        self.start_date = start_date or config.BACKTEST_START_DATE
        self.end_date = end_date or config.BACKTEST_END_DATE

        # 创建Cerebro引擎
        self.cerebro = bt.Cerebro()

        # 回测结果
        self.results = None
        self.strategy_instance = None

        # 性能指标
        self.metrics = {}

        logger.info(f"回测引擎初始化: {strategy_name}, {self.start_date} 至 {self.end_date}")

    def load_data(self):
        """加载数据到回测引擎"""
        logger.info("加载数据...")

        # 获取股票数据
        df = get_stock_data(
            symbol=config.SYMBOL,
            start_date=self.start_date,
            end_date=self.end_date,
            add_indicators=False  # Backtrader会自己计算指标
        )

        # 转换为Backtrader数据格式
        data = bt.feeds.PandasData(
            dataname=df,
            datetime=None,  # 使用索引作为日期
            open='open',
            high='high',
            low='low',
            close='close',
            volume='volume',
            openinterest=-1
        )

        # 添加数据到引擎
        self.cerebro.adddata(data)
        logger.info(f"数据加载完成，共 {len(df)} 条记录")

        return df

    def setup_broker(self):
        """配置经纪商参数"""
        logger.info("配置经纪商参数...")

        # 设置初始资金
        self.cerebro.broker.setcash(config.INITIAL_CASH)

        # 设置手续费
        self.cerebro.broker.setcommission(
            commission=config.COMMISSION_RATE,
            mult=1.0,
            margin=None
        )

        # 设置滑点
        self.cerebro.broker.set_slippage_perc(
            perc=config.SLIPPAGE_RATE,
            slip_open=True,
            slip_limit=True,
            slip_match=True,
            slip_out=False
        )

        logger.info(f"初始资金: {config.INITIAL_CASH:,.0f}元")
        logger.info(f"手续费率: {config.COMMISSION_RATE*10000:.1f}‱")
        logger.info(f"滑点率: {config.SLIPPAGE_RATE*100:.1f}%")

    def add_strategy(self, **kwargs):
        """
        添加策略

        参数:
            **kwargs: 策略参数
        """
        strategy_class = get_strategy(self.strategy_name)
        self.cerebro.addstrategy(strategy_class, **kwargs)
        logger.info(f"策略已添加: {strategy_class.__name__}")

    def add_analyzers(self):
        """添加分析器"""
        # 收益分析器
        self.cerebro.addanalyzer(bt.analyzers.Returns, _name='returns')

        # 夏普比率分析器
        self.cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name='sharpe',
                                riskfreerate=0.03)  # 无风险利率3%

        # 回撤分析器
        self.cerebro.addanalyzer(bt.analyzers.DrawDown, _name='drawdown')

        # 交易分析器
        self.cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name='trades')

        # 年度收益分析器
        self.cerebro.addanalyzer(bt.analyzers.AnnualReturn, _name='annual_return')

        # 观察器：记录净值和回撤
        self.cerebro.addobserver(bt.observers.Value)
        self.cerebro.addobserver(bt.observers.DrawDown)

        logger.info("分析器已添加")

    def run(self):
        """运行回测"""
        logger.info("=" * 60)
        logger.info("开始回测...")
        logger.info("=" * 60)

        # 记录初始资金
        start_value = self.cerebro.broker.getvalue()
        logger.info(f"初始资金: {start_value:,.2f}元")

        # 运行回测
        self.results = self.cerebro.run()
        self.strategy_instance = self.results[0]

        # 记录最终资金
        end_value = self.cerebro.broker.getvalue()
        profit = end_value - start_value
        profit_pct = (profit / start_value) * 100

        logger.info("=" * 60)
        logger.info("回测完成")
        logger.info(f"最终资金: {end_value:,.2f}元")
        logger.info(f"总收益: {profit:,.2f}元 ({profit_pct:.2f}%)")
        logger.info("=" * 60)

        return self.results

    def calculate_metrics(self):
        """计算性能指标"""
        if not self.results:
            raise ValueError("请先运行回测")

        logger.info("计算性能指标...")

        strat = self.strategy_instance

        # 获取分析器结果
        returns_analyzer = strat.analyzers.returns.get_analysis()
        sharpe_analyzer = strat.analyzers.sharpe.get_analysis()
        drawdown_analyzer = strat.analyzers.drawdown.get_analysis()
        trades_analyzer = strat.analyzers.trades.get_analysis()
        annual_return_analyzer = strat.analyzers.annual_return.get_analysis()

        # 计算回测天数和年数
        start_date = pd.to_datetime(self.start_date)
        end_date = pd.to_datetime(self.end_date)
        days = (end_date - start_date).days
        years = days / 365.25

        # 基本指标
        self.metrics['初始资金'] = config.INITIAL_CASH
        self.metrics['最终资金'] = self.cerebro.broker.getvalue()
        self.metrics['总收益'] = self.metrics['最终资金'] - self.metrics['初始资金']
        self.metrics['总收益率'] = (self.metrics['总收益'] / self.metrics['初始资金']) * 100

        # 年化收益率
        if 'rnorm100' in returns_analyzer:
            self.metrics['年化收益率'] = returns_analyzer['rnorm100']
        else:
            # 手动计算
            total_return = self.metrics['总收益率'] / 100
            self.metrics['年化收益率'] = (((1 + total_return) ** (1 / years)) - 1) * 100

        # 夏普比率
        self.metrics['夏普比率'] = sharpe_analyzer.get('sharperatio', 0)
        if self.metrics['夏普比率'] is None:
            self.metrics['夏普比率'] = 0

        # 最大回撤
        self.metrics['最大回撤'] = drawdown_analyzer.get('max', {}).get('drawdown', 0)
        self.metrics['最大回撤持续天数'] = drawdown_analyzer.get('max', {}).get('len', 0)

        # 交易统计
        total_trades = trades_analyzer.get('total', {}).get('closed', 0)
        self.metrics['总交易次数'] = total_trades

        if total_trades > 0:
            won_trades = trades_analyzer.get('won', {}).get('total', 0)
            lost_trades = trades_analyzer.get('lost', {}).get('total', 0)

            self.metrics['盈利次数'] = won_trades
            self.metrics['亏损次数'] = lost_trades
            self.metrics['胜率'] = (won_trades / total_trades) * 100

            # 盈亏比
            avg_win = trades_analyzer.get('won', {}).get('pnl', {}).get('average', 0)
            avg_loss = abs(trades_analyzer.get('lost', {}).get('pnl', {}).get('average', 0))

            if avg_loss > 0:
                self.metrics['盈亏比'] = avg_win / avg_loss
            else:
                self.metrics['盈亏比'] = 0

            # 月均交易次数
            months = years * 12
            self.metrics['月均交易次数'] = total_trades / months if months > 0 else 0

        else:
            self.metrics['盈利次数'] = 0
            self.metrics['亏损次数'] = 0
            self.metrics['胜率'] = 0
            self.metrics['盈亏比'] = 0
            self.metrics['月均交易次数'] = 0

        # 年度收益
        self.metrics['年度收益'] = annual_return_analyzer

        logger.info("性能指标计算完成")

        return self.metrics

    def print_metrics(self):
        """打印性能指标"""
        if not self.metrics:
            self.calculate_metrics()

        print("\n" + "=" * 60)
        print("回测性能指标")
        print("=" * 60)

        print(f"\n【资金情况】")
        print(f"初始资金: {self.metrics['初始资金']:,.2f}元")
        print(f"最终资金: {self.metrics['最终资金']:,.2f}元")
        print(f"总收益: {self.metrics['总收益']:,.2f}元")
        print(f"总收益率: {self.metrics['总收益率']:.2f}%")
        print(f"年化收益率: {self.metrics['年化收益率']:.2f}%")

        print(f"\n【风险指标】")
        print(f"夏普比率: {self.metrics['夏普比率']:.2f}")
        print(f"最大回撤: {self.metrics['最大回撤']:.2f}%")
        print(f"最大回撤持续天数: {self.metrics['最大回撤持续天数']:.0f}天")

        print(f"\n【交易统计】")
        print(f"总交易次数: {self.metrics['总交易次数']:.0f}次")
        print(f"盈利次数: {self.metrics['盈利次数']:.0f}次")
        print(f"亏损次数: {self.metrics['亏损次数']:.0f}次")
        print(f"胜率: {self.metrics['胜率']:.2f}%")
        print(f"盈亏比: {self.metrics['盈亏比']:.2f}")
        print(f"月均交易次数: {self.metrics['月均交易次数']:.2f}次")

        if self.metrics['年度收益']:
            print(f"\n【年度收益】")
            for year, ret in sorted(self.metrics['年度收益'].items()):
                print(f"{year}年: {ret*100:.2f}%")

        print("=" * 60)

    def plot_results(self, save_path=None):
        """
        绘制回测结果图表

        参数:
            save_path: 保存路径（可选）
        """
        logger.info("绘制回测结果...")

        # 使用Backtrader内置绘图
        fig = self.cerebro.plot(style='candlestick', barup='red', bardown='green')[0][0]

        if save_path:
            fig.savefig(save_path, dpi=config.DPI, bbox_inches='tight')
            logger.info(f"图表已保存至: {save_path}")

        return fig

    def plot_custom_charts(self):
        """绘制自定义图表（净值曲线和回撤曲线）"""
        logger.info("绘制自定义图表...")

        try:
            # 获取净值和回撤数据
            value_data = []
            drawdown_data = []
            dates = []

            # 使用策略记录的数据而不是直接访问数据源
            if hasattr(self.strategy_instance, 'value_history') and len(self.strategy_instance.value_history) > 0:
                dates = self.strategy_instance.date_history
                value_data = self.strategy_instance.value_history
            else:
                # 如果没有历史数据，跳过图表生成
                logger.warning("没有找到历史净值数据，跳过自定义图表生成")
                return None

            # 计算回撤
            peak = config.INITIAL_CASH
            for value in value_data:
                if value > peak:
                    peak = value
                dd = ((value - peak) / peak) * 100
                drawdown_data.append(dd)

            # 创建图表
            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8))
        except Exception as e:
            logger.warning(f"自定义图表生成失败: {e}，跳过")
            return None

        # 净值曲线
        ax1.plot(dates, value_data, label='账户净值', linewidth=2, color='blue')
        ax1.axhline(y=config.INITIAL_CASH, color='red', linestyle='--', label='初始资金')
        ax1.set_title('账户净值曲线', fontsize=14, fontweight='bold')
        ax1.set_xlabel('日期')
        ax1.set_ylabel('净值（元）')
        ax1.legend()
        ax1.grid(True, alpha=0.3)

        # 回撤曲线
        ax2.fill_between(dates, drawdown_data, 0, alpha=0.3, color='red', label='回撤')
        ax2.plot(dates, drawdown_data, linewidth=1, color='darkred')
        ax2.set_title('回撤曲线', fontsize=14, fontweight='bold')
        ax2.set_xlabel('日期')
        ax2.set_ylabel('回撤（%）')
        ax2.legend()
        ax2.grid(True, alpha=0.3)

        plt.tight_layout()

        # 保存图表
        chart_path = os.path.join(config.CHARTS_DIR,
                                 f'backtest_{self.strategy_name}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.png')
        plt.savefig(chart_path, dpi=config.DPI, bbox_inches='tight')
        logger.info(f"自定义图表已保存至: {chart_path}")

        return fig

    def export_report(self, filename=None):
        """
        导出回测报告到Excel

        参数:
            filename: 文件名（可选）
        """
        if not self.metrics:
            self.calculate_metrics()

        logger.info("导出回测报告...")

        if filename is None:
            filename = f'backtest_report_{self.strategy_name}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'

        filepath = os.path.join(config.REPORTS_DIR, filename)

        # 创建Excel写入器
        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            # 1. 性能指标表
            metrics_df = pd.DataFrame([
                {'指标': '初始资金', '数值': f"{self.metrics['初始资金']:,.2f}元"},
                {'指标': '最终资金', '数值': f"{self.metrics['最终资金']:,.2f}元"},
                {'指标': '总收益', '数值': f"{self.metrics['总收益']:,.2f}元"},
                {'指标': '总收益率', '数值': f"{self.metrics['总收益率']:.2f}%"},
                {'指标': '年化收益率', '数值': f"{self.metrics['年化收益率']:.2f}%"},
                {'指标': '夏普比率', '数值': f"{self.metrics['夏普比率']:.2f}"},
                {'指标': '最大回撤', '数值': f"{self.metrics['最大回撤']:.2f}%"},
                {'指标': '最大回撤持续天数', '数值': f"{self.metrics['最大回撤持续天数']:.0f}天"},
                {'指标': '总交易次数', '数值': f"{self.metrics['总交易次数']:.0f}次"},
                {'指标': '盈利次数', '数值': f"{self.metrics['盈利次数']:.0f}次"},
                {'指标': '亏损次数', '数值': f"{self.metrics['亏损次数']:.0f}次"},
                {'指标': '胜率', '数值': f"{self.metrics['胜率']:.2f}%"},
                {'指标': '盈亏比', '数值': f"{self.metrics['盈亏比']:.2f}"},
                {'指标': '月均交易次数', '数值': f"{self.metrics['月均交易次数']:.2f}次"},
            ])
            metrics_df.to_excel(writer, sheet_name='性能指标', index=False)

            # 2. 年度收益表
            if self.metrics['年度收益']:
                annual_df = pd.DataFrame([
                    {'年份': year, '收益率': f"{ret*100:.2f}%"}
                    for year, ret in sorted(self.metrics['年度收益'].items())
                ])
                annual_df.to_excel(writer, sheet_name='年度收益', index=False)

            # 3. 策略参数表
            params_df = pd.DataFrame([
                {'参数': '交易标的', '数值': config.SYMBOL_NAME},
                {'参数': '回测周期', '数值': f"{self.start_date} 至 {self.end_date}"},
                {'参数': '策略类型', '数值': self.strategy_name},
                {'参数': '短期均线', '数值': f"{config.SHORT_MA_PERIOD}日"},
                {'参数': '长期均线', '数值': f"{config.LONG_MA_PERIOD}日"},
                {'参数': '成交量阈值', '数值': f"{config.VOLUME_THRESHOLD}倍"},
                {'参数': '止损比例', '数值': f"{config.STOP_LOSS_PCT*100}%"},
                {'参数': '止盈比例', '数值': f"{config.TAKE_PROFIT_PCT*100}%"},
                {'参数': '单次开仓上限', '数值': f"{config.MAX_SINGLE_POSITION*100}%"},
                {'参数': '总仓位上限', '数值': f"{config.MAX_TOTAL_POSITION*100}%"},
                {'参数': '手续费率', '数值': f"{config.COMMISSION_RATE*10000}‱"},
                {'参数': '滑点率', '数值': f"{config.SLIPPAGE_RATE*100}%"},
            ])
            params_df.to_excel(writer, sheet_name='策略参数', index=False)

        logger.info(f"回测报告已导出至: {filepath}")

        return filepath


def run_backtest(strategy_name='ma_cross', start_date=None, end_date=None,
                plot=True, export=True, **strategy_params):
    """
    便捷函数：一键运行回测

    参数:
        strategy_name: 策略名称
        start_date: 回测开始日期
        end_date: 回测结束日期
        plot: 是否绘制图表
        export: 是否导出报告
        **strategy_params: 策略参数

    返回:
        BacktestEngine: 回测引擎实例
    """
    # 创建回测引擎
    engine = BacktestEngine(strategy_name, start_date, end_date)

    # 加载数据
    engine.load_data()

    # 配置经纪商
    engine.setup_broker()

    # 添加策略
    engine.add_strategy(**strategy_params)

    # 添加分析器
    engine.add_analyzers()

    # 运行回测
    engine.run()

    # 计算指标
    engine.calculate_metrics()

    # 打印指标
    engine.print_metrics()

    # 绘制图表
    if plot and config.GENERATE_CHARTS:
        engine.plot_custom_charts()

    # 导出报告
    if export and config.GENERATE_EXCEL:
        engine.export_report()

    return engine


# ==================== 测试代码 ====================
if __name__ == '__main__':
    print("=" * 60)
    print("回测验证模块测试")
    print("=" * 60)

    try:
        # 运行回测
        engine = run_backtest(
            strategy_name='ma_cross',
            plot=True,
            export=True
        )

        print("\n✓ 回测验证模块测试通过")

    except Exception as e:
        print(f"\n✗ 测试失败: {e}")
        import traceback
        traceback.print_exc()
