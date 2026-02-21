"""
综合对比TOP5主力资金流入科技股
"""
import tushare as ts
import config
import pandas as pd
import numpy as np

ts.set_token(config.TUSHARE_TOKEN)
pro = ts.pro_api()

print('=' * 80)
print('TOP5科技股综合对比分析')
print('=' * 80)

# TOP5股票
stocks = [
    ('300274.SZ', '阳光电源', '光伏逆变器'),
    ('300750.SZ', '宁德时代', '动力电池'),
    ('688256.SH', '寒武纪', 'AI芯片'),
    ('601012.SH', '隆基绿能', '光伏组件'),
    ('300124.SZ', '汇川技术', '工业自动化'),
]

results = []

end_date = '20260211'
start_date = '20260101'

print('\n正在分析...')
print('-' * 80)

for ts_code, name, concept in stocks:
    try:
        # 获取行情数据
        df = pro.daily(ts_code=ts_code, start_date=start_date, end_date=end_date)
        if df.empty or len(df) < 10:
            continue

        latest = df.iloc[0]
        current_price = latest['close']
        pct_chg = latest['pct_chg']

        closes = df['close'].values
        volumes = df['vol'].values

        # 计算RSI
        def calc_rsi(prices, period=14):
            if len(prices) < period + 1:
                return 50
            deltas = np.diff(prices)
            seed = deltas[:period+1]
            up = seed[seed >= 0].sum()/period
            down = -seed[seed < 0].sum()/period
            rs = up/down if down != 0 else 0
            return 100. - 100./(1. + rs)

        rsi = calc_rsi(closes[::-1])

        # 均线
        ma5 = np.mean(closes[:5]) if len(closes) >= 5 else current_price
        ma10 = np.mean(closes[:10]) if len(closes) >= 10 else current_price
        ma20 = np.mean(closes[:20]) if len(closes) >= 20 else current_price

        # 价格位置
        high_20 = max(df['high'].values[:20]) if len(df) >= 20 else current_price
        low_20 = min(df['low'].values[:20]) if len(df) >= 20 else current_price
        price_position = (current_price - low_20) / (high_20 - low_20) * 100 if high_20 != low_20 else 50

        # 成交量比
        vol_ma5 = np.mean(volumes[:5]) if len(volumes) >= 5 else volumes[0]
        vol_ratio = volumes[0] / vol_ma5 if vol_ma5 > 0 else 1

        # 资金流向
        money_flow = pro.moneyflow(ts_code=ts_code, start_date=start_date, end_date=end_date)
        if not money_flow.empty and len(money_flow) >= 5:
            money_flow = money_flow.sort_values('trade_date', ascending=False)
            recent_5d = money_flow.head(5)
            net_mf_amount = recent_5d['net_mf_amount'].sum()

            # 计算资金流入稳定性（正流入天数）
            positive_days = len(recent_5d[recent_5d['net_mf_amount'] > 0])

            # 最近一日资金流向
            latest_mf = recent_5d.iloc[0]['net_mf_amount']
        else:
            net_mf_amount = 0
            positive_days = 0
            latest_mf = 0

        # 基本面
        try:
            basic_info = pro.daily_basic(ts_code=ts_code, trade_date=end_date)
            if not basic_info.empty:
                pe = basic_info.iloc[0]['pe'] if 'pe' in basic_info.columns else None
                pb = basic_info.iloc[0]['pb'] if 'pb' in basic_info.columns else None
                turnover_rate = basic_info.iloc[0]['turnover_rate'] if 'turnover_rate' in basic_info.columns else 0
            else:
                pe, pb, turnover_rate = None, None, 0
        except:
            pe, pb, turnover_rate = None, None, 0

        # 综合评分
        score = 0
        reasons = []

        # 1. RSI评分（20分）
        if rsi < 30:
            score += 20
            reasons.append(f'RSI超卖({rsi:.1f})')
        elif rsi < 40:
            score += 15
            reasons.append(f'RSI偏低({rsi:.1f})')
        elif 40 <= rsi < 60:
            score += 10
            reasons.append(f'RSI中性({rsi:.1f})')
        else:
            reasons.append(f'RSI偏高({rsi:.1f})')

        # 2. 价格位置（20分）
        if price_position < 30:
            score += 20
            reasons.append(f'低位({price_position:.0f}%)')
        elif price_position < 50:
            score += 15
            reasons.append(f'中低位({price_position:.0f}%)')
        elif price_position < 70:
            score += 8
            reasons.append(f'中高位({price_position:.0f}%)')
        else:
            reasons.append(f'高位({price_position:.0f}%)')

        # 3. 资金流向（30分）
        if net_mf_amount > 15000:
            score += 30
            reasons.append(f'资金大幅流入({net_mf_amount/10000:.1f}亿)')
        elif net_mf_amount > 10000:
            score += 25
            reasons.append(f'资金流入({net_mf_amount/10000:.1f}亿)')
        elif net_mf_amount > 5000:
            score += 20
            reasons.append(f'资金流入({net_mf_amount/10000:.1f}亿)')

        # 4. 资金稳定性（15分）
        if positive_days >= 4:
            score += 15
            reasons.append(f'资金持续流入({positive_days}/5日)')
        elif positive_days >= 3:
            score += 10
            reasons.append(f'资金较稳定({positive_days}/5日)')

        # 5. 均线趋势（15分）
        if current_price > ma5 > ma10 > ma20:
            score += 15
            reasons.append('多头排列')
        elif current_price > ma5 > ma10:
            score += 12
            reasons.append('短期多头')
        elif current_price > ma5:
            score += 8
            reasons.append('站上5日线')

        results.append({
            'code': ts_code,
            'name': name,
            'concept': concept,
            'price': current_price,
            'change': pct_chg,
            'rsi': rsi,
            'price_position': price_position,
            'vol_ratio': vol_ratio,
            'net_mf_amount': net_mf_amount,
            'positive_days': positive_days,
            'latest_mf': latest_mf,
            'ma5': ma5,
            'ma10': ma10,
            'ma20': ma20,
            'score': score,
            'reasons': reasons
        })

        print(f'[OK] {name}: {score}分')

    except Exception as e:
        print(f'[FAIL] {name}: {e}')

