"""
测试微信通知功能
"""
import requests
import json
from datetime import datetime

# 从.env读取SendKey
try:
    with open('.env', 'r', encoding='utf-8') as f:
        for line in f:
            if line.startswith('WECHAT_SENDKEY='):
                sendkey = line.strip().split('=')[1]
                break
except:
    sendkey = 'SCT313639TAqCViEgiZgkhJxDPhzuHsSZm'

print("=" * 60)
print("微信通知测试")
print("=" * 60)
print(f"SendKey: {sendkey[:10]}...")
print(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print()

# 测试1: 简单消息
print("测试1: 发送简单消息...")
api_url = f'https://sctapi.ftqq.com/{sendkey}.send'

data = {
    'title': '测试通知',
    'desp': '这是一条测试消息'
}

try:
    response = requests.post(api_url, data=data, timeout=10)
    print(f"状态码: {response.status_code}")
    print(f"响应: {response.text}")

    if response.status_code == 200:
        result = response.json()
        if result.get('code') == 0:
            print("✓ 测试1成功")
        else:
            print(f"✗ 测试1失败: {result.get('message')}")
    else:
        print(f"✗ 测试1失败: HTTP {response.status_code}")
        print(f"错误详情: {response.text}")

except Exception as e:
    print(f"✗ 测试1异常: {e}")

print()
print("=" * 60)
print("测试完成")
print("=" * 60)
print()
print("如果测试失败，可能的原因：")
print("1. SendKey已过期 - 请访问 https://sct.ftqq.com/ 重新获取")
print("2. Server酱服务限流 - 请稍后再试")
print("3. 网络连接问题 - 检查网络设置")
