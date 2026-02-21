"""
完整系统演示 - 展示所有功能
"""

import os
import json
from datetime import datetime
from news_integration_example import NewsIntegration


def print_banner(text):
    """打印横幅"""
    print("\n" + "=" * 80)
    print(text.center(80))
    print("=" * 80)


def print_section(title):
    """打印章节"""
    print("\n" + "-" * 80)
    print(f"  {title}")
    print("-" * 80)


def demo_all_features():
    """演示所有功能"""

    print_banner("量化交易系统 - 完整功能演示")
    print(f"\n演示时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # ==================== 第一部分：新闻情绪系统 ====================
    print_banner("第一部分：新闻情绪分析系统")

    print_section("1.1 市场情绪分析")
    try:
        integration = NewsIntegration()
        sentiment = integration.get_market_sentiment()

        print(f"\n当前市场情绪:")
        print(f"  情绪得分: {sentiment['overall_score']:.2f}")
        print(f"  情绪倾向: {sentiment['overall_sentiment']}")
        print(f"  正面新闻: {sentiment['positive_news']} 条")
        print(f"  负面新闻: {sentiment['negative_news']} 条")
        print(f"  中性新闻: {sentiment['neutral_news']} 条")

        # 情绪解读
        score = sentiment['overall_score']
        if score > 0.5:
            interpretation = "市场情绪强烈正面，投资者信心充足"
        elif score > 0.2:
            interpretation = "市场情绪偏向正面，氛围较好"
        elif score > -0.2:
            interpretation = "市场情绪中性，观望情绪较重"
        elif score > -0.5:
            interpretation = "市场情绪偏向负面，谨慎情绪上升"
        else:
            interpretation = "市场情绪强烈负面，恐慌情绪蔓延"

        print(f"\n情绪解读: {interpretation}")

    except Exception as e:
        print(f"\n获取失败: {e}")

    print_section("1.2 仓位调整策略")
    try:
        position_adj = integration.get_position_adjustment()

        print(f"\n仓位调整系数: {position_adj:.2f}")
        print(f"调整幅度: {(position_adj - 1) * 100:+.1f}%")

        # 示例计算
        base_positions = [30000, 50000, 100000]
        print(f"\n仓位调整示例:")
        for base in base_positions:
            adjusted = base * position_adj
            diff = adjusted - base
            print(f"  {base:>7,}元 -> {adjusted:>7,.0f}元 (差额: {diff:+,.0f}元)")

    except Exception as e:
        print(f"\n计算失败: {e}")

    print_section("1.3 策略选择建议")
    try:
        strategy = integration.get_trading_strategy()
        should_trade = integration.should_trade_today()

        strategy_map = {
            'aggressive': '激进策略 - 积极开仓，追求高收益',
            'moderate': '稳健策略 - 适度开仓，平衡风险收益',
            'balanced': '平衡策略 - 正常操作，保持中性',
            'conservative': '保守策略 - 谨慎开仓，控制风险',
            'defensive': '防守策略 - 减少仓位，规避风险'
        }

        print(f"\n推荐策略: {strategy}")
        print(f"策略说明: {strategy_map.get(strategy, '未知')}")
        print(f"是否交易: {'是' if should_trade else '否 (建议观望)'}")

    except Exception as e:
        print(f"\n获取失败: {e}")

    # ==================== 第二部分：交易决策系统 ====================
    print_banner("第二部分：智能交易决策系统")

    print_section("2.1 动态风险参数")

    base_stop_loss = 0.05
    base_take_profit = 0.15

    if sentiment['overall_score'] > 0.3:
        stop_loss = base_stop_loss * 1.1
        take_profit = base_take_profit * 1.2
        reason = "市场情绪乐观，放宽止损，提高止盈"
    elif sentiment['overall_score'] < -0.3:
        stop_loss = base_stop_loss * 0.8
        take_profit = base_take_profit * 0.8
        reason = "市场情绪悲观，收紧止损，快速止盈"
    else:
        stop_loss = base_stop_loss
        take_profit = base_take_profit
        reason = "市场情绪中性，使用标准参数"

    print(f"\n基础参数:")
    print(f"  止损: {base_stop_loss*100:.1f}%")
    print(f"  止盈: {base_take_profit*100:.1f}%")

    print(f"\n调整后参数:")
    print(f"  止损: {stop_loss*100:.1f}% (调整: {(stop_loss/base_stop_loss-1)*100:+.1f}%)")
    print(f"  止盈: {take_profit*100:.1f}% (调整: {(take_profit/base_take_profit-1)*100:+.1f}%)")
    print(f"  盈亏比: 1:{take_profit/stop_loss:.2f}")

    print(f"\n调整原因: {reason}")

    print_section("2.2 交易计划生成")

    account_value = 1000000
    base_position_pct = 0.05
    base_position = account_value * base_position_pct
    adjusted_position = base_position * position_adj

    print(f"\n账户信息:")
    print(f"  总资金: {account_value:,}元")
    print(f"  可用资金: {account_value:,}元")

    print(f"\n开仓计划:")
    print(f"  基础仓位: {base_position:,.0f}元 ({base_position_pct*100:.1f}%)")
    print(f"  调整后仓位: {adjusted_position:,.0f}元")
    print(f"  调整幅度: {(position_adj-1)*100:+.1f}%")

    print(f"\n风险收益分析:")
    potential_profit = adjusted_position * take_profit
    potential_loss = adjusted_position * stop_loss
    print(f"  潜在收益: {potential_profit:,.0f}元 (+{take_profit*100:.1f}%)")
    print(f"  潜在亏损: {potential_loss:,.0f}元 (-{stop_loss*100:.1f}%)")
    print(f"  盈亏比: 1:{take_profit/stop_loss:.2f}")

    if take_profit/stop_loss >= 2.5:
        assessment = "优秀 - 盈亏比很好，值得尝试"
    elif take_profit/stop_loss >= 2.0:
        assessment = "良好 - 盈亏比合理，可以操作"
    elif take_profit/stop_loss >= 1.5:
        assessment = "一般 - 盈亏比偏低，需谨慎"
    else:
        assessment = "较差 - 盈亏比不佳，建议观望"

    print(f"  评估: {assessment}")

    # ==================== 第三部分：学习系统 ====================
    print_banner("第三部分：持续学习系统")

    print_section("3.1 最佳参数")

    param_file = 'data/learning_results/best_parameters.json'
    if os.path.exists(param_file):
        with open(param_file, 'r') as f:
            params = json.load(f)

        print(f"\n当前最佳参数:")
        print(f"  短期均线: {params.get('short_ma', 'N/A')} 日")
        print(f"  长期均线: {params.get('long_ma', 'N/A')} 日")
        print(f"  成交量阈值: {params.get('volume_threshold', 'N/A'):.2f} 倍")
        print(f"  止损比例: {params.get('stop_loss', 0)*100:.2f}%")
        print(f"  止盈比例: {params.get('take_profit', 0)*100:.2f}%")
        print(f"  优化得分: {params.get('score', 'N/A')}")
    else:
        print("\n未找到学习结果")

    print_section("3.2 学习状态")

    log_file = 'logs/continuous_learning.log'
    if os.path.exists(log_file):
        with open(log_file, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()

        print(f"\n学习日志:")
        print(f"  总行数: {len(lines)}")
        if lines:
            print(f"  最后更新: {lines[-1][:19] if len(lines[-1]) > 19 else '未知'}")

        # 统计推荐次数
        recommendations = [line for line in lines if '推荐完成' in line]
        print(f"  推荐次数: {len(recommendations)}")
    else:
        print("\n学习日志: 未找到")

    # ==================== 第四部分：系统状态 ====================
    print_banner("第四部分：系统运行状态")

    print_section("4.1 数据状态")

    news_dir = 'data/news'
    if os.path.exists(news_dir):
        json_files = [f for f in os.listdir(news_dir) if f.endswith('.json')]
        md_files = [f for f in os.listdir(news_dir) if f.endswith('.md')]

        print(f"\n新闻数据:")
        print(f"  JSON文件: {len(json_files)} 个")
        print(f"  报告文件: {len(md_files)} 个")

        if json_files:
            latest = sorted(json_files)[-1]
            print(f"  最新数据: {latest}")
    else:
        print("\n新闻数据: 目录不存在")

    print_section("4.2 模型状态")

    model_dirs = [
        ('data/models', '机器学习模型'),
        ('data/dl_models', '深度学习模型')
    ]

    for dir_path, name in model_dirs:
        if os.path.exists(dir_path):
            files = os.listdir(dir_path)
            print(f"\n{name}:")
            print(f"  文件数: {len(files)}")
            if files:
                for f in files[:3]:
                    print(f"    - {f}")
        else:
            print(f"\n{name}: 目录不存在")

    # ==================== 第五部分：使用建议 ====================
    print_banner("第五部分：使用建议和总结")

    print_section("5.1 今日操作建议")

    if should_trade:
        if sentiment['overall_score'] > 0.5:
            print("\n[建议] 积极开仓")
            print("  理由: 市场情绪强烈正面")
            print("  操作: 按调整后仓位开仓")
            print("  注意: 设置动态止损止盈")
        elif sentiment['overall_score'] > 0.2:
            print("\n[建议] 适度开仓")
            print("  理由: 市场情绪偏向正面")
            print("  操作: 适度增加仓位")
            print("  注意: 保持风险控制")
        elif sentiment['overall_score'] < -0.2:
            print("\n[建议] 谨慎操作")
            print("  理由: 市场情绪偏向负面")
            print("  操作: 减少仓位，快速止盈")
            print("  注意: 严格止损")
        else:
            print("\n[建议] 正常操作")
            print("  理由: 市场情绪中性")
            print("  操作: 按标准参数执行")
            print("  注意: 关注市场变化")
    else:
        print("\n[建议] 暂停交易")
        print("  理由: 市场情绪极度悲观")
        print("  操作: 观望为主，等待企稳")
        print("  注意: 保护资金安全")

    print_section("5.2 风险提示")

    print("\n重要提示:")
    print("  1. 新闻情绪仅供参考，不应作为唯一决策依据")
    print("  2. 始终设置止损，控制单笔风险")
    print("  3. 不要过度交易，保持理性")
    print("  4. 定期回顾和优化策略")
    print("  5. 关注市场基本面变化")

    print_section("5.3 系统优势")

    print("\n核心优势:")
    print("  [+] 多维度决策 - 技术指标 + 新闻情绪")
    print("  [+] 动态调整 - 根据市场环境自适应")
    print("  [+] 风险控制 - 智能止损止盈")
    print("  [+] 持续学习 - 不断优化改进")
    print("  [+] 自动化 - 减少人为干预")

    # ==================== 总结 ====================
    print_banner("演示完成")

    print("\n系统功能总结:")
    print("  [1] 新闻情绪分析 - 自动分析市场情绪")
    print("  [2] 动态仓位管理 - 根据情绪调整仓位")
    print("  [3] 智能风险控制 - 动态止损止盈")
    print("  [4] 持续学习优化 - 自动优化参数")
    print("  [5] 完整交易流程 - 从分析到执行")

    print("\n快速使用:")
    print("  - 运行 START.bat 启动系统")
    print("  - 选择 [2] 查看交易建议")
    print("  - 选择 [3] 更新新闻数据")
    print("  - 根据建议执行交易")

    print("\n" + "=" * 80)
    print(f"演示结束 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)


if __name__ == '__main__':
    try:
        demo_all_features()
    except Exception as e:
        print(f"\n演示出错: {e}")
        import traceback
        traceback.print_exc()
