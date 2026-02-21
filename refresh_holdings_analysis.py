"""
刷新持仓股票最新分析
"""
import tushare as ts
import config
import pandas as pd
import numpy as np

ts.set_token(config.TUSHARE_TOKEN)
pro = ts.pro_api()

print('=' * 80)
print('持仓股票最新分析 - 2026-02-11')
print('=' * 80)

# 当前持仓
holdings = [
    {'code': '002647.SZ', 'name': 'ST东时', 'shares': 27200, 'cost': 3.959, 'market_value': 104448.00},
    {'code': '300130.SZ', 'name': '锡华科技', 'shares': 12900, 'cost': 23.618, 'market_value': 296055.00},
    {'code': '300735.SZ', 'name': '光弘科技', 'shares': 30800, 'cost': 26.726, 'market_value': 776160.00},
]

end_date = '20260211'
start_date = '20260101'

for stock in holdings:
    print(f'\n{"=" * 80}')
    print(f'{stock["name"]} ({stock["code"]})')
    print(f'{"=" * 80}')

    print(f'\n持仓信息:')
    print(f'  持股数量: {stock["shares"]:,}股')
    print(f'  成本价: {stock["cost"]:.3f}元')
    print(f'  市值: {stock["market_value"]:,.2f}元')

    try:
        # 获取最新行情
        df = pro.daily(ts_code=stock['code'], start_date=start_date, end_date=end_date)

        if df.empty or len(df) < 5:
            print('  [数据不足]')
            continue

        latest = df.iloc[0]
        current_price = latest['close']
        pct_chg = latest['pct_chg']

        # 计算盈亏
        profit = (current_price - stock['cost']) * stock['shares']
        profit_pct = (current_price - stock['cost']) / stock['cost'] * 100

        print(f'  当前价: {current_price:.3f}元')
        print(f'  今日涨跌: {pct_chg:+.2f}%')
        print(f'  浮动盈亏: {profit:+,.2f}元 ({profit_pct:+.2f}%)')

        # 技术指标
        closes = df['close'].values
        volumes = df['vol'].values

        # RSI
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

        # 成交量
        vol_ma5 = np.mean(volumes[:5]) if len(volumes) >= 5 else volumes[0]
        vol_ratio = volumes[0] / vol_ma5 if vol_ma5 > 0 else 1

        print(f'\n技术指标:')
        print(f'  RSI(14): {rsi:.1f}')
        print(f'  MA5: {ma5:.2f}  MA10: {ma10:.2f}  MA20: {ma20:.2f}')
        print(f'  价格位置: {price_position:.0f}% (20日内)')
        print(f'  成交量比: {vol_ratio:.2f}倍')

        # 资金流向
        try:
            money_flow = pro.moneyflow(ts_code=stock['code'], start_date=start_date, end_date=end_date)
            if not money_flow.empty and len(money_flow) >= 5:
                money_flow = money_flow.sort_values('trade_date', ascending=False)
                recent_5d = money_flow.head(5)
                net_mf_5d = recent_5d['net_mf_amount'].sum()
                latest_mf = recent_5d.iloc[0]['net_mf_amount']

                positive_days = len(recent_5d[recent_5d['net_mf_amount'] > 0])

                print(f'\n资金流向:')
                print(f'  5日净流入: {net_mf_5d/10000:.2f}亿')
                print(f'  最新一日: {latest_mf/10000:.2f}亿')
                print(f'  流入天数: {positive_days}/5日')

                print(f'\n  每日明细:')
                for idx, row in recent_5d.iterrows():
                    date = row['trade_date']
                    amount = row['net_mf_amount'] / 10000
                    print(f'    {date}: {amount:+.2f}亿')
            else:
                net_mf_5d = 0
                latest_mf = 0
                positive_days = 0
                print(f'\n资金流向: [数据不足]')
        except Exception as e:
            net_mf_5d = 0
            latest_mf = 0
            positive_days = 0
            print(f'\n资金流向: [查询失败: {e}]')

        # 综合判断
        print(f'\n综合判断:')

        signals = []
        risk_level = 0  # 0=低风险 1=中风险 2=高风险

        # ST股票
        if stock['code'].startswith('ST') or 'ST' in stock['name']:
            signals.append('[高风险] ST股票，退市风险')
            risk_level = 2

        # RSI判断
        if rsi < 30:
            signals.append('[机会] RSI超卖')
        elif rsi > 70:
            signals.append('[警告] RSI超买')
            risk_level = max(risk_level, 1)

        # 价格位置
        if price_position < 30:
            signals.append('[机会] 处于低位')
        elif price_position > 70:
            signals.append('[警告] 处于高位')
            risk_level = max(risk_level, 1)

        # 均线趋势
        if current_price > ma5 > ma10 > ma20:
            signals.append('[利好] 多头排列')
        elif current_price < ma5 < ma10 < ma20:
            signals.append('[利空] 空头排列')
            risk_level = max(risk_level, 1)
        elif current_price < ma20:
            signals.append('[警告] 跌破20日均线')

        # 资金流向
        if net_mf_5d > 5000:
            signals.append('[利好] 主力资金流入')
        elif net_mf_5d < -5000:
            signals.append('[利空] 主力资金流出')
            risk_level = max(risk_level, 1)

        if latest_mf > 1000:
            signals.append('[利好] 最新资金流入')
        elif latest_mf < -1000:
            signals.append('[利空] 最新资金流出')

        for signal in signals:
            print(f'  {signal}')

        # 操作建议
        print(f'\n操作建议:')
        if risk_level == 2:
            print(f'  >>> 建议止损 <<<')
            print(f'  理由: 风险极高，建议尽快离场')
        elif risk_level == 1 and profit_pct < -5:
            print(f'  >>> 建议减仓 <<<')
            print(f'  理由: 亏损较大且有风险信号')
        elif profit_pct > 10:
            print(f'  >>> 建议止盈 <<<')
            print(f'  理由: 已有较好收益，可落袋为安')
        elif rsi < 30 and net_mf_5d > 0:
            print(f'  >>> 可继续持有 <<<')
            print(f'  理由: 超跌反弹机会，有资金支持')
        else:
            print(f'  >>> 继续观察 <<<')
            print(f'  理由: 暂无明显信号')

    except Exception as e:
        print(f'  [分析失败: {e}]')

print(f'\n{"=" * 80}')
print('分析完成')
print(f'{"=" * 80}')
