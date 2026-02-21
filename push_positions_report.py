"""
推送持仓行情分析到微信
"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from wechat_notifier import WeChatNotifier
from datetime import datetime
import json

# 读取最新行情数据
with open('data/latest_positions_update.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

notifier = WeChatNotifier()

title = "📊 持仓实时行情报告"

message = f"""
## 更新时间
{data['update_time']}

## 📈 持仓详情

"""

# 添加每只股票的详情
for pos in data['positions']:
    if 'current_price' in pos:
        status_icon = "📈" if pos['profit_loss'] >= 0 else "📉"
        message += f"""
### {status_icon} {pos['name']} ({pos['code']})
- 持仓: {pos['quantity']:,} 股
- 成本: ¥{pos['cost_price']:.3f}
- 现价: ¥{pos['current_price']:.3f}
- 今日: {pos['change_pct']:+.2f}%
- 盈亏: ¥{pos['profit_loss']:+,.2f} ({pos['profit_loss_pct']:+.2f}%)
"""
        # 添加风险提示
        if pos['profit_loss_pct'] < -50:
            message += "- ⚠️ **严重亏损！建议止损**\n"
        elif pos['profit_loss_pct'] < -10:
            message += "- ⚠️ 亏损较大，需关注\n"
        elif pos['profit_loss_pct'] > 20:
            message += "- ✅ 盈利良好，可考虑止盈\n"
    else:
        message += f"""
### ❌ {pos['name']} ({pos['code']})
- 状态: {pos['status']}
"""

# 添加账户总览
summary = data['summary']
status_icon = "📈" if summary['total_profit_loss'] >= 0 else "📉"

message += f"""
---

## 💰 账户总览

- 总成本: ¥{summary['total_cost']:,.2f}
- 总市值: ¥{summary['total_market_value']:,.2f}
- {status_icon} 总盈亏: ¥{summary['total_profit_loss']:+,.2f}
- 盈亏率: {summary['total_profit_loss_pct']:+.2f}%

---

## 💡 操作建议

### 🔴 高风险持仓
1. **光弘科技**: 亏损7.47%，占比过高(60%)
   - 建议: 考虑减仓至30%以下

2. **ST东时**: 亏损6.54%，ST股票风险高
   - 建议: 设置止损线，关注退市风险

3. **锡华科技**: 亏损3.76%
   - 建议: 继续观察，设置止损

4. **消费50**: 数据获取失败，需人工查看
   - 建议: 检查该ETF状态

### 📋 整体建议
- 当前整体亏损6.27%
- 持仓集中度过高，建议分散投资
- 考虑保留10-20%现金应对波动

---
*量化交易系统 - 实时行情监控*
"""

result = notifier.send(title, message, 'INFO')

if result:
    print("✓ 持仓行情报告已推送到微信")
else:
    print("✗ 推送失败")
