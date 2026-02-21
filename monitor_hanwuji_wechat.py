"""
寒武纪价格监控脚本 - 支持微信推送
使用Server酱推送到微信
"""
import tushare as ts
import config
import pandas as pd
import numpy as np
from datetime import datetime
import json
import os
import requests

ts.set_token(config.TUSHARE_TOKEN)
pro = ts.pro_api()

# ========== 配置区 ==========
# Server酱配置（从.env文件读取）
import os

def load_env_config():
    """从.env文件加载配置"""
    env_file = os.path.join(os.path.dirname(__file__), '.env')
    if os.path.exists(env_file):
        with open(env_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ[key.strip()] = value.strip()

load_env_config()
SERVERCHAN_KEY = os.getenv('WECHAT_SENDKEY', '')  # 从环境变量读取

# 监控配置
TARGET_PRICE = 1040  # 目标买入价
ALERT_PRICE_1 = 1050  # 第一提醒价位
ALERT_PRICE_2 = 1030  # 第二提醒价位（强烈买入）
CURRENT_HOLD = 360  # 当前持仓
PLAN_BUY = 100  # 计划买入数量
AVAILABLE_CASH = 104347.72  # 可用资金

# 推送配置
ENABLE_PUSH = True  # 是否启用推送
PUSH_ON_ALERT_ONLY = True  # 仅在达到提醒条件时推送（True），或每次都推送（False）
# ============================

def send_wechat_message(title, content):
    """
    通过Server酱发送微信消息
    """
    if not SERVERCHAN_KEY:
        print('[提示] 未配置Server酱KEY，跳过微信推送')
        print('[配置方法] 请访问 https://sct.ftqq.com/ 获取KEY')
        print('[配置方法] 在 config.py 中添加: SERVERCHAN_KEY = "你的KEY"')
        return False

    try:
        url = f'https://sctapi.ftqq.com/{SERVERCHAN_KEY}.send'
        data = {
            'title': title,
            'desp': content
        }
        response = requests.post(url, data=data, timeout=10)
        result = response.json()

        if result.get('code') == 0:
            print('[成功] 微信消息已推送')
            return True
        else:
            print(f'[失败] 推送失败: {result.get("message")}')
            return False
    except Exception as e:
        print(f'[错误] 推送异常: {e}')
        return False

print('=' * 80)
print('寒武纪(688256.SH)价格监控 - ' + datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
print('=' * 80)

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
    rsi = 50
    ma5 = current_price
    ma10 = current_price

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
        ma5 = np.mean(closes[:5]) if len(closes) >= 5 else current_price
        ma10 = np.mean(closes[:10]) if len(closes) >= 10 else current_price

        print(f'\n技术指标:')
        print(f'  RSI(14): {rsi:.1f}')
        print(f'  MA5: {ma5:.2f}元')
        print(f'  MA10: {ma10:.2f}元')

    # 资金流向
    net_mf_3d = 0
    latest_mf = 0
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

    # 价格判断和提醒
    print(f'\n' + '=' * 80)
    print('买入建议:')
    print('=' * 80)

    alert_level = 0
    alert_msg = ''
    should_push = False

    if current_price <= ALERT_PRICE_2:
        alert_level = 3
        alert_msg = f'!!! 强烈建议买入 !!!'
        should_push = True
        print(f'\n  {alert_msg}')
        print(f'  当前价格 {current_price:.2f}元 <= {ALERT_PRICE_2}元')
        print(f'  这是非常好的买入机会！')
    elif current_price <= TARGET_PRICE:
        alert_level = 2
        alert_msg = f'>> 建议买入 <<'
        should_push = True
        print(f'\n  {alert_msg}')
        print(f'  当前价格 {current_price:.2f}元 <= 目标价 {TARGET_PRICE}元')
        print(f'  已达到买入条件')
    elif current_price <= ALERT_PRICE_1:
        alert_level = 1
        alert_msg = f'> 接近目标价 <'
        should_push = True
        print(f'\n  {alert_msg}')
        print(f'  当前价格 {current_price:.2f}元，接近目标价 {TARGET_PRICE}元')
        print(f'  可以考虑买入')
    else:
        alert_level = 0
        alert_msg = '继续等待'
        should_push = False
        print(f'\n  {alert_msg}')
        print(f'  当前价格 {current_price:.2f}元 > {ALERT_PRICE_1}元')
        print(f'  建议继续等待回调')

    # 微信推送
    if ENABLE_PUSH and (should_push or not PUSH_ON_ALERT_ONLY):
        # 构建推送内容
        if alert_level >= 2:
            title = f'【买入提醒】寒武纪 {current_price:.2f}元'
        elif alert_level == 1:
            title = f'【关注】寒武纪 {current_price:.2f}元'
        else:
            title = f'【监控】寒武纪 {current_price:.2f}元'

        content = f'''
## 寒武纪(688256.SH) 价格监控

**日期**: {trade_date}
**当前价格**: {current_price:.2f}元
**涨跌幅**: {pct_chg:+.2f}%

---

### 买入建议
**{alert_msg}**

- 目标价位: {TARGET_PRICE}元
- 距离目标: {((current_price - TARGET_PRICE) / TARGET_PRICE * 100):+.2f}%

---

### 技术指标
- RSI(14): {rsi:.1f}
- MA5: {ma5:.2f}元
- MA10: {ma10:.2f}元

### 资金流向
- 最近3日: {net_mf_3d/10000:.2f}亿
- 最新一日: {latest_mf/10000:.2f}亿

---

### 买入计划
- 计划买入: {PLAN_BUY}股
- 需要资金: {buy_amount:,.2f}元
- 可用资金: {AVAILABLE_CASH:,.2f}元
'''

        if alert_level >= 2:
            total_shares = CURRENT_HOLD + PLAN_BUY
            avg_cost = (CURRENT_HOLD * 1079.088 + PLAN_BUY * current_price) / total_shares
            content += f'''
---

### 买入后预期
- 总持仓: {total_shares}股
- 平均成本: {avg_cost:.2f}元
- 剩余资金: {AVAILABLE_CASH - buy_amount:,.2f}元
'''

        print(f'\n正在推送微信消息...')
        send_wechat_message(title, content)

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
        'can_buy': can_buy,
        'pushed': should_push and ENABLE_PUSH
    }

    # 追加到历史记录
    history_file = 'data/hanwuji_monitor_history.json'
    os.makedirs('data', exist_ok=True)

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

    # 发送错误通知
    if ENABLE_PUSH and SERVERCHAN_KEY:
        send_wechat_message(
            '【错误】寒武纪监控失败',
            f'监控脚本运行失败\n\n错误信息: {str(e)}'
        )

print(f'\n监控完成！')
