# -*- coding: utf-8 -*-
"""长线价值股推荐"""
import pandas as pd
from pathlib import Path

# 股票名称映射
stock_names = {
    'sz000001': '平安银行', 'sz000002': '万科A', 'sz000063': '中兴通讯',
    'sz000333': '美的集团', 'sz000651': '格力电器', 'sz000858': '五粮液',
    'sh600000': '浦发银行', 'sh600036': '招商银行', 'sh600519': '贵州茅台',
    'sh600887': '伊利股份', 'sh601318': '中国平安', 'sh601398': '工商银行',
    'sz002415': '海康威视', 'sz300750': '宁德时代', 'sh688981': '中芯国际',
}

data_dir = Path('data/historical_data')
files = list(data_dir.glob('sz0*.csv')) + list(data_dir.glob('sh6*.csv'))

results = []
for f in files[:200]:
    try:
        df = pd.read_csv(f)
        col_map = {'开盘': 'open', '最高': 'high', '最低': 'low', '收盘': 'close',
                   '成交量': 'volume', '成交额': 'amount', '换手率': 'turnover'}
        df = df.rename(columns=col_map)

        if 'close' not in df.columns or len(df) < 60:
            continue

        close = df['close'].values
        ma20 = pd.Series(close).rolling(20).mean().values[-1]
        ma60 = pd.Series(close).rolling(60).mean().values[-1]

        score = 0
        # 多头排列
        if close[-1] > ma20 > ma60:
            score += 40
        elif close[-1] > ma60:
            score += 20

        # 距离高点有上涨空间
        if close[-1] < close.max() * 0.85:
            score += 30
        elif close[-1] < close.max() * 0.95:
            score += 15

        # 近期涨幅温和
        if len(df) > 60:
            ret_60 = (close[-1] - close[-60]) / close[-60]
            if 0 < ret_60 < 0.2:
                score += 30
            elif -0.1 < ret_60 <= 0:
                score += 20

        if score >= 50:
            results.append({
                'code': f.stem,
                'price': close[-1],
                'score': score
            })
    except:
        continue

results.sort(key=lambda x: x['score'], reverse=True)

print('=' * 60)
print('LONG-TERM VALUE STOCKS (Hold 1 year)')
print('=' * 60)

for i, r in enumerate(results[:5], 1):
    code = r['code']
    name = stock_names.get(code, code)
    print(f"\n{i}. {name} ({code})")
    print(f"   Current Price: {r['price']:.2f} CNY")
    print(f"   Score: {r['score']}/100")
    print(f"   Strategy: Buy on dips, hold long-term")
    print(f"   Stop Loss: -15% | Target: +50%")

print('\n' + '=' * 60)
print('DISCLAIMER: For reference only. Invest at your own risk.')
print('=' * 60)
