"""
测试集成新闻情绪的交易策略
对比原始策略和增强策略的表现
"""

import backtrader as bt
import pandas as pd
import os
from datetime import datetime
from strategy import MACrossStrategy
from strategy_with_news import NewsEnhancedStrategy
import config


def run_backtest_comparison():
    """运行对比回测"""
    print("=" * 80)
    print("策略对比测试：原始策略 vs 新闻情绪增强策略")
    print("=" * 80)

    # 查找测试数据
    data_dir = 'data/historical'
    if not os.path.exists(data_dir):
        print(f"错误：数据目录不存在 {data_dir}")
        return

    csv_files = [f for f in os.listdir(data_dir) if f.endswith('.csv')]
    if not csv_files:
        print("错误：未找到历史数据文件")
        return

    # 使用第一个数据文件
    test_file = os.path.join(data_dir, csv_files[0])
    print(f"\n使用测试数据: {csv_files[0]}")

    # 读取数据
    try:
        df = pd.read_csv(test_file, parse_dates=['date'])
        df = df.sort_values('date')
        print(f"数据范围: {df['date'].min()} 到 {df['date'].max()}")
        print(f"数据条数: {len(df)}")
    except Exception as e:
        print(f"读取数据失败: {e}")
        return

    # 测试1: 原始策略
    print("\n" + "=" * 80)
    print("测试1: 原始策略（不使用新闻情绪）")
    print("=" * 80)

    cerebro1 = bt.Cerebro()
    cerebro1.broker.setcash(config.INITIAL_CASH)
    cerebro1.broker.setcommission(commission=config.COMMISSION_RATE)

    data = bt.feeds.PandasData(
        dataname=df,
        datetime='date',
        open='open',
        high='high',
        low='low',
        close='close',
        volume='volume',
        openinterest=-1
    )

    cerebro1.adddata(data)
    cerebro1.addstrategy(MACrossStrategy)

    start_value1 = cerebro1.broker.getvalue()
    print(f'初始资金: {start_value1:,.2f}')

    cerebro1.run()

    end_value1 = cerebro1.broker.getvalue()
    profit1 = end_value1 - start_value1
    profit_pct1 = (profit1 / start_value1) * 100

    print(f'最终资金: {end_value1:,.2f}')
    print(f'总收益: {profit1:,.2f} ({profit_pct1:+.2f}%)')

    # 测试2: 新闻情绪增强策略
    print("\n" + "=" * 80)
    print("测试2: 新闻情绪增强策略")
    print("=" * 80)

    cerebro2 = bt.Cerebro()
    cerebro2.broker.setcash(config.INITIAL_CASH)
    cerebro2.broker.setcommission(commission=config.COMMISSION_RATE)

    data2 = bt.feeds.PandasData(
        dataname=df,
        datetime='date',
        open='open',
        high='high',
        low='low',
        close='close',
        volume='volume',
        openinterest=-1
    )

    cerebro2.adddata(data2)
    cerebro2.addstrategy(NewsEnhancedStrategy, use_news_sentiment=True)

    start_value2 = cerebro2.broker.getvalue()
    print(f'初始资金: {start_value2:,.2f}')

    cerebro2.run()

    end_value2 = cerebro2.broker.getvalue()
    profit2 = end_value2 - start_value2
    profit_pct2 = (profit2 / start_value2) * 100

    print(f'最终资金: {end_value2:,.2f}')
    print(f'总收益: {profit2:,.2f} ({profit_pct2:+.2f}%)')

    # 对比结果
    print("\n" + "=" * 80)
    print("策略对比结果")
    print("=" * 80)

    print(f"\n原始策略:")
    print(f"  最终资金: {end_value1:,.2f}")
    print(f"  总收益: {profit1:,.2f}")
    print(f"  收益率: {profit_pct1:+.2f}%")

    print(f"\n新闻情绪增强策略:")
    print(f"  最终资金: {end_value2:,.2f}")
    print(f"  总收益: {profit2:,.2f}")
    print(f"  收益率: {profit_pct2:+.2f}%")

    improvement = profit2 - profit1
    improvement_pct = ((end_value2 - end_value1) / end_value1) * 100

    print(f"\n策略改进:")
    print(f"  收益提升: {improvement:,.2f}")
    print(f"  提升幅度: {improvement_pct:+.2f}%")

    if improvement > 0:
        print(f"\n结论: 新闻情绪增强策略表现更好！")
    elif improvement < 0:
        print(f"\n结论: 原始策略表现更好")
    else:
        print(f"\n结论: 两种策略表现相当")

    print("\n" + "=" * 80)


def test_sentiment_integration():
    """测试新闻情绪集成功能"""
    print("\n" + "=" * 80)
    print("新闻情绪集成功能测试")
    print("=" * 80)

    from news_integration_example import NewsIntegration

    integration = NewsIntegration()

    # 获取市场情绪
    sentiment = integration.get_market_sentiment()
    print(f"\n当前市场情绪:")
    print(f"  情绪得分: {sentiment.get('overall_score', 0):.2f}")
    print(f"  情绪倾向: {sentiment.get('overall_sentiment', 'neutral')}")

    # 获取仓位调整
    position_adj = integration.get_position_adjustment()
    print(f"\n仓位调整建议:")
    print(f"  调整系数: {position_adj:.2f}")
    print(f"  调整幅度: {(position_adj - 1) * 100:+.1f}%")

    # 获取策略建议
    strategy = integration.get_trading_strategy()
    print(f"\n推荐策略: {strategy}")

    # 模拟仓位调整
    base_position = 50000
    adjusted_position = base_position * position_adj

    print(f"\n仓位计算示例:")
    print(f"  基础仓位: {base_position:,.0f} 元")
    print(f"  调整后仓位: {adjusted_position:,.0f} 元")
    print(f"  差额: {adjusted_position - base_position:+,.0f} 元")

    print("\n" + "=" * 80)


if __name__ == '__main__':
    # 测试新闻情绪集成
    test_sentiment_integration()

    # 运行策略对比
    print("\n是否运行完整回测对比？(这可能需要几分钟)")
    print("输入 y 继续，其他键跳过...")

    # 自动运行简化版测试
    print("\n运行简化版策略测试...")
    try:
        run_backtest_comparison()
    except Exception as e:
        print(f"\n回测出错: {e}")
        print("这可能是因为数据格式问题，但新闻情绪集成功能已经可以使用")
