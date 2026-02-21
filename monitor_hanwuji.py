"""
寒武纪价格监控脚本
每日自动检查价格，达到目标价位时提醒
"""
import tushare as ts
import config
import pandas as pd
import numpy as np
from datetime import datetime
import json
import os

ts.set_token(config.TUSHARE_TOKEN)
pro = ts.pro_api()

print('=' * 80)
print('寒武纪(688256.SH)价格监控 - ' + datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
print('=' * 80)

# 目标价位设置
TARGET_PRICE = 1040  # 目标买入价
ALERT_PRICE_1 = 1050  # 第一提醒价位
ALERT_PRICE_2 = 1030  # 第二提醒价位（强烈买入）
CURRENT_HOLD = 360  # 当前持仓
PLAN_BUY = 100  # 计划买入数量
AVAILABLE_CASH = 104347.72  # 可用资金

ts_code = '688256.SH'
name = '寒武纪'

try:
    # 获取最新行情
    end_date = datetime.now().strftime('%Y%m%d')
    start_date = (datetime.now().replace(day=1)).strftime('%Y%m%d')

    df = pro.daily(ts_code=ts_code, start_date=start_date, end_date=end_date)

    if df.empty:
        print('[错误] 无法获取行情数据')
        exit(1)

    latest = df.iloc[0]
    current_price = latest['close']
    pct_chg = latest['pct_chg']
    trade_date = latest['trade_date']

    print(f'\n最新行情 ({trade_date}):')
    print(f'  当前价格: {current_price:.2f}元')
    print(f'  涨跌幅: {pct_chg:+.2f}%')
    print(f'  目标价位: {TARGET_PRICE}元')
    print(f'  距离目标: {((current_price - TARGET_PRICE) / TARGET_PRICE * 100):+.2f}%')

    # 计算技术指标
    if len(df) >= 14:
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
        ma5 = np.mean(closes[:5]) if len(closes) >= 5 else current_price
        ma10 = np.mean(closes[:10]) if len(closes) >= 10 else current_price

        print(f'\n技术指标:')
        print(f'  RSI(14): {rsi:.1f}')
        print(f'  MA5: {ma5:.2f}元')
        print(f'  MA10: {ma10:.2f}元')

    # 资金流向
    try:
        money_flow = pro.moneyflow(ts_code=ts_code, start_date=start_date, end_date=end_date)
        if not money_flow.empty and len(money_flow) >= 3:
            money_flow = money_flow.sort_values('trade_date', ascending=False)
            recent_3d = money_flow.head(3)
            net_mf_3d = recent_3d['net_mf_amount'].sum()
            latest_mf = recent_3d.iloc[0]['net_mf_amount']

            print(f'\n资金流向:')
            print(f'  最近3日净流入: {net_mf_3d/10000:.2f}亿')
            print(f'  最新一日: {latest_mf/10000:.2f}亿')
    except:
        pass

    # 买入计算
    buy_amount = PLAN_BUY * current_price
    can_buy = int(AVAILABLE_CASH / current_price / 100) * 100

    print(f'\n买入计划:')
    print(f'  计划买入: {PLAN_BUY}股')
    print(f'  需要资金: {buy_amount:,.2f}元')
    print(f'  可用资金: {AVAILABLE_CASH:,.2f}元')
    print(f'  当前可买: {can_buy}股')

    if buy_amount <= AVAILABLE_CASH:
        print(f'  [OK] 资金充足，可以买入')
    else:
        print(f'  [注意] 资金不足，差{buy_amount - AVAILABLE_CASH:,.2f}元')

    # 价格判断和提醒
    print(f'\n' + '=' * 80)
    print('买入建议:')
    print('=' * 80)

    alert_level = 0
    alert_msg = ''

    if current_price <= ALERT_PRICE_2:
        alert_level = 3
        alert_msg = f'!!! 强烈建议买入 !!!'
        print(f'\n  {alert_msg}')
        print(f'  当前价格 {current_price:.2f}元 <= {ALERT_PRICE_2}元')
        print(f'  这是非常好的买入机会！')
    elif current_price <= TARGET_PRICE:
        alert_level = 2
        alert_msg = f'>> 建议买入 <<'
        print(f'\n  {alert_msg}')
        print(f'  当前价格 {current_price:.2f}元 <= 目标价 {TARGET_PRICE}元')
        print(f'  已达到买入条件')
    elif current_price <= ALERT_PRICE_1:
        alert_level = 1
        alert_msg = f'> 接近目标价 <'
        print(f'\n  {alert_msg}')
        print(f'  当前价格 {current_price:.2f}元，接近目标价 {TARGET_PRICE}元')
        print(f'  可以考虑买入')
    else:
        alert_level = 0
        alert_msg = '继续等待'
        print(f'\n  {alert_msg}')
        print(f'  当前价格 {current_price:.2f}元 > {ALERT_PRICE_1}元')
        print(f'  建议继续等待回调')

    # 买入后预期
    if alert_level >= 2:
        print(f'\n如果现在买入 {PLAN_BUY}股:')
        total_shares = CURRENT_HOLD + PLAN_BUY
        avg_cost = (CURRENT_HOLD * 1079.088 + PLAN_BUY * current_price) / total_shares
        total_value = total_shares * current_price
        print(f'  总持仓: {total_shares}股')
        print(f'  平均成本: {avg_cost:.2f}元')
        print(f'  持仓市值: {total_value:,.2f}元')
        print(f'  剩余资金: {AVAILABLE_CASH - buy_amount:,.2f}元')

    # 保存监控记录
    record = {
        'date': datetime.now().strftime('%Y-%m-%d'),
        'time': datetime.now().strftime('%H:%M:%S'),
        'trade_date': trade_date,
        'price': float(current_price),
        'change': float(pct_chg),
        'target_price': TARGET_PRICE,
        'alert_level': alert_level,
        'alert_msg': alert_msg,
        'can_buy': can_buy
    }

    # 追加到历史记录
    history_file = 'data/hanwuji_monitor_history.json'
    if os.path.exists(history_file):
        with open(history_file, 'r', encoding='utf-8') as f:
            history = json.load(f)
    else:
        history = []

    history.append(record)

    # 只保留最近30天记录
    if len(history) > 30:
        history = history[-30:]

    with open(history_file, 'w', encoding='utf-8') as f:
        json.dump(history, f, ensure_ascii=False, indent=2)

    print(f'\n' + '=' * 80)
    print(f'监控记录已保存至: {history_file}')
    print('=' * 80)

except Exception as e:
    print(f'\n[错误] 监控失败: {e}')
    import traceback
    traceback.print_exc()

print(f'\n监控完成！')
