"""
立即推送持仓信息到微信
"""
import json
import sys
import io
from datetime import datetime
from pathlib import Path
from wechat_notifier import WeChatNotifier

# 设置输出编码
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# 读取持仓数据
positions_file = Path('data/latest_positions_update.json')

if not positions_file.exists():
    print("❌ 未找到持仓数据文件")
    sys.exit(1)

with open(positions_file, 'r', encoding='utf-8') as f:
    data = json.load(f)

# 构建推送消息
now = datetime.now()
summary = data['summary']

message = f"""
## 更新时间
{now.strftime('%Y-%m-%d %H:%M:%S')}

## 💰 账户总览

- 总成本: ¥{summary['total_cost']:,.2f}
- 总市值: ¥{summary['total_market_value']:,.2f}
- 总盈亏: ¥{summary['total_profit_loss']:+,.2f}
- 盈亏率: {summary['total_profit_loss_pct']:+.2f}%

---

## 📈 持仓明细

持仓数量: {len(data['positions'])} 只

"""

# 按盈亏排序
sorted_positions = sorted(data['positions'], key=lambda x: x['profit_loss_pct'], reverse=True)

for pos in sorted_positions:
    profit_pct = pos['profit_loss_pct']
    profit = pos['profit_loss']

    # 选择图标
    if profit_pct >= 5:
        icon = "🟢"
    elif profit_pct >= 0:
        icon = "🔵"
    elif profit_pct >= -5:
        icon = "🟡"
    else:
        icon = "🔴"

    message += f"""
### {icon} {pos['name']} ({pos['code']})
- 数量: {pos['quantity']:,} 股
- 成本: ¥{pos['cost_price']:.3f}
- 现价: ¥{pos['current_price']:.3f}
- 今日: {pos['change_pct']:+.2f}%
- 盈亏: ¥{profit:+,.2f} ({profit_pct:+.2f}%)
"""

    # 风险提示
    if profit_pct < -10:
        message += "- ⚠️ **严重亏损！建议止损**\n"
    elif profit_pct < -5:
        message += "- ⚠️ **亏损较大，需关注**\n"
    elif profit_pct > 20:
        message += "- ✅ **盈利良好，可考虑止盈**\n"

    # ST股票提示
    if 'ST' in pos['name']:
        message += "- ⚠️ **ST股票，退市风险高**\n"

message += """
---

## 📊 统计信息

"""

# 计算统计信息
profit_count = sum(1 for p in data['positions'] if p['profit_loss_pct'] > 0)
loss_count = len(data['positions']) - profit_count
win_rate = (profit_count / len(data['positions']) * 100) if len(data['positions']) > 0 else 0

message += f"""
- 盈利股票: {profit_count} 只
- 亏损股票: {loss_count} 只
- 胜率: {win_rate:.1f}%
"""

# 仓位分析
message += "\n\n## 📊 仓位分析\n\n"
for p in data['positions']:
    position_ratio = (p['market_value'] / summary['total_market_value'] * 100)
    message += f"- {p['name']}: {position_ratio:.1f}%"
    if position_ratio > 50:
        message += " ⚠️ **仓位过重**"
    message += "\n"

# 操作建议
message += "\n---\n\n## 💡 操作建议\n\n"

if summary['total_profit_loss_pct'] < -10:
    message += "**整体策略**: 整体亏损较大，建议重新评估持仓\n\n"
elif summary['total_profit_loss_pct'] < 0:
    message += "**整体策略**: 整体小幅亏损，继续观察，关注个股风险\n\n"
else:
    message += "**整体策略**: 整体盈利，保持策略，注意及时止盈\n\n"

# 高风险持仓
high_risk = [p for p in data['positions'] if p['profit_loss_pct'] < -5]
if high_risk:
    message += "**高风险持仓**:\n"
    for p in high_risk:
        message += f"- {p['name']}: 亏损 {abs(p['profit_loss_pct']):.2f}%，建议设置止损\n"
    message += "\n"

# 仓位建议
heavy_positions = [p for p in data['positions']
                   if (p['market_value'] / summary['total_market_value'] * 100) > 30]
if heavy_positions:
    message += "**仓位建议**:\n"
    for p in heavy_positions:
        ratio = (p['market_value'] / summary['total_market_value'] * 100)
        message += f"- {p['name']}: 仓位 {ratio:.1f}%，建议减仓至30%以下\n"

message += """
---

*量化交易系统 - 持仓实时推送*
"""

# 推送到微信
notifier = WeChatNotifier()
title = "📊 持仓实时信息"

print("正在推送持仓信息到微信...")
success = notifier.send(title, message, level='INFO')

if success:
    print("✅ 持仓信息已推送到微信")
else:
    print("❌ 推送失败，请检查微信配置")
