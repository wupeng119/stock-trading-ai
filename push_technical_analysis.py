"""
推送技术分析和买卖建议到微信
"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from wechat_notifier import WeChatNotifier
from datetime import datetime
import json

# 读取技术分析结果
with open('data/technical_analysis_results.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

notifier = WeChatNotifier()

title = "📊 持仓技术分析与买卖建议"

message = f"""
## 分析时间
{data['analysis_time']}

---

"""

# 按操作建议分类
buy_list = []
sell_list = []
hold_list = []

for result in data['results']:
    action = result['signals']['action']
    if action == 'BUY':
        buy_list.append(result)
    elif action == 'SELL':
        sell_list.append(result)
    else:
        hold_list.append(result)

# 卖出建议（最重要，放最前面）
if sell_list:
    message += "## ❌ 建议卖出/减仓\n\n"
    for r in sell_list:
        pos = r['position']
        sig = r['signals']
        ind = sig['indicators']

        message += f"### {r['name']} ({r['code']})\n"
        message += f"**综合评分: {sig['score']}分**\n\n"
        message += f"- 现价: ¥{pos['current_price']:.3f}\n"
        message += f"- 盈亏: {pos['profit_loss_pct']:+.2f}%\n"
        message += f"- RSI: {ind['RSI']:.1f}\n"
        message += f"- MACD: {ind['MACD']:.4f}\n\n"

        message += "**卖出信号:**\n"
        for s in sig['sell_signals']:
            message += f"• {s}\n"

        message += f"\n**操作建议:**\n"
        message += f"• 建议减仓或卖出\n"
        message += f"• 反弹至¥{pos['current_price'] * 1.03:.3f}可考虑卖出\n"
        if pos['profit_loss_pct'] < -5:
            message += f"• ⚠️ 已亏损{pos['profit_loss_pct']:.2f}%，建议止损\n"
        message += "\n---\n\n"

# 持有观望
if hold_list:
    message += "## ⏸️ 建议持有观望\n\n"
    for r in hold_list:
        pos = r['position']
        sig = r['signals']
        ind = sig['indicators']

        message += f"### {r['name']} ({r['code']})\n"
        message += f"**综合评分: {sig['score']}分**\n\n"
        message += f"- 现价: ¥{pos['current_price']:.3f}\n"
        message += f"- 盈亏: {pos['profit_loss_pct']:+.2f}%\n"
        message += f"- RSI: {ind['RSI']:.1f}\n"
        message += f"- KDJ: K={ind['K']:.1f}, D={ind['D']:.1f}\n\n"

        if sig['buy_signals']:
            message += "**买入信号:**\n"
            for s in sig['buy_signals'][:2]:  # 只显示前2个
                message += f"• {s}\n"
            message += "\n"

        if sig['sell_signals']:
            message += "**卖出信号:**\n"
            for s in sig['sell_signals'][:2]:  # 只显示前2个
                message += f"• {s}\n"
            message += "\n"

        message += f"**操作建议:**\n"
        message += f"• 继续持有观望\n"
        message += f"• 止损位: ¥{pos['current_price'] * 0.95:.3f}\n"
        message += f"• 止盈位: ¥{pos['current_price'] * 1.15:.3f}\n"
        message += "\n---\n\n"

# 买入建议
if buy_list:
    message += "## ✅ 建议买入/加仓\n\n"
    for r in buy_list:
        pos = r['position']
        sig = r['signals']
        ind = sig['indicators']

        message += f"### {r['name']} ({r['code']})\n"
        message += f"**综合评分: {sig['score']}分**\n\n"
        message += f"- 现价: ¥{pos['current_price']:.3f}\n"
        message += f"- 盈亏: {pos['profit_loss_pct']:+.2f}%\n"
        message += f"- RSI: {ind['RSI']:.1f}\n\n"

        message += "**买入信号:**\n"
        for s in sig['buy_signals']:
            message += f"• {s}\n"

        message += f"\n**操作建议:**\n"
        message += f"• 可考虑加仓\n"
        message += f"• 建议分批买入\n"
        message += f"• 止损位: ¥{pos['current_price'] * 0.95:.3f}\n"
        message += f"• 目标位: ¥{pos['current_price'] * 1.10:.3f}\n"
        message += "\n---\n\n"

# 总体建议
message += """
## 💡 总体操作建议

### 🔴 优先级操作
1. **光弘科技**: 强烈建议减仓
   - 技术面转弱，空头排列
   - 持仓占比过高(60%)
   - 建议减至30%以下

2. **ST东时**: 谨慎持有
   - RSI超卖，可能反弹
   - 但ST股票风险高
   - 设置止损¥3.515

3. **锡华科技**: 继续观察
   - KDJ超卖，可能反弹
   - 但整体趋势偏弱
   - 设置止损¥21.441

### 📋 风险提示
- 当前整体亏损6.27%
- 持仓集中度过高
- 建议保留现金应对波动
- 严格执行止损纪律

---
*量化交易系统 - 技术分析报告*
"""

result = notifier.send(title, message, 'INFO')

if result:
    print("✓ 技术分析报告已推送到微信")
else:
    print("✗ 推送失败")
