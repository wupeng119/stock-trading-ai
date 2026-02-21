"""
系统状态总览 - 一键查看所有信息
"""

import os
import json
from datetime import datetime
from news_integration_example import NewsIntegration


def print_section(title):
    """打印分节标题"""
    print("\n" + "=" * 80)
    print(f" {title}")
    print("=" * 80)


def main():
    """主函数"""
    print("=" * 80)
    print(" 量化交易系统 - 完整状态报告".center(80))
    print("=" * 80)
    print(f" 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)

    # 1. 市场情绪
    print_section("1. 市场情绪分析")
    try:
        integration = NewsIntegration()
        sentiment = integration.get_market_sentiment()
        position_adj = integration.get_position_adjustment()
        strategy = integration.get_trading_strategy()

        print(f"\n情绪得分: {sentiment['overall_score']:.2f}")
        print(f"情绪倾向: {sentiment['overall_sentiment']}")
        print(f"正面新闻: {sentiment['positive_news']} 条")
        print(f"负面新闻: {sentiment['negative_news']} 条")
        print(f"中性新闻: {sentiment['neutral_news']} 条")
        print(f"\n仓位调整: {position_adj:.2%}")
        print(f"推荐策略: {strategy}")
    except Exception as e:
        print(f"\n获取失败: {e}")

    # 2. 交易建议
    print_section("2. 今日交易建议")
    try:
        base_position = 50000
        adjusted_position = base_position * position_adj

        print(f"\n基础仓位: {base_position:,.0f} 元")
        print(f"调整后仓位: {adjusted_position:,.0f} 元")
        print(f"调整幅度: {(position_adj - 1) * 100:+.1f}%")

        # 风险参数
        base_stop_loss = 0.05
        base_take_profit = 0.15

        if sentiment['overall_score'] > 0.3:
            stop_loss = base_stop_loss * 1.1
            take_profit = base_take_profit * 1.2
        elif sentiment['overall_score'] < -0.3:
            stop_loss = base_stop_loss * 0.8
            take_profit = base_take_profit * 0.8
        else:
            stop_loss = base_stop_loss
            take_profit = base_take_profit

        print(f"\n止损设置: {stop_loss*100:.1f}%")
        print(f"止盈目标: {take_profit*100:.1f}%")
        print(f"盈亏比: 1:{take_profit/stop_loss:.2f}")

        potential_profit = adjusted_position * take_profit
        potential_loss = adjusted_position * stop_loss

        print(f"\n潜在收益: {potential_profit:,.0f} 元")
        print(f"潜在亏损: {potential_loss:,.0f} 元")
    except Exception as e:
        print(f"\n计算失败: {e}")

    # 3. 学习结果
    print_section("3. 最新学习结果")
    param_file = 'data/learning_results/best_parameters.json'
    if os.path.exists(param_file):
        with open(param_file, 'r') as f:
            params = json.load(f)
            print(f"\n短期均线: {params.get('short_ma', 'N/A')} 日")
            print(f"长期均线: {params.get('long_ma', 'N/A')} 日")
            print(f"成交量阈值: {params.get('volume_threshold', 'N/A'):.2f}")
            print(f"止损比例: {params.get('stop_loss', 0)*100:.2f}%")
            print(f"止盈比例: {params.get('take_profit', 0)*100:.2f}%")
    else:
        print("\n未找到学习结果")

    # 4. 系统状态
    print_section("4. 系统运行状态")

    # 检查新闻数据
    news_dir = 'data/news'
    if os.path.exists(news_dir):
        files = [f for f in os.listdir(news_dir) if f.endswith('.json')]
        if files:
            latest = sorted(files)[-1]
            print(f"\n新闻数据: {latest}")
        else:
            print("\n新闻数据: 无")
    else:
        print("\n新闻数据: 目录不存在")

    # 检查学习日志
    log_file = 'logs/continuous_learning.log'
    if os.path.exists(log_file):
        with open(log_file, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
            if lines:
                print(f"学习日志: {len(lines)} 行")
                print(f"最后更新: {lines[-1][:19] if len(lines[-1]) > 19 else '未知'}")
    else:
        print("学习日志: 未找到")

    # 5. 最新推荐
    print_section("5. 最新股票推荐")
    if os.path.exists(log_file):
        with open(log_file, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
            recommendations = [line for line in lines if '推荐' in line or '股票' in line]

            if recommendations:
                print("\n最近5条推荐:")
                for line in recommendations[-5:]:
                    print(f"  {line.strip()}")
            else:
                print("\n暂无推荐记录")
    else:
        print("\n未找到推荐记录")

    # 总结
    print("\n" + "=" * 80)
    print(" 报告生成完成")
    print("=" * 80)
    print("\n使用建议:")
    print("  - 根据市场情绪调整仓位")
    print("  - 设置动态止损止盈")
    print("  - 关注最新股票推荐")
    print("  - 定期更新新闻数据")
    print("\n" + "=" * 80)


if __name__ == '__main__':
    main()
