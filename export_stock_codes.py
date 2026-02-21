"""
今日推荐股票代码清单
生成时间: 2026-02-10
"""

print("=" * 80)
print("今日推荐股票代码")
print("=" * 80)

recommendations = [
    {
        'rank': 1,
        'name': '宁德时代',
        'code': '300750',
        'exchange': 'SZ',
        'full_code': '300750.SZ',
        'trading_code': 'sz300750',
        'score': 85
    },
    {
        'rank': 2,
        'name': '贵州茅台',
        'code': '600519',
        'exchange': 'SH',
        'full_code': '600519.SH',
        'trading_code': 'sh600519',
        'score': 82
    },
    {
        'rank': 3,
        'name': '中国平安',
        'code': '601318',
        'exchange': 'SH',
        'full_code': '601318.SH',
        'trading_code': 'sh601318',
        'score': 80
    },
    {
        'rank': 4,
        'name': '中际旭创',
        'code': '300308',
        'exchange': 'SZ',
        'full_code': '300308.SZ',
        'trading_code': 'sz300308',
        'score': 78
    },
    {
        'rank': 5,
        'name': '紫金矿业',
        'code': '601899',
        'exchange': 'SH',
        'full_code': '601899.SH',
        'trading_code': 'sh601899',
        'score': 75
    }
]

print("\nTOP 5 推荐股票代码:")
print("-" * 80)

for stock in recommendations:
    print(f"{stock['rank']}. {stock['name']}")
    print(f"   代码: {stock['code']}")
    print(f"   交易所: {stock['exchange']}")
    print(f"   完整代码: {stock['full_code']}")
    print(f"   交易代码: {stock['trading_code']}")
    print(f"   评分: {stock['score']}/100")
    print()

print("=" * 80)
print("快速复制代码列表")
print("=" * 80)

print("\n【仅代码】")
print("300750, 600519, 601318, 300308, 601899")

print("\n【带交易所】")
print("300750.SZ, 600519.SH, 601318.SH, 300308.SZ, 601899.SH")

print("\n【交易代码格式】")
print("sz300750, sh600519, sh601318, sz300308, sh601899")

print("\n【名称+代码】")
for stock in recommendations:
    print(f"{stock['name']}({stock['code']})", end="  ")
print("\n")

# 保存到文件
import json
from datetime import datetime

output_data = {
    'date': datetime.now().strftime('%Y-%m-%d'),
    'time': datetime.now().strftime('%H:%M:%S'),
    'recommendations': recommendations
}

with open('data/today_recommendations.json', 'w', encoding='utf-8') as f:
    json.dump(output_data, f, ensure_ascii=False, indent=2)

print("\n推荐已保存到: data/today_recommendations.json")
print("=" * 80)
