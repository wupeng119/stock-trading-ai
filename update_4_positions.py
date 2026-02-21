"""
快速更新4只股票持仓
"""
import json
import sys
import io
from datetime import datetime

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

print("=" * 80)
print("📝 快速更新持仓信息（4只股票）")
print("=" * 80)
print()

positions = {}

for i in range(1, 5):
    print(f"\n第{i}只股票:")
    print("-" * 40)

    code = input("  股票代码（如 sz300735）: ").strip()
    name = input("  股票名称: ").strip()
    quantity = int(input("  持仓数量（股）: ").strip())
    cost = float(input("  成本价格（元）: ").strip())

    positions[code] = {
        "名称": name,
        "数量": quantity,
        "成本": cost
    }

    print(f"  ✓ 已添加: {name} ({code})")

# 保存配置
config_data = {
    "positions": positions,
    "available_cash": 0,
    "update_time": datetime.now().isoformat()
}

with open('data/positions.json', 'w', encoding='utf-8') as f:
    json.dump(config_data, f, ensure_ascii=False, indent=2)

print("\n" + "=" * 80)
print("✅ 持仓信息已保存")
print("=" * 80)
print("\n持仓摘要:")
for code, pos in positions.items():
    print(f"  • {pos['名称']} ({code}): {pos['数量']:,}股, 成本¥{pos['成本']:.3f}")

print("\n正在获取实时价格...")
import subprocess
subprocess.run(['python', 'get_positions_realtime.py'])

print("\n正在推送到微信...")
subprocess.run(['python', 'push_positions_now.py'])

print("\n✅ 完成！")
