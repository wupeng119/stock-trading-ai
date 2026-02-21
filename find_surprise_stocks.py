"""
筛选短期超预期股票
标准：
1. 技术面：RSI超卖或即将突破
2. 基本面：PE/PB估值合理，行业景气度高
3. 资金面：主力资金净流入
4. 市场情绪：换手率活跃
5. 成交量：放量或即将放量
6. 短期涨幅潜力：15%+
"""
import tushare as ts
import config
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

ts.set_token(config.TUSHARE_TOKEN)
pro = ts.pro_api()

print('=' * 80)
print('短期超预期股票筛选 - 2026-02-11')
print('=' * 80)

# 定义候选股票池（基于行业热点和市场关注度）
candidates = [
    # AI/算力相关
    ('300496.SZ', '中科创达', 'AI操作系统'),
    ('002230.SZ', '科大讯飞', 'AI语音龙头'),
    ('688256.SH', '寒武纪', 'AI芯片'),

    # 半导体设备
    ('688012.SH', '中微公司', '半导体设备'),
    ('688981.SH', '中芯国际', '晶圆代工'),
    ('688008.SH', '澜起科技', '芯片设计'),

    # 新能源车产业链
    ('300750.SZ', '宁德时代', '动力电池'),
    ('002594.SZ', '比亚迪', '新能源车'),
    ('300014.SZ', '亿纬锂能', '锂电池'),

    # 消费电子
    ('002475.SZ', '立讯精密', 'Apple供应链'),
    ('002241.SZ', '歌尔股份', 'VR/AR'),
    ('300433.SZ', '蓝思科技', '玻璃面板'),

    # 医药创新
    ('300760.SZ', '迈瑞医疗', '医疗器械'),
    ('688185.SH', '康希诺', '疫苗'),
    ('300122.SZ', '智飞生物', '疫苗'),

    # 军工
    ('002179.SZ', '中航光电', '军工连接器'),
    ('600893.SH', '航发动力', '航空发动机'),

    # 光伏
    ('601012.SH', '隆基绿能', '光伏组件'),
    ('300274.SZ', '阳光电源', '逆变器'),

    # 先进制造（机器人、工业自动化）
    ('300024.SZ', '机器人', '工业机器人'),
    ('688169.SH', '石头科技', '服务机器人'),
    ('300450.SZ', '先导智能', '锂电设备'),
    ('300124.SZ', '汇川技术', '工业自动化'),
    ('603185.SH', '上机数控', '智能装备'),

    # 消费升级（白酒、食品饮料、美妆）
    ('600519.SH', '贵州茅台', '白酒龙头'),
    ('000858.SZ', '五粮液', '白酒'),
    ('000568.SZ', '泸州老窖', '白酒'),
    ('600887.SH', '伊利股份', '乳制品'),
    ('000333.SZ', '美的集团', '家电'),
    ('603288.SH', '海天味业', '调味品'),
    ('603605.SH', '珀莱雅', '化妆品'),

    # 金融科技（券商、保险、金融IT）
    ('600030.SH', '中信证券', '券商龙头'),
    ('601688.SH', '华泰证券', '券商'),
    ('601318.SH', '中国平安', '保险'),
    ('002230.SZ', '科大讯飞', 'AI+金融'),
    ('300033.SZ', '同花顺', '金融软件'),
    ('002410.SZ', '广联达', '建筑信息化'),
]

results = []

print('\n开始分析候选股票...')
print('-' * 80)

