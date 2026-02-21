"""
持仓分析和操作建议
基于实时数据提供风险评估和交易建议
"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from datetime import datetime
import json

# 读取实时持仓数据
with open('data/realtime_positions.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

positions = data['positions']
summary = data['summary']

print("=" * 80)
print("📊 持仓深度分析与操作建议")
print("=" * 80)
print(f"\n分析时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print(f"数据更新: {data['update_time']}\n")

# 分析每只股票
print("=" * 80)
print("📈 个股分析")
print("=" * 80)

recommendations = []

for pos in positions:
    if 'current_price' not in pos:
        continue

    name = pos['name']
    code = pos['code']
    profit_loss_pct = pos['profit_loss_pct']
    market_value = pos['market_value']
    change_pct = pos['change_pct']

    print(f"\n### {name} ({code})")
    print("─" * 80)

    # 计算持仓占比
    position_ratio = (market_value / summary['total_market_value']) * 100
    print(f"持仓占比: {position_ratio:.2f}%")
    print(f"盈亏情况: {profit_loss_pct:+.2f}%")
    print(f"今日涨跌: {change_pct:+.2f}%")

    # 风险等级评估
    if profit_loss_pct < -50:
        risk_level = "🔴 极高风险"
        risk_score = 5
    elif profit_loss_pct < -20:
        risk_level = "🟠 高风险"
        risk_score = 4
    elif profit_loss_pct < -10:
        risk_level = "🟡 中等风险"
        risk_score = 3
    elif profit_loss_pct < 0:
        risk_level = "🟢 低风险"
        risk_score = 2
    else:
        risk_level = "🔵 盈利状态"
        risk_score = 1

    print(f"风险等级: {risk_level}")

    # 操作建议
    action = ""
    reason = []
    priority = 0

    # 消费50 ETF - 严重亏损
    if code == "sz159928":
        if profit_loss_pct < -90:
            action = "🚨 立即止损"
            reason.append(f"亏损已达 {profit_loss_pct:.2f}%，远超止损线")
            reason.append("继续持有风险极大，建议立即清仓")
            reason.append("即使亏损严重，及时止损可保留剩余资金")
            priority = 10

    # ST股票 - 特殊风险
    elif "ST" in name:
        action = "⚠️ 密切关注"
        reason.append("ST股票存在退市风险")
        reason.append(f"当前亏损 {profit_loss_pct:.2f}%")
        if profit_loss_pct < -10:
            reason.append("建议设置止损线在 -10% 到 -15%")
            action = "⚠️ 考虑减仓"
            priority = 8
        else:
            reason.append("可继续观察，但需设置严格止损")
            priority = 6

    # 持仓占比过高
    elif position_ratio > 50:
        action = "📉 建议减仓"
        reason.append(f"持仓占比 {position_ratio:.2f}% 过高，集中度风险大")
        reason.append("建议将单只股票持仓控制在30%以内")
        if profit_loss_pct < -5:
            reason.append(f"且当前亏损 {profit_loss_pct:.2f}%，风险进一步加大")
            priority = 7
        else:
            priority = 5

    # 亏损较大
    elif profit_loss_pct < -10:
        action = "⚠️ 考虑止损"
        reason.append(f"亏损 {profit_loss_pct:.2f}% 已超过10%警戒线")
        if change_pct < -2:
            reason.append("今日继续下跌，趋势不佳")
            priority = 7
        else:
            reason.append("可设置止损线，跌破则离场")
            priority = 5

    # 小幅亏损
    elif profit_loss_pct < -3:
        action = "👀 持有观察"
        reason.append(f"小幅亏损 {profit_loss_pct:.2f}%，可继续观察")
        reason.append("建议设置止损线在 -8% 到 -10%")
        if change_pct > 0:
            reason.append("今日上涨，可能有反弹机会")
        priority = 3

    # 盈利状态
    else:
        action = "✅ 持有或止盈"
        reason.append(f"当前盈利 {profit_loss_pct:.2f}%")
        if profit_loss_pct > 20:
            reason.append("盈利较好，可考虑部分止盈")
            priority = 4
        else:
            reason.append("可继续持有，设置移动止盈")
            priority = 2

    print(f"\n操作建议: {action}")
    print("理由:")
    for i, r in enumerate(reason, 1):
        print(f"  {i}. {r}")

    # 具体操作方案
    print("\n具体方案:")
    if priority >= 8:
        print("  • 时机: 尽快执行（1-2个交易日内）")
        if "止损" in action:
            print(f"  • 操作: 分批卖出或一次性清仓")
            print(f"  • 目标: 止损离场，保留剩余资金")
    elif priority >= 5:
        print("  • 时机: 近期关注（3-5个交易日内）")
        if "减仓" in action:
            print(f"  • 操作: 减持30-50%仓位")
            print(f"  • 目标: 降低集中度风险")
    else:
        print("  • 时机: 持续观察")
        print(f"  • 操作: 保持现有仓位")
        print(f"  • 目标: 等待更好的买卖时机")

    recommendations.append({
        'name': name,
        'code': code,
        'action': action,
        'priority': priority,
        'risk_score': risk_score,
        'profit_loss_pct': profit_loss_pct,
        'position_ratio': position_ratio
    })

# 整体账户分析
print("\n" + "=" * 80)
print("💼 账户整体分析")
print("=" * 80)

total_pct = summary['total_profit_loss_pct']
print(f"\n当前状态: 账户整体亏损 {total_pct:.2f}%")

# 风险评估
print("\n风险评估:")
if total_pct < -10:
    print("  🔴 账户风险等级: 高")
    print("  • 整体亏损超过10%，需要采取行动")
    print("  • 建议优化持仓结构，降低风险")
elif total_pct < -5:
    print("  🟡 账户风险等级: 中")
    print("  • 整体亏损在可控范围内")
    print("  • 需要密切关注，防止进一步扩大")
else:
    print("  🟢 账户风险等级: 低")
    print("  • 整体亏损较小")
    print("  • 保持当前策略，等待市场机会")

# 持仓结构分析
print("\n持仓结构:")
sorted_positions = sorted([p for p in positions if 'market_value' in p],
                         key=lambda x: x['market_value'], reverse=True)

for pos in sorted_positions:
    ratio = (pos['market_value'] / summary['total_market_value']) * 100
    print(f"  • {pos['name']}: {ratio:.2f}%")

print("\n结构问题:")
max_ratio = max([p['market_value'] / summary['total_market_value'] * 100
                for p in sorted_positions])
if max_ratio > 50:
    print("  ⚠️ 单只股票占比过高，集中度风险大")
    print("  建议: 将单只股票持仓控制在30%以内")
elif max_ratio > 30:
    print("  ⚠️ 持仓集中度偏高")
    print("  建议: 适当分散投资")
else:
    print("  ✅ 持仓分散度合理")

# 优先级操作清单
print("\n" + "=" * 80)
print("📋 操作优先级清单")
print("=" * 80)

sorted_recs = sorted(recommendations, key=lambda x: x['priority'], reverse=True)

print("\n按优先级排序:")
for i, rec in enumerate(sorted_recs, 1):
    if rec['priority'] >= 5:
        urgency = "🔴 紧急"
    elif rec['priority'] >= 3:
        urgency = "🟡 关注"
    else:
        urgency = "🟢 观察"

    print(f"\n{i}. {urgency} - {rec['name']} ({rec['code']})")
    print(f"   操作: {rec['action']}")
    print(f"   盈亏: {rec['profit_loss_pct']:+.2f}% | 占比: {rec['position_ratio']:.2f}%")

# 止损建议
print("\n" + "=" * 80)
print("🛡️ 止损设置建议")
print("=" * 80)

print("\n建议为每只股票设置止损线:")
for pos in sorted_positions:
    name = pos['name']
    code = pos['code']
    current_price = pos['current_price']
    profit_loss_pct = pos['profit_loss_pct']

    # 根据当前盈亏情况设置止损线
    if profit_loss_pct < -20:
        stop_loss_pct = -25  # 已经亏损较多，设置较宽止损
    elif profit_loss_pct < -10:
        stop_loss_pct = -15
    elif profit_loss_pct < 0:
        stop_loss_pct = -10
    else:
        stop_loss_pct = -5  # 盈利状态，设置保护性止损

    stop_loss_price = current_price * (1 + stop_loss_pct / 100)

    print(f"\n{name} ({code}):")
    print(f"  当前价格: ¥{current_price:.3f}")
    print(f"  建议止损价: ¥{stop_loss_price:.3f} ({stop_loss_pct}%)")
    print(f"  触发条件: 跌破 ¥{stop_loss_price:.3f} 时考虑止损")

# 总结建议
print("\n" + "=" * 80)
print("💡 总结与建议")
print("=" * 80)

print("\n立即行动项:")
urgent_items = [r for r in sorted_recs if r['priority'] >= 8]
if urgent_items:
    for item in urgent_items:
        print(f"  • {item['name']}: {item['action']}")
else:
    print("  • 暂无紧急操作项")

print("\n近期关注项:")
watch_items = [r for r in sorted_recs if 5 <= r['priority'] < 8]
if watch_items:
    for item in watch_items:
        print(f"  • {item['name']}: {item['action']}")
else:
    print("  • 暂无需要特别关注的项目")

print("\n风险管理建议:")
print("  1. 设置止损: 为每只股票设置明确的止损线，严格执行")
print("  2. 控制仓位: 单只股票不超过总资产的30%")
print("  3. 保留现金: 建议保留10-20%现金应对市场波动")
print("  4. 分散投资: 避免过度集中在单一行业或板块")
print("  5. 定期复盘: 每周复盘一次，及时调整策略")

print("\n下一步行动:")
print("  1. 根据优先级清单执行操作")
print("  2. 设置价格提醒，监控止损线")
print("  3. 关注市场动态和个股新闻")
print("  4. 记录每次操作的理由和结果")

print("\n" + "=" * 80)
print("⚠️ 免责声明")
print("=" * 80)
print("以上分析和建议仅供参考，不构成投资建议。")
print("投资有风险，决策需谨慎。请根据自身情况做出判断。")
print("=" * 80)

# 保存分析报告
report = {
    'analysis_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    'data_time': data['update_time'],
    'recommendations': recommendations,
    'summary': summary,
    'urgent_actions': [r for r in sorted_recs if r['priority'] >= 8],
    'watch_list': [r for r in sorted_recs if 5 <= r['priority'] < 8]
}

with open('data/position_analysis.json', 'w', encoding='utf-8') as f:
    json.dump(report, f, ensure_ascii=False, indent=2)

print("\n✓ 分析报告已保存到 data/position_analysis.json")
