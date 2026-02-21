"""
筛选最近5日主力资金大量流入的科技股
"""
import tushare as ts
import config
import pandas as pd
from datetime import datetime

ts.set_token(config.TUSHARE_TOKEN)
pro = ts.pro_api()

print('=' * 80)
print('最近5日主力资金大量流入的科技股 - 2026-02-11')
print('=' * 80)

# 定义科技股候选池
tech_stocks = [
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

    # 光伏
    ('601012.SH', '隆基绿能', '光伏组件'),
    ('300274.SZ', '阳光电源', '逆变器'),

    # 先进制造
    ('300024.SZ', '机器人', '工业机器人'),
    ('688169.SH', '石头科技', '服务机器人'),
    ('300450.SZ', '先导智能', '锂电设备'),
    ('300124.SZ', '汇川技术', '工业自动化'),
    ('603185.SH', '上机数控', '智能装备'),

    # 金融科技
    ('300033.SZ', '同花顺', '金融软件'),
    ('002410.SZ', '广联达', '建筑信息化'),
]

results = []

print('\n开始查询主力资金流向...')
print('-' * 80)

end_date = '20260211'
start_date = '20260101'

for ts_code, name, concept in tech_stocks:
    try:
        # 获取资金流向数据
        money_flow = pro.moneyflow(ts_code=ts_code, start_date=start_date, end_date=end_date)

        if not money_flow.empty and len(money_flow) >= 5:
            # 计算最近5日主力资金净流入
            money_flow = money_flow.sort_values('trade_date', ascending=False)
            recent_5d = money_flow.head(5)

            net_mf_amount = recent_5d['net_mf_amount'].sum() if 'net_mf_amount' in recent_5d.columns else 0

            # 获取最新价格
            df = pro.daily(ts_code=ts_code, start_date=start_date, end_date=end_date)
            if not df.empty:
                latest = df.iloc[0]
                current_price = latest['close']
                pct_chg = latest['pct_chg']
            else:
                current_price = 0
                pct_chg = 0

            # 获取每日明细
            daily_flow = []
            for idx, row in recent_5d.iterrows():
                daily_flow.append({
                    'date': row['trade_date'],
                    'amount': row['net_mf_amount']
                })

            results.append({
                'code': ts_code,
                'name': name,
                'concept': concept,
                'price': current_price,
                'change': pct_chg,
                'net_mf_amount': net_mf_amount,
                'net_mf_billion': net_mf_amount / 10000,
                'daily_flow': daily_flow
            })

            print(f'[OK] {name} ({ts_code}): {net_mf_amount/10000:.2f}亿')
        else:
            print(f'[SKIP] {name} ({ts_code}): 数据不足')

    except Exception as e:
        print(f'[FAIL] {name} ({ts_code}): {e}')
        continue

# 按资金流入排序
results.sort(key=lambda x: x['net_mf_amount'], reverse=True)

print('\n' + '=' * 80)
print(f'查询完成，共 {len(results)} 只股票')
print('=' * 80)

# 输出TOP 5
if len(results) >= 5:
    print('\nTOP 5 主力资金流入科技股:')
    print('-' * 80)

    for i, stock in enumerate(results[:5], 1):
        print(f'\n{i}. {stock["name"]} ({stock["code"]})')
        print(f'   概念: {stock["concept"]}')
        print(f'   价格: {stock["price"]:.2f} 元')
        print(f'   涨跌: {stock["change"]:+.2f}%')
        print(f'   5日主力净流入: {stock["net_mf_billion"]:.2f}亿')
        print(f'   每日明细:')
        for day in stock['daily_flow']:
            date_str = day['date']
            amount = day['amount'] / 10000
            print(f'     {date_str}: {amount:+.2f}亿')

    # 保存结果
    import json
    output = {
        'date': datetime.now().strftime('%Y-%m-%d'),
        'time': datetime.now().strftime('%H:%M:%S'),
        'type': 'money_flow_top5',
        'count': len(results[:5]),
        'stocks': results[:5]
    }

    with open('data/money_flow_top5.json', 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print('\n' + '=' * 80)
    print('结果已保存至: data/money_flow_top5.json')
    print('=' * 80)
else:
    print('\n数据不足')

print('\n查询完成！')
