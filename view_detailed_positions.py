"""
查看详细持仓信息
"""
import json
import sys
import io
from datetime import datetime
from pathlib import Path

# 设置输出编码
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# 读取持仓数据
positions_file = Path('data/latest_positions_update.json')

if positions_file.exists():
    with open(positions_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    print("=" * 80)
    print("📊 持仓详细信息")
    print("=" * 80)
    print(f"\n更新时间: {data['update_time']}")
    print(f"持仓数量: {len(data['positions'])} 只\n")

    # 账户总览
    summary = data['summary']
    print("=" * 80)
    print("💰 账户总览")
    print("=" * 80)
    print(f"总成本:   ¥{summary['total_cost']:>15,.2f}")
    print(f"总市值:   ¥{summary['total_market_value']:>15,.2f}")
    print(f"总盈亏:   ¥{summary['total_profit_loss']:>15,.2f}")
    print(f"盈亏率:   {summary['total_profit_loss_pct']:>15.2f}%")

    # 持仓明细
    print("\n" + "=" * 80)
    print("📈 持仓明细")
    print("=" * 80)

    # 按盈亏排序
    sorted_positions = sorted(data['positions'], key=lambda x: x['profit_loss_pct'], reverse=True)

    for i, pos in enumerate(sorted_positions, 1):
        # 选择图标
        if pos['profit_loss_pct'] >= 0:
            icon = "🟢"
        elif pos['profit_loss_pct'] >= -5:
            icon = "🟡"
        else:
            icon = "🔴"

        print(f"\n{i}. {icon} {pos['name']} ({pos['code']})")
        print(f"   持仓数量: {pos['quantity']:>10,} 股")
        print(f"   成本价格: ¥{pos['cost_price']:>10.3f}")
        print(f"   当前价格: ¥{pos['current_price']:>10.3f}")
        print(f"   今日涨跌: {pos['change_pct']:>10.2f}%")
        print(f"   持仓成本: ¥{pos['position_cost']:>10,.2f}")
        print(f"   持仓市值: ¥{pos['market_value']:>10,.2f}")
        print(f"   浮动盈亏: ¥{pos['profit_loss']:>10,.2f} ({pos['profit_loss_pct']:+.2f}%)")

        # 风险提示
        if pos['profit_loss_pct'] < -10:
            print(f"   ⚠️  严重亏损！建议止损")
        elif pos['profit_loss_pct'] < -5:
            print(f"   ⚠️  亏损较大，需关注")
        elif pos['profit_loss_pct'] > 20:
            print(f"   ✅ 盈利良好，可考虑止盈")

    # 统计信息
    print("\n" + "=" * 80)
    print("📊 统计信息")
    print("=" * 80)

    profit_count = sum(1 for p in data['positions'] if p['profit_loss_pct'] > 0)
    loss_count = len(data['positions']) - profit_count
    win_rate = (profit_count / len(data['positions']) * 100) if len(data['positions']) > 0 else 0

    print(f"盈利股票: {profit_count} 只")
    print(f"亏损股票: {loss_count} 只")
    print(f"胜率:     {win_rate:.1f}%")

    # 风险分析
    print("\n" + "=" * 80)
    print("⚠️  风险分析")
    print("=" * 80)

    high_risk = [p for p in data['positions'] if p['profit_loss_pct'] < -5]
    if high_risk:
        print(f"\n高风险持仓 ({len(high_risk)} 只):")
        for p in high_risk:
            print(f"  • {p['name']}: 亏损 {abs(p['profit_loss_pct']):.2f}%")
            if 'ST' in p['name']:
                print(f"    ⚠️  ST股票，退市风险高")

    # 仓位分析
    print("\n仓位分析:")
    for p in data['positions']:
        position_ratio = (p['market_value'] / summary['total_market_value'] * 100)
        print(f"  • {p['name']}: {position_ratio:.1f}%", end="")
        if position_ratio > 50:
            print(" ⚠️  仓位过重")
        else:
            print()

    # 操作建议
    print("\n" + "=" * 80)
    print("💡 操作建议")
    print("=" * 80)

    print("\n1. 整体策略:")
    if summary['total_profit_loss_pct'] < -10:
        print("   • 整体亏损较大，建议重新评估持仓")
        print("   • 考虑止损亏损最大的股票")
    elif summary['total_profit_loss_pct'] < 0:
        print("   • 整体小幅亏损，继续观察")
        print("   • 关注个股风险，及时止损")
    else:
        print("   • 整体盈利，保持策略")
        print("   • 注意及时止盈")

    print("\n2. 个股建议:")
    for p in sorted_positions:
        if p['profit_loss_pct'] < -10:
            print(f"   • {p['name']}: 严重亏损 {abs(p['profit_loss_pct']):.2f}%，建议止损")
        elif p['profit_loss_pct'] < -5:
            print(f"   • {p['name']}: 亏损 {abs(p['profit_loss_pct']):.2f}%，设置止损线")
        elif p['profit_loss_pct'] > 20:
            print(f"   • {p['name']}: 盈利 {p['profit_loss_pct']:.2f}%，可考虑部分止盈")

    print("\n3. 风险控制:")
    print("   • 建议单只股票仓位不超过30%")
    print("   • 保持10-20%现金应对波动")
    print("   • ST股票风险高，建议减仓")

    print("\n" + "=" * 80)

else:
    print("未找到持仓数据文件")
    print("文件路径:", positions_file)
