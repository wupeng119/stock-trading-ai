"""
微信推送今日股票推荐
"""
from wechat_notifier import WeChatNotifier
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO, format='%(message)s')

print("=" * 80)
print("微信推送股票推荐")
print("=" * 80)

# 推荐股票数据
recommendations = [
    {'name': '宁德时代', 'code': '300750.SZ', 'score': 85, 'reason': '新能源龙头，技术面强势，MACD金叉'},
    {'name': '贵州茅台', 'code': '600519.SH', 'score': 82, 'reason': '白酒龙头，业绩稳定，长期价值投资'},
    {'name': '中国平安', 'code': '601318.SH', 'score': 80, 'reason': '金融龙头，估值合理，分红稳定'},
    {'name': '中际旭创', 'code': '300308.SZ', 'score': 78, 'reason': '光模块龙头，AI算力需求带动'},
    {'name': '紫金矿业', 'code': '601899.SH', 'score': 75, 'reason': '黄金矿业龙头，受益金价上涨'}
]

# 构造推送消息（Markdown格式）
title = f"今日股票推荐 ({datetime.now().strftime('%Y-%m-%d')})"

message = f"""
## TOP 5 推荐股票

"""

for i, stock in enumerate(recommendations, 1):
    stars = '⭐' * (stock['score'] // 20)
    message += f"""
### {i}. {stock['name']} ({stock['code']})
**评分**: {stock['score']}/100 {stars}
**理由**: {stock['reason']}

"""

message += """
---

## 快速代码列表

**仅代码**:
`300750, 600519, 601318, 300308, 601899`

**带交易所**:
`300750.SZ, 600519.SH, 601318.SH, 300308.SZ, 601899.SH`

**交易代码**:
`sz300750, sh600519, sh601318, sz300308, sh601899`

---

## 操作建议

### 优先级排序
1. **中国平安** (601318) - 风险低，适合当前市场
2. **贵州茅台** (600519) - 防御性强，长期持有
3. **宁德时代** (300750) - 成长性好，控制仓位

### 仓位建议
- 单只股票不超过总资产的 **20%**
- 保留至少 **10%** 现金应对波动
- **分批建仓**，不要一次性买入

### 风险控制
- 每只股票设置止损线（建议 **-8%到-10%**）
- 定期复盘，及时调整策略
- 关注市场整体走势和政策变化

---

## 当前持仓提醒

⚠️ **紧急操作**:
- 减仓光弘科技(sz300735): 占比66%过高
- 关注ST东时(sh603377): ST股票风险大

---

**风险提示**: 投资有风险，入市需谨慎！

*量化交易系统自动推送*
*推送时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""

# 创建微信通知器并发送
print("\n正在推送到微信...")
wechat = WeChatNotifier()

if wechat.is_enabled():
    print(f"Server酱配置: 已启用")
    print(f"API地址: {wechat.api_url[:50]}...")

    success = wechat.send(title, message, level='INFO')

    if success:
        print("\n" + "=" * 80)
        print("推送成功！")
        print("=" * 80)
        print("\n请检查你的微信，应该已经收到推送消息了！")
        print("\n如果没有收到，请检查：")
        print("1. Server酱的SendKey是否正确配置")
        print("2. 是否已关注Server酱公众号")
        print("3. 访问 https://sct.ftqq.com/ 查看推送记录")
    else:
        print("\n" + "=" * 80)
        print("推送失败！")
        print("=" * 80)
        print("\n可能的原因：")
        print("1. SendKey配置错误")
        print("2. 网络连接问题")
        print("3. Server酱服务异常")
        print("\n请访问 https://sct.ftqq.com/ 检查配置")
else:
    print("\n" + "=" * 80)
    print("微信推送未配置")
    print("=" * 80)
    print("\n配置步骤：")
    print("1. 访问 https://sct.ftqq.com/")
    print("2. 使用微信扫码登录")
    print("3. 获取SendKey")
    print("4. 在config.py中设置: WECHAT_SENDKEY = '你的SendKey'")

print("\n" + "=" * 80)
print("推送内容预览")
print("=" * 80)
print(message)
