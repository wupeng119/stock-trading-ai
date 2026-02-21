"""
手动更新持仓信息
用于输入准确的持仓数据
"""
import json
import sys
import io
from datetime import datetime
from pathlib import Path

# 设置输出编码
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

print("=" * 80)
print("📝 手动更新持仓信息")
print("=" * 80)
print()
print("请输入您的实际持仓信息（输入 'done' 完成）")
print()

positions = []

while True:
    print("-" * 80)
    stock_code = input("股票代码（如 sz300735，输入 done 完成）: ").strip()

    if stock_code.lower() == 'done':
        break

    if not stock_code:
        continue

    stock_name = input("股票名称: ").strip()
    quantity = int(input("持仓数量（股）: ").strip())
    cost_price = float(input("成本价格（元）: ").strip())
    current_price = float(input("当前价格（元，可选，按回车跳过）: ").strip() or "0")

    position = {
        "code": stock_code,
        "name": stock_name,
        "quantity": quantity,
        "cost_price": cost_price
    }

    if current_price > 0:
        position["current_price"] = current_price
        position["position_cost"] = quantity * cost_price
        position["market_value"] = quantity * current_price
        position["profit_loss"] = position["market_value"] - position["position_cost"]
        position["profit_loss_pct"] = (position["profit_loss"] / position["position_cost"]) * 100

    positions.append(position)
    print(f"✓ 已添加: {stock_name} ({stock_code})")
    print()

if not positions:
    print("未输入任何持仓信息")
    sys.exit(0)

# 保存到配置文件
config_data = {
    "positions": {},
    "available_cash": 0,
    "update_time": datetime.now().isoformat()
}

for pos in positions:
    config_data["positions"][pos["code"]] = {
        "名称": pos["name"],
        "数量": pos["quantity"],
        "成本": pos["cost_price"]
    }

# 保存到 positions.json
with open('data/positions.json', 'w', encoding='utf-8') as f:
    json.dump(config_data, f, ensure_ascii=False, indent=2)

print()
print("=" * 80)
print("✓ 持仓信息已保存到 data/positions.json")
print("=" * 80)
print()

# 显示摘要
print("持仓摘要:")
for pos in positions:
    print(f"  • {pos['name']} ({pos['code']}): {pos['quantity']:,}股, 成本¥{pos['cost_price']:.3f}")

print()
print("下一步:")
print("  1. 运行 'python get_positions_realtime.py' 获取实时价格")
print("  2. 运行 'python push_positions_now.py' 推送到微信")
print()
