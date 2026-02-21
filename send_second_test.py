"""
发送第二条测试消息
"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from wechat_notifier import WeChatNotifier
from datetime import datetime

notifier = WeChatNotifier()

title = "📊 第二次测试推送"
message = f"""
## 推送时间
{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## 测试内容
这是第二条测试消息！

✅ 如果您收到这条消息，说明：
- 消息推送功能正常
- 可以随时发送通知
- 系统运行稳定

## 之前的测试结果总结

### 1. 数据获取测试 ✅
- 成功获取3只股票的真实数据
- 平安银行: 11.05元 (-0.36%)
- 贵州茅台: 1515.01元 (-2.57%)
- 招商银行: 39.60元 (-0.28%)

### 2. 第一次消息推送 ✅
- 推送成功
- 包含真实股票数据

### 3. 定时推送测试 ✅
- 21:31:45 第1次推送 ✓
- 21:32:46 第2次推送 ✓
- 21:33:47 第3次推送 ✓
- 准时率: 100%

### 4. 第二次消息推送 ✅
- 正在进行中...

## 结论
✅ 系统可以正常获取线上真实数据
✅ 消息推送功能完全正常
✅ 定时推送准确无误

---
*量化交易系统 - 功能测试完成*
"""

result = notifier.send(title, message, 'INFO')

if result:
    print("✓ 第二次推送成功！")
    print("\n请检查您的微信，应该收到了这条详细的测试报告")
else:
    print("✗ 第二次推送失败")
