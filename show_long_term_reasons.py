# -*- coding: utf-8 -*-
"""显示长线推荐详细理由"""
import pandas as pd
import numpy as np
from pathlib import Path
import json

DATA_DIR = Path(r'D:\BaiduNetdiskDownload\金融数据\A股全股票交易数据（已解压）')

def load_data():
    all_dfs = []
    for year in [2024, 2025]:
        for market in ['上证', '深圳']:
            file_path = DATA_DIR / f'A股交易数据{market}-{year}.csv'
            if file_path.exists():
                df = pd.read_csv(file_path, encoding='utf-8-sig')
                all_dfs.append(df)
    combined = pd.concat(all_dfs, ignore_index=True)
    col_map = {'日期': 'date', '股票代码': 'code', '股票名称': 'name',
               '开盘价': 'open', '最高价': 'high', '最低价': 'low', '收盘价': 'close'}
    return combined.rename(columns=col_map)

def analyze_stock(group):
    """分析单只股票的长线推荐理由"""
    if len(group) < 60:
        return None

    close = group['close'].values
    name = group['name'].values[-1]
    code = group['code'].values[-1]
    current_price = close[-1]

    reasons = []
    score = 0

    # 1. 多头排列分析
    ma20 = np.mean(close[-20:])
    ma60 = np.mean(close[-60:])
    if current_price > ma20 > ma60:
        score += 40
        reasons.append(f"多头排列: 价格{current_price:.2f} > MA20({ma20:.2f}) > MA60({ma60:.2f}) [+40分]")
    elif current_price > ma60:
        score += 20
        reasons.append(f"价格站上MA60: {current_price:.2f} > {ma60:.2f} [+20分]")

    # 2. 上涨空间分析
    max_price = np.max(close)
    distance_pct = (max_price - current_price) / max_price * 100
    if current_price < max_price * 0.85:
        score += 30
        reasons.append(f"上涨空间大: 距历史高点{max_price:.2f}还有{distance_pct:.1f}%空间 [+30分]")
    elif current_price < max_price * 0.95:
        score += 15
        reasons.append(f"有一定空间: 距历史高点{max_price:.2f}有{distance_pct:.1f}%空间 [+15分]")

    # 3. 涨幅温和分析
    ret_60 = (close[-1] - close[-60]) / close[-60] * 100
    if 0 < ret_60 < 20:
        score += 30
        reasons.append(f"涨幅温和: 60日涨幅{ret_60:.1f}%，未过热 [+30分]")
    elif -10 < ret_60 <= 0:
        score += 20
        reasons.append(f"小幅回调: 60日涨幅{ret_60:.1f}%，有买入机会 [+20分]")

    return {
        'code': code,
        'name': name,
        'price': current_price,
        'score': score,
        'ma20': ma20,
        'ma60': ma60,
        'max_price': max_price,
        'ret_60': ret_60,
        'reasons': reasons
    }

# 加载推荐结果
rec_file = sorted(Path('data/recommendations').glob('ml_recommendations_*.json'), reverse=True)[0]
with open(rec_file, 'r', encoding='utf-8') as f:
    rec_data = json.load(f)

# 加载数据
print("Loading data...")
df = load_data()

print("\n" + "=" * 70)
print("  LONG-TERM RECOMMENDATIONS - DETAILED ANALYSIS")
print("=" * 70)

for i, stock in enumerate(rec_data['long_term'], 1):
    code = stock['code']
    group = df[df['code'] == code].sort_values('date').reset_index(drop=True)

    if len(group) < 60:
        continue

    analysis = analyze_stock(group)
    if analysis:
        print(f"\n{i}. {analysis['name']} ({analysis['code']})")
        print(f"   Current Price: {analysis['price']:.2f} CNY")
        print(f"   Total Score: {analysis['score']}/100")
        print(f"   ")
        print(f"   Recommendation Reasons:")
        for reason in analysis['reasons']:
            print(f"   - {reason}")
        print(f"   ")
        print(f"   Key Metrics:")
        print(f"   - MA20: {analysis['ma20']:.2f} | MA60: {analysis['ma60']:.2f}")
        print(f"   - Historical High: {analysis['max_price']:.2f}")
        print(f"   - 60-day Return: {analysis['ret_60']:.1f}%")
        print(f"   ")
        print(f"   Strategy: Buy on dips, hold for 1 year")
        print(f"   Stop Loss: -15% | Target: +50%")

print("\n" + "=" * 70)
print("  DISCLAIMER: For reference only. Invest at your own risk.")
print("=" * 70)