# 按综合评分排序
results.sort(key=lambda x: x['score'], reverse=True)

print('\n' + '=' * 80)
print('综合评分排名')
print('=' * 80)

for i, stock in enumerate(results, 1):
    print(f'\n【第{i}名】{stock["name"]} ({stock["code"]}) - {stock["score"]}分')
    print(f'  概念: {stock["concept"]}')
    print(f'  价格: {stock["price"]:.2f}元  涨跌: {stock["change"]:+.2f}%')
    print(f'  RSI: {stock["rsi"]:.1f}  价格位置: {stock["price_position"]:.0f}%')
    print(f'  5日资金: {stock["net_mf_amount"]/10000:.2f}亿  正流入天数: {stock["positive_days"]}/5')
    print(f'  最新资金: {stock["latest_mf"]/10000:+.2f}亿')
    print(f'  均线: MA5={stock["ma5"]:.2f} MA10={stock["ma10"]:.2f} MA20={stock["ma20"]:.2f}')
    print(f'  优势: {" | ".join(stock["reasons"])}')

# 投资建议
print('\n' + '=' * 80)
print('投资建议')
print('=' * 80)

if results:
    top1 = results[0]
    print(f'\n【推荐】{top1["name"]} ({top1["code"]})')
    print(f'  综合评分: {top1["score"]}分（最高）')
    print(f'  当前价格: {top1["price"]:.2f}元')
    print(f'\n  推荐理由:')
    for idx, reason in enumerate(top1["reasons"], 1):
        print(f'    {idx}. {reason}')

    print(f'\n  风险提示:')
    if top1["rsi"] > 60:
        print(f'    - RSI偏高({top1["rsi"]:.1f})，短期可能回调')
    if top1["price_position"] > 70:
        print(f'    - 价格位置较高({top1["price_position"]:.0f}%)，追高风险')
    if top1["latest_mf"] < 0:
        print(f'    - 最新一日资金流出({top1["latest_mf"]/10000:.2f}亿)，需观察')
    if top1["positive_days"] < 3:
        print(f'    - 资金流入不稳定，仅{top1["positive_days"]}天正流入')

    if top1["rsi"] < 40 and top1["price_position"] < 50 and top1["positive_days"] >= 3:
        print(f'    - 风险较低，技术面和资金面均较好')

    # 备选
    if len(results) > 1:
        print(f'\n【备选】{results[1]["name"]} ({results[1]["code"]})')
        print(f'  综合评分: {results[1]["score"]}分')
        print(f'  当前价格: {results[1]["price"]:.2f}元')
        print(f'  特点: {" | ".join(results[1]["reasons"][:3])}')

print('\n' + '=' * 80)
print('分析完成！')
print('=' * 80)
