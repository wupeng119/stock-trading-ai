"""
完整演示：新闻情绪驱动的交易决策
展示从新闻爬取到交易执行的完整流程
"""

from news_integration_example import NewsIntegration
from datetime import datetime


def demo_complete_workflow():
    """演示完整工作流程"""
    print("=" * 80)
    print("新闻情绪驱动的量化交易系统 - 完整演示")
    print("=" * 80)

    integration = NewsIntegration()

    # 步骤1: 获取市场情绪
    print("\n[步骤1] 获取市场情绪分析")
    print("-" * 80)

    sentiment = integration.get_market_sentiment()

    print(f"情绪得分: {sentiment['overall_score']:.2f}")
    print(f"情绪倾向: {sentiment['overall_sentiment']}")
    print(f"正面新闻: {sentiment['positive_news']} 条")
    print(f"负面新闻: {sentiment['negative_news']} 条")
    print(f"中性新闻: {sentiment['neutral_news']} 条")

    # 步骤2: 计算仓位调整
    print("\n[步骤2] 计算仓位调整策略")
    print("-" * 80)

    position_adj = integration.get_position_adjustment()

    print(f"仓位调整系数: {position_adj:.2f}")
    print(f"调整幅度: {(position_adj - 1) * 100:+.1f}%")

    # 步骤3: 确定交易策略
    print("\n[步骤3] 确定交易策略")
    print("-" * 80)

    strategy = integration.get_trading_strategy()
    should_trade = integration.should_trade_today()

    strategy_desc = {
        'aggressive': '激进策略 - 积极开仓，追求高收益',
        'moderate': '稳健策略 - 适度开仓，平衡风险收益',
        'balanced': '平衡策略 - 正常操作，保持中性',
        'conservative': '保守策略 - 谨慎开仓，控制风险',
        'defensive': '防守策略 - 减少仓位，规避风险'
    }

    print(f"推荐策略: {strategy}")
    print(f"策略说明: {strategy_desc.get(strategy, '未知策略')}")
    print(f"是否交易: {'是' if should_trade else '否 (建议观望)'}")

    # 步骤4: 模拟交易决策
    print("\n[步骤4] 模拟交易决策")
    print("-" * 80)

    # 假设账户信息
    total_capital = 1000000  # 总资金100万
    current_position = 0     # 当前持仓0
    available_cash = 1000000 # 可用资金100万

    # 基础仓位配置
    base_position_pct = 0.05  # 单次开仓5%
    base_position_value = total_capital * base_position_pct

    # 根据情绪调整仓位
    adjusted_position_value = base_position_value * position_adj

    print(f"账户总资金: {total_capital:,.0f} 元")
    print(f"可用资金: {available_cash:,.0f} 元")
    print(f"当前持仓: {current_position:,.0f} 元")

    print(f"\n基础开仓金额: {base_position_value:,.0f} 元 ({base_position_pct*100:.1f}%)")
    print(f"调整后开仓金额: {adjusted_position_value:,.0f} 元")
    print(f"调整差额: {adjusted_position_value - base_position_value:+,.0f} 元")

    # 步骤5: 风险参数调整
    print("\n[步骤5] 风险参数调整")
    print("-" * 80)

    # 基础风险参数
    base_stop_loss = 0.05    # 5%止损
    base_take_profit = 0.15  # 15%止盈

    # 根据情绪调整
    score = sentiment['overall_score']

    if score > 0.3:
        stop_loss_adj = 1.1
        take_profit_adj = 1.2
        reason = "市场情绪乐观，放宽止损，提高止盈目标"
    elif score < -0.3:
        stop_loss_adj = 0.8
        take_profit_adj = 0.8
        reason = "市场情绪悲观，收紧止损，快速止盈"
    else:
        stop_loss_adj = 1.0
        take_profit_adj = 1.0
        reason = "市场情绪中性，使用标准参数"

    adjusted_stop_loss = base_stop_loss * stop_loss_adj
    adjusted_take_profit = base_take_profit * take_profit_adj

    print(f"基础止损: {base_stop_loss*100:.1f}% → 调整后: {adjusted_stop_loss*100:.1f}%")
    print(f"基础止盈: {base_take_profit*100:.1f}% → 调整后: {adjusted_take_profit*100:.1f}%")
    print(f"调整原因: {reason}")

    # 步骤6: 生成交易建议
    print("\n[步骤6] 交易建议总结")
    print("-" * 80)

    if not should_trade:
        print("[!] 建议: 暂停交易")
        print("原因: 市场情绪极度悲观，建议观望等待")
    else:
        if score > 0.5:
            print("[+] 建议: 积极开仓")
            print(f"   - 开仓金额: {adjusted_position_value:,.0f} 元")
            print(f"   - 止损设置: {adjusted_stop_loss*100:.1f}%")
            print(f"   - 止盈目标: {adjusted_take_profit*100:.1f}%")
            print(f"   - 预期收益: {adjusted_position_value * adjusted_take_profit:,.0f} 元")
            print(f"   - 最大风险: {adjusted_position_value * adjusted_stop_loss:,.0f} 元")
        elif score > 0.2:
            print("[+] 建议: 适度开仓")
            print(f"   - 开仓金额: {adjusted_position_value:,.0f} 元")
            print(f"   - 止损设置: {adjusted_stop_loss*100:.1f}%")
            print(f"   - 止盈目标: {adjusted_take_profit*100:.1f}%")
        elif score < -0.2:
            print("[!] 建议: 谨慎操作")
            print(f"   - 减少开仓: {adjusted_position_value:,.0f} 元")
            print(f"   - 收紧止损: {adjusted_stop_loss*100:.1f}%")
            print(f"   - 快速止盈: {adjusted_take_profit*100:.1f}%")
        else:
            print("[=] 建议: 正常操作")
            print(f"   - 开仓金额: {adjusted_position_value:,.0f} 元")
            print(f"   - 标准止损: {adjusted_stop_loss*100:.1f}%")
            print(f"   - 标准止盈: {adjusted_take_profit*100:.1f}%")

    # 步骤7: 风险收益分析
    print("\n[步骤7] 风险收益分析")
    print("-" * 80)

    if should_trade:
        potential_profit = adjusted_position_value * adjusted_take_profit
        potential_loss = adjusted_position_value * adjusted_stop_loss
        risk_reward_ratio = adjusted_take_profit / adjusted_stop_loss

        print(f"潜在收益: {potential_profit:,.0f} 元 (+{adjusted_take_profit*100:.1f}%)")
        print(f"潜在亏损: {potential_loss:,.0f} 元 (-{adjusted_stop_loss*100:.1f}%)")
        print(f"盈亏比: 1:{risk_reward_ratio:.2f}")

        if risk_reward_ratio >= 2:
            print("评估: 盈亏比良好，值得尝试")
        elif risk_reward_ratio >= 1.5:
            print("评估: 盈亏比合理，可以操作")
        else:
            print("评估: 盈亏比偏低，需谨慎")

    print("\n" + "=" * 80)
    print(f"演示完成 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)


if __name__ == '__main__':
    demo_complete_workflow()
