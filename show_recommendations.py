# -*- coding: utf-8 -*-
"""显示推荐结果"""
import json
from pathlib import Path

# 股票代码到名称映射（常见股票）
stock_names = {
    '600460.SH': '士兰微', '688041.SH': '海光信息', '688981.SH': '中芯国际',
    '600150.SH': '中国船舶', '603019.SH': '中科曙光', '601077.SH': '渝农商行',
    '002304.SZ': '洋河股份', '688036.SH': '传音控股', '600196.SH': '复星医药',
    '300750.SZ': '宁德时代', '600519.SH': '贵州茅台', '601318.SH': '中国平安',
    '000001.SZ': '平安银行', '600036.SH': '招商银行', '000333.SZ': '美的集团',
}

rec_dir = Path('data/recommendations')
files = sorted(rec_dir.glob('recommendations_*.json'), reverse=True)

if files:
    with open(files[0], 'r', encoding='utf-8') as f:
        data = json.load(f)

    print('=' * 60)
    print('SHORT-TERM RECOMMENDATIONS (Hold 1-3 days)')
    print('=' * 60)

    for i, s in enumerate(data.get('short_term', []), 1):
        code = s['code']
        name = stock_names.get(code, code)
        print(f"\n{i}. {name} ({code})")
        print(f"   Current Price: {s['price']:.2f} CNY")
        print(f"   Total Score: {s['total_score']:.0f}/100")
        print(f"   Momentum: {s['momentum_score']:.0f} | Volume: {s['volume_score']:.0f}")
        print(f"   Technical: {s['technical_score']:.0f} | Position: {s['position_score']:.0f}")
        print(f"   Stop Loss: {s['stop_loss']*100:.0f}% | Take Profit: {s['take_profit']*100:.0f}%")

    print('\n')
    print('=' * 60)
    print('LONG-TERM RECOMMENDATIONS (Hold 1 year)')
    print('=' * 60)

    long_term = data.get('long_term', [])
    if long_term:
        for i, s in enumerate(long_term, 1):
            code = s['code']
            name = stock_names.get(code, code)
            print(f"\n{i}. {name} ({code})")
            print(f"   Current Price: {s['price']:.2f} CNY")
            print(f"   Total Score: {s['total_score']:.0f}/100")
            print(f"   Value: {s['value_score']:.0f} | Growth: {s['growth_score']:.0f}")
            print(f"   Quality: {s['quality_score']:.0f} | Trend: {s['trend_score']:.0f}")
            print(f"   Stop Loss: {s['stop_loss']*100:.0f}% | Target: +{s['take_profit']*100:.0f}%")
    else:
        print("\nNo long-term recommendations (data insufficient)")

    print('\n' + '=' * 60)
    print('DISCLAIMER: For reference only. Invest at your own risk.')
    print('=' * 60)
else:
    print("No recommendation files found")
