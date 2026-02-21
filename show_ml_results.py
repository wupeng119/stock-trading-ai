# -*- coding: utf-8 -*-
"""显示ML推荐结果"""
import json
from pathlib import Path

rec_dir = Path('data/recommendations')
files = sorted(rec_dir.glob('ml_recommendations_*.json'), reverse=True)

if files:
    with open(files[0], 'r', encoding='utf-8') as f:
        data = json.load(f)

    print('=' * 65)
    print('  ML-BASED STOCK RECOMMENDATIONS')
    print('  Model: RandomForest (82.44% accuracy)')
    print('  Training Data: 3.4M records, 2473 stocks (2022-2024)')
    print('=' * 65)

    print('\n  SHORT-TERM (Hold 1-3 days)')
    print('-' * 65)
    for i, s in enumerate(data.get('short_term', []), 1):
        print(f"  {i}. {s['name']:10} ({s['code']:10}) | {s['price']:>8.2f} CNY | Prob: {s['ml_prob']*100:>5.1f}%")

    print('\n  LONG-TERM (Hold 1 year)')
    print('-' * 65)
    for i, s in enumerate(data.get('long_term', []), 1):
        print(f"  {i}. {s['name']:10} ({s['code']:10}) | {s['price']:>8.2f} CNY | Score: {s['score']:>3}/100")

    print('\n' + '=' * 65)
    print('  DISCLAIMER: For reference only. Invest at your own risk.')
    print('=' * 65)
else:
    print("No recommendation files found")