for ts_code, name, concept in candidates:
    try:
        # 获取最近20个交易日数据
        end_date = '20260211'
        start_date = '20260101'

        df = pro.daily(ts_code=ts_code, start_date=start_date, end_date=end_date)

        if df.empty or len(df) < 10:
            continue

        # 最新数据
        latest = df.iloc[0]
        current_price = latest['close']

        # 获取基本面数据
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

        # 获取资金流向数据（最近5日）
        try:
            money_flow = pro.moneyflow(ts_code=ts_code, start_date=start_date, end_date=end_date)
            if not money_flow.empty and len(money_flow) >= 5:
                # 计算最近5日主力资金净流入（单位：万元）
                net_mf_amount = money_flow.head(5)['net_mf_amount'].sum() if 'net_mf_amount' in money_flow.columns else 0
            else:
                net_mf_amount = 0
        except:
            net_mf_amount = 0

        # 计算技术指标
        closes = df['close'].values
        volumes = df['vol'].values

        # 5日、10日、20日均线
        ma5 = np.mean(closes[:5]) if len(closes) >= 5 else current_price
        ma10 = np.mean(closes[:10]) if len(closes) >= 10 else current_price
        ma20 = np.mean(closes[:20]) if len(closes) >= 20 else current_price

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

        # 成交量比较
        vol_ma5 = np.mean(volumes[:5]) if len(volumes) >= 5 else volumes[0]
        vol_ratio = volumes[0] / vol_ma5 if vol_ma5 > 0 else 1

        # 价格位置（相对20日高低点）
        high_20 = max(df['high'].values[:20]) if len(df) >= 20 else current_price
        low_20 = min(df['low'].values[:20]) if len(df) >= 20 else current_price
        price_position = (current_price - low_20) / (high_20 - low_20) * 100 if high_20 != low_20 else 50

        # 评分系统
        score = 0
        signals = []

        # 1. RSI评分（25分）
        if rsi < 30:
            score += 25
            signals.append(f'RSI超卖({rsi:.1f})')
        elif rsi < 40:
            score += 18
            signals.append(f'RSI偏低({rsi:.1f})')
        elif 40 <= rsi < 60:
            score += 12
            signals.append(f'RSI中性({rsi:.1f})')

        # 2. 均线评分（20分）
        if current_price > ma5 > ma10 > ma20:
            score += 20
            signals.append('多头排列')
        elif current_price > ma5 > ma10:
            score += 16
            signals.append('短期多头')
        elif current_price > ma5:
            score += 12
            signals.append('站上5日线')
        elif current_price > ma20:
            score += 8
            signals.append('站上20日线')

        # 3. 价格位置评分（15分）
        if price_position < 30:
            score += 15
            signals.append(f'低位({price_position:.0f}%)')
        elif price_position < 50:
            score += 10
            signals.append(f'中低位({price_position:.0f}%)')

        # 4. 成交量评分（10分）
        if vol_ratio > 1.5:
            score += 10
            signals.append(f'放量({vol_ratio:.1f}倍)')
        elif vol_ratio > 1.2:
            score += 7
            signals.append(f'温和放量({vol_ratio:.1f}倍)')

        # 5. 换手率评分（10分）- 市场情绪指标
        if turnover_rate > 5:
            score += 10
            signals.append(f'高换手({turnover_rate:.1f}%)')
        elif turnover_rate > 3:
            score += 7
            signals.append(f'活跃({turnover_rate:.1f}%)')
        elif turnover_rate > 1:
            score += 4
            signals.append(f'正常换手({turnover_rate:.1f}%)')

        # 6. 主力资金评分（15分）- 资金流向指标
        if net_mf_amount > 10000:  # 大于1亿
            score += 15
            signals.append(f'主力大幅流入({net_mf_amount/10000:.1f}亿)')
        elif net_mf_amount > 5000:  # 大于5000万
            score += 12
            signals.append(f'主力流入({net_mf_amount/10000:.2f}亿)')
        elif net_mf_amount > 0:
            score += 8
            signals.append(f'资金净流入({net_mf_amount:.0f}万)')
        elif net_mf_amount < -5000:
            score -= 5
            signals.append(f'主力流出({net_mf_amount/10000:.2f}亿)')

        # 7. 估值评分（5分）- 基本面指标
        if pe is not None and pb is not None:
            if 0 < pe < 20 and 0 < pb < 2:
                score += 5
                signals.append(f'低估值(PE:{pe:.1f},PB:{pb:.1f})')
            elif 0 < pe < 30 and 0 < pb < 3:
                score += 3
                signals.append(f'合理估值(PE:{pe:.1f},PB:{pb:.1f})')
            elif pe > 50 or pb > 5:
                score -= 3
                signals.append(f'高估值(PE:{pe:.1f},PB:{pb:.1f})')

        # 8. 涨跌幅评分（不计入总分，仅作参考）
        pct_chg = latest['pct_chg']
        if 0 < pct_chg < 3:
            score += 10
            signals.append(f'温和上涨({pct_chg:.2f}%)')
        elif pct_chg > 3:
            score += 5
            signals.append(f'强势({pct_chg:.2f}%)')

        # 只保留高分股票
        if score >= 50:
            results.append({
                'code': ts_code,
                'name': name,
                'concept': concept,
                'price': current_price,
                'change': pct_chg,
                'rsi': rsi,
                'price_position': price_position,
                'vol_ratio': vol_ratio,
                'turnover_rate': turnover_rate,
                'net_mf_amount': net_mf_amount,
                'pe': pe,
                'pb': pb,
                'ma5': ma5,
                'ma10': ma10,
                'ma20': ma20,
                'score': score,
                'signals': signals
            })

            print(f'[OK] {name} ({ts_code}): {score}分')

    except Exception as e:
        print(f'[FAIL] {name} ({ts_code}): {e}')
        continue

# 排序
results.sort(key=lambda x: x['score'], reverse=True)

print('\n' + '=' * 80)
print(f'筛选完成，找到 {len(results)} 只高分股票')
print('=' * 80)

# 输出TOP 5
if len(results) >= 5:
    print('\nTOP 5 短期超预期股票:')
    print('-' * 80)

    for i, stock in enumerate(results[:5], 1):
        print(f'\n{i}. {stock["name"]} ({stock["code"]})')
        print(f'   概念: {stock["concept"]}')
        print(f'   价格: {stock["price"]:.2f} 元')
        print(f'   涨跌: {stock["change"]:+.2f}%')
        print(f'   评分: {stock["score"]}分')
        print(f'   RSI: {stock["rsi"]:.1f}')
        print(f'   价格位置: {stock["price_position"]:.0f}%')
        print(f'   成交量比: {stock["vol_ratio"]:.2f}倍')
        print(f'   换手率: {stock["turnover_rate"]:.2f}%')
        if stock["pe"] is not None and stock["pb"] is not None:
            print(f'   估值: PE={stock["pe"]:.1f}, PB={stock["pb"]:.2f}')
        if stock["net_mf_amount"] != 0:
            print(f'   主力资金: {stock["net_mf_amount"]/10000:.2f}亿')
        print(f'   信号: {" | ".join(stock["signals"])}')

    # 保存结果
    import json
    output = {
        'date': datetime.now().strftime('%Y-%m-%d'),
        'time': datetime.now().strftime('%H:%M:%S'),
        'type': 'short_term_surprise',
        'count': len(results[:5]),
        'stocks': results[:5]
    }

    with open('data/short_term_surprise_stocks.json', 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print('\n' + '=' * 80)
    print('结果已保存至: data/short_term_surprise_stocks.json')
    print('=' * 80)
else:
    print('\n未找到足够的高分股票')

print('\n筛选完成！')