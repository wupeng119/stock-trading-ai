"""
分析用户当前持仓并给出调整建议
"""
import tushare as ts
import config
import pandas as pd
import numpy as np

ts.set_token(config.TUSHARE_TOKEN)
pro = ts.pro_api()

print('=' * 80)
print('持仓分析与调整建议')
print('=' * 80)

# 账户信息
total_asset = 1278346.45
float_pnl = -58838.83
market_value = 1177663.00
available_cash = 99129.12

print(f'\n账户概况:')
print(f'  总资产: {total_asset:,.2f}元')
print(f'  浮动盈亏: {float_pnl:,.2f}元 ({float_pnl/total_asset*100:.2f}%)')
print(f'  持有市值: {market_value:,.2f}元')
print(f'  可用资金: {available_cash:,.2f}元')

# 当前持仓
holdings = [
    {'code': '002647.SZ', 'name': 'ST东时', 'shares': 27200, 'cost': 3.959, 'current': 3.840, 'pnl': -3228.69},
    {'code': '300130.SZ', 'name': '锡华科技', 'shares': 12900, 'cost': 23.618, 'current': 22.950, 'pnl': -8615.39},
    {'code': '300735.SZ', 'name': '光弘科技', 'shares': 30800, 'cost': 26.726, 'current': 25.200, 'pnl': -46994.75},
]

print('\n' + '=' * 80)
print('当前持仓分析')
print('=' * 80)

end_date = '20260211'
start_date = '20260101'

for stock in holdings:
    print(f'\n【{stock["name"]}】({stock["code"]})')
    print(f'  持仓: {stock["shares"]}股')
    print(f'  成本: {stock["cost"]:.3f}元  现价: {stock["current"]:.3f}元')
    print(f'  浮亏: {stock["pnl"]:.2f}元 ({stock["pnl"]/(stock["shares"]*stock["cost"])*100:.2f}%)')

    try:
        # 获取行情数据
        df = pro.daily(ts_code=stock['code'], start_date=start_date, end_date=end_date)

        if not df.empty and len(df) >= 10:
            closes = df['close'].values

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
            ma5 = np.mean(closes[:5]) if len(closes) >= 5 else stock['current']
            ma20 = np.mean(closes[:20]) if len(closes) >= 20 else stock['current']

            # 价格位置
            high_20 = max(df['high'].values[:20]) if len(df) >= 20 else stock['current']
            low_20 = min(df['low'].values[:20]) if len(df) >= 20 else stock['current']
            price_position = (stock['current'] - low_20) / (high_20 - low_20) * 100 if high_20 != low_20 else 50

            # 资金流向
            try:
                money_flow = pro.moneyflow(ts_code=stock['code'], start_date=start_date, end_date=end_date)
                if not money_flow.empty and len(money_flow) >= 5:
                    money_flow = money_flow.sort_values('trade_date', ascending=False)
                    net_mf_5d = money_flow.head(5)['net_mf_amount'].sum()
                    latest_mf = money_flow.iloc[0]['net_mf_amount']
                else:
                    net_mf_5d = 0
                    latest_mf = 0
            except:
                net_mf_5d = 0
                latest_mf = 0

            print(f'  技术面: RSI={rsi:.1f}, 价格位置={price_position:.0f}%, MA5={ma5:.2f}, MA20={ma20:.2f}')
            print(f'  资金面: 5日净流入={net_mf_5d/10000:.2f}亿, 最新={latest_mf/10000:.2f}亿')

            # 判断
            if stock['code'].startswith('ST'):
                print(f'  ⚠️ 风险提示: ST股票，风险极高')
                stock['suggestion'] = '建议止损'
                stock['reason'] = 'ST股票风险极高，建议尽快止损'
            elif rsi < 30 and net_mf_5d > 0:
                print(f'  ✓ 超跌反弹机会，可继续持有')
                stock['suggestion'] = '继续持有'
                stock['reason'] = 'RSI超卖且有资金流入'
            elif rsi > 70 or price_position > 80:
                print(f'  ⚠️ 位置偏高，建议减仓')
                stock['suggestion'] = '建议减仓'
                stock['reason'] = '价格位置偏高'
            elif net_mf_5d < -5000:
                print(f'  ⚠️ 资金持续流出，建议止损')
                stock['suggestion'] = '建议止损'
                stock['reason'] = '主力资金持续流出'
            elif stock['current'] < ma20 and net_mf_5d < 0:
                print(f'  ⚠️ 趋势走弱，建议减仓')
                stock['suggestion'] = '建议减仓'
                stock['reason'] = '跌破均线且资金流出'
            else:
                print(f'  → 可继续观察')
                stock['suggestion'] = '继续观察'
                stock['reason'] = '暂无明显信号'
        else:
            stock['suggestion'] = '数据不足'
            stock['reason'] = '无法分析'

    except Exception as e:
        print(f'  分析失败: {e}')
        stock['suggestion'] = '数据异常'
        stock['reason'] = str(e)

print('\n' + '=' * 80)
print('调整建议')
print('=' * 80)

print('\n【持仓调整】')
for stock in holdings:
    print(f'\n{stock["name"]} ({stock["code"]}):')
    print(f'  建议: {stock["suggestion"]}')
    print(f'  理由: {stock["reason"]}')
    if stock['suggestion'] in ['建议止损', '建议减仓']:
        sell_value = stock['shares'] * stock['current']
        print(f'  卖出可得: {sell_value:,.2f}元')

print('\n【新仓位建议】')
print('\n推荐买入: 寒武纪 (688256.SH)')
print(f'  当前价格: 1100.90元')
print(f'  可用资金: {available_cash:,.2f}元')
print(f'  可买数量: {int(available_cash/1100.90/100)*100}股 (约{int(available_cash/1100.90/100)*100*1100.90:,.2f}元)')
print(f'  建议仓位: 占总资产10-15%，即{total_asset*0.1:,.2f}-{total_asset*0.15:,.2f}元')

# 如果有止损建议，计算调整后资金
stop_loss_stocks = [s for s in holdings if s['suggestion'] in ['建议止损', '建议减仓']]
if stop_loss_stocks:
    total_sell_value = sum(s['shares'] * s['current'] for s in stop_loss_stocks)
    new_available = available_cash + total_sell_value
    print(f'\n如果执行止损/减仓:')
    print(f'  释放资金: {total_sell_value:,.2f}元')
    print(f'  总可用资金: {new_available:,.2f}元')
    print(f'  可买寒武纪: {int(new_available/1100.90/100)*100}股')

print('\n' + '=' * 80)
print('分析完成')
print('=' * 80)
