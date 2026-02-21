"""
微信推送持仓股票信息
"""
import requests
import config
import tushare as ts
import pandas as pd
from datetime import datetime

# 设置Tushare
ts.set_token(config.TUSHARE_TOKEN)
pro = ts.pro_api()

# 当前持仓
holdings = [
    {'code': '002647.SZ', 'name': 'ST东时', 'shares': 27200, 'cost': 3.959},
    {'code': '300130.SZ', 'name': '锡华科技', 'shares': 12900, 'cost': 23.618},
    {'code': '300735.SZ', 'name': '光弘科技', 'shares': 30800, 'cost': 26.726},
]

# 账户信息
total_asset = 1278346.45
available_cash = 99129.12

def get_current_price(ts_code):
    """获取当前价格"""
    try:
        today = datetime.now().strftime('%Y%m%d')
        df = pro.daily(ts_code=ts_code, start_date=today, end_date=today)
        if not df.empty:
            return df.iloc[0]['close']
    except:
        pass
    
    # 如果今天没有数据，获取最近一天
    try:
        df = pro.daily(ts_code=ts_code, start_date='20260201', end_date='20260211')
        if not df.empty:
            return df.iloc[0]['close']
    except:
        pass
    
    return None

def send_wechat_notification(title, content):
    """发送微信通知"""
    url = f"https://sctapi.ftqq.com/{config.WECHAT_SENDKEY}.send"
    data = {
        "title": title,
        "desp": content
    }
    
    try:
        response = requests.post(url, data=data, timeout=10)
        if response.status_code == 200:
            print("微信推送成功!")
            return True
        else:
            print(f"微信推送失败: {response.status_code}")
            return False
    except Exception as e:
        print(f"微信推送异常: {e}")
        return False

# 构建推送内容
print("正在获取持仓信息...")

content = f"## 📊 持仓报告\n\n"
content += f"**更新时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
content += f"---\n\n"

# 账户概况
content += f"### 💰 账户概况\n\n"
content += f"- 总资产: **{total_asset:,.2f}** 元\n"
content += f"- 可用资金: **{available_cash:,.2f}** 元\n\n"

# 持仓明细
content += f"### 📈 持仓明细\n\n"

total_market_value = 0
total_pnl = 0

for stock in holdings:
    print(f"获取 {stock['name']} 价格...")
    current_price = get_current_price(stock['code'])
    
    if current_price:
        market_value = stock['shares'] * current_price
        cost_value = stock['shares'] * stock['cost']
        pnl = market_value - cost_value
        pnl_pct = (pnl / cost_value) * 100
        
        total_market_value += market_value
        total_pnl += pnl
        
        # 盈亏状态
        if pnl >= 0:
            status = "🟢"
            pnl_str = f"+{pnl:,.2f}"
            pnl_pct_str = f"+{pnl_pct:.2f}%"
        else:
            status = "🔴"
            pnl_str = f"{pnl:,.2f}"
            pnl_pct_str = f"{pnl_pct:.2f}%"
        
        content += f"#### {status} {stock['name']} ({stock['code']})\n\n"
        content += f"- 持仓: {stock['shares']} 股\n"
        content += f"- 成本价: {stock['cost']:.3f} 元\n"
        content += f"- 现价: {current_price:.3f} 元\n"
        content += f"- 市值: {market_value:,.2f} 元\n"
        content += f"- 盈亏: **{pnl_str}** 元 ({pnl_pct_str})\n\n"
    else:
        content += f"#### ⚠️ {stock['name']} ({stock['code']})\n\n"
        content += f"- 持仓: {stock['shares']} 股\n"
        content += f"- 成本价: {stock['cost']:.3f} 元\n"
        content += f"- 现价: 获取失败\n\n"

# 总计
content += f"---\n\n"
content += f"### 📊 汇总\n\n"
content += f"- 持仓市值: **{total_market_value:,.2f}** 元\n"
content += f"- 总盈亏: **{total_pnl:,.2f}** 元 ({(total_pnl/total_asset)*100:.2f}%)\n"
content += f"- 仓位占比: {(total_market_value/total_asset)*100:.1f}%\n\n"

# 发送推送
print("\n" + "=" * 60)
print("发送微信推送...")
print("=" * 60)

success = send_wechat_notification("持仓报告", content)

if success:
    print("\n✓ 持仓信息已推送到微信")
else:
    print("\n✗ 推送失败，请检查网络和SendKey配置")
    print("\n推送内容预览:")
    print(content)
