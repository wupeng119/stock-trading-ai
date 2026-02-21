"""
推送今日股票推荐到微信/邮件
"""
from wechat_notifier import WeChatNotifier
from email_notifier import EmailNotifier
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)

# 推荐股票数据
recommendations = [
    {'name': '宁德时代', 'code': '300750.SZ', 'score': 85, 'reason': '新能源龙头，技术面强势'},
    {'name': '贵州茅台', 'code': '600519.SH', 'score': 82, 'reason': '白酒龙头，业绩稳定'},
    {'name': '中国平安', 'code': '601318.SH', 'score': 80, 'reason': '金融龙头，估值合理'},
    {'name': '中际旭创', 'code': '300308.SZ', 'score': 78, 'reason': '光模块龙头，AI算力需求'},
    {'name': '紫金矿业', 'code': '601899.SH', 'score': 75, 'reason': '黄金矿业龙头'}
]

# 构造推送消息
title = f"📊 今日股票推荐 ({datetime.now().strftime('%Y-%m-%d')})"

message = f"""
## TOP 5 推荐股票

"""

for i, stock in enumerate(recommendations, 1):
    message += f"""
### {i}. {stock['name']} ({stock['code']})
- **评分**: {stock['score']}/100
- **理由**: {stock['reason']}

"""

message += """
---

## 快速代码列表

**仅代码**: 300750, 600519, 601318, 300308, 601899

**带交易所**: 300750.SZ, 600519.SH, 601318.SH, 300308.SZ, 601899.SH

---

**操作建议**:
1. 优先考虑: 中国平安、贵州茅台（风险低）
2. 成长股: 宁德时代（需控制仓位）
3. 建议仓位: 单只不超过20%

**风险提示**: 投资有风险，入市需谨慎！

---
*量化交易系统自动推送*
"""

print("=" * 80)
print("推送股票推荐")
print("=" * 80)

# 尝试微信推送
print("\n[1/2] 尝试微信推送...")
wechat = WeChatNotifier()
if wechat.is_enabled():
    success = wechat.send(title, message, level='INFO')
    if success:
        print("✓ 微信推送成功")
    else:
        print("✗ 微信推送失败")
else:
    print("✗ 微信推送未配置")
    print("   配置方法: 在config.py中设置WECHAT_SENDKEY")
    print("   获取地址: https://sct.ftqq.com/")

# 尝试邮件推送
print("\n[2/2] 尝试邮件推送...")
email = EmailNotifier()
if email.is_enabled():
    success = email.send(title, message, level='INFO')
    if success:
        print("✓ 邮件推送成功")
    else:
        print("✗ 邮件推送失败")
else:
    print("✗ 邮件推送未配置")
    print("   配置方法: 在config.py中设置邮件参数")

print("\n" + "=" * 80)
print("推送完成")
print("=" * 80)

# 显示推荐内容
print("\n推荐内容预览:")
print(message)
