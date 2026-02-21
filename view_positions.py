"""
查看真实持仓数据（从JSON文件读取）
"""
import json
from datetime import datetime

# 读取持仓数据
with open('data/positions.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

positions = data.get('positions', {})
available_cash = data.get('available_cash', 0)
update_time = data.get('update_time', '')

print("=" * 70)
print("持仓数据（从文件读取）")
print("=" * 70)
print(f"更新时间: {update_time}")
print(f"可用资金: {available_cash:,.2f} 元")
print()

print("=" * 70)
print("持仓明细")
print("=" * 70)
print(f"持仓数量: {len(positions)} 只")
print()

if len(positions) == 0:
    print("当前无持仓")
else:
    print(f"{'股票代码':<12} {'名称':<12} {'数量':<10} {'成本价':<10}")
    print("-" * 70)

    total_cost = 0
    for code, info in positions.items():
        name = info.get('名称', '')
        quantity = info.get('数量', 0)
        cost = info.get('成本', 0)
        position_cost = quantity * cost
        total_cost += position_cost

        print(f"{code:<12} {name:<12} {quantity:<10} {cost:<10.3f}")

    print("-" * 70)
    print(f"总持仓成本: {total_cost:,.2f} 元")
    print(f"可用资金: {available_cash:,.2f} 元")
    print(f"总资产: {total_cost + available_cash:,.2f} 元")

print("=" * 70)

# 读取实时持仓数据（如果存在）
try:
    with open('data/realtime_positions.json', 'r', encoding='utf-8') as f:
        realtime_data = json.load(f)

    print()
    print("=" * 70)
    print("实时持仓数据（含盈亏）")
    print("=" * 70)
    print(f"更新时间: {realtime_data.get('update_time', '')}")
    print()

    realtime_positions = realtime_data.get('positions', [])
    if realtime_positions:
        print(f"{'股票':<10} {'代码':<12} {'数量':<8} {'成本价':<8} {'当前价':<8} {'盈亏':<12} {'盈亏率':<10}")
        print("-" * 70)

        for pos in realtime_positions:
            name = pos.get('name', '')
            code = pos.get('code', '')
            quantity = pos.get('quantity', 0)
            cost_price = pos.get('cost_price', 0)
            current_price = pos.get('current_price', 0)
            profit_loss = pos.get('profit_loss', 0)
            profit_loss_pct = pos.get('profit_loss_pct', 0)

            print(f"{name:<10} {code:<12} {quantity:<8} {cost_price:<8.2f} {current_price:<8.2f} "
                  f"{profit_loss:<12.2f} {profit_loss_pct:<10.2f}%")

        summary = realtime_data.get('summary', {})
        print("-" * 70)
        print(f"总持仓成本: {summary.get('total_cost', 0):,.2f} 元")
        print(f"总市值: {summary.get('total_market_value', 0):,.2f} 元")
        print(f"总盈亏: {summary.get('total_profit_loss', 0):,.2f} 元 ({summary.get('total_profit_loss_pct', 0):.2f}%)")
        print(f"可用资金: {available_cash:,.2f} 元")
        print(f"总资产: {summary.get('total_market_value', 0) + available_cash:,.2f} 元")

    print("=" * 70)

except FileNotFoundError:
    pass
