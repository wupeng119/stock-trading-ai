"""
获取今日股票推荐 - 包含完整股票名称
"""
import akshare as ak
import pandas as pd
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

print("=" * 80)
print(f"今日股票推荐分析 ({datetime.now().strftime('%Y-%m-%d %H:%M:%S')})")
print("=" * 80)

# 推荐的股票代码（来自系统分析）
recommended_codes = [
    ('300750', 'SZ'),
    ('600519', 'SH'),
    ('601318', 'SH'),
    ('300308', 'SZ'),
    ('601899', 'SH')
]

print("\n正在获取股票实时数据...")

try:
    # 获取A股实时行情
    df_spot = ak.stock_zh_a_spot_em()

    print("\n" + "=" * 80)
    print("TOP 5 推荐股票详情")
    print("=" * 80)

    for i, (code, exchange) in enumerate(recommended_codes, 1):
        stock_info = df_spot[df_spot['代码'] == code]

        if not stock_info.empty:
            name = stock_info['名称'].values[0]
            price = stock_info['最新价'].values[0]
            change_pct = stock_info['涨跌幅'].values[0]
            change_amount = stock_info['涨跌额'].values[0]
            volume = stock_info['成交量'].values[0]
            amount = stock_info['成交额'].values[0]
            high = stock_info['最高'].values[0]
            low = stock_info['最低'].values[0]
            open_price = stock_info['今开'].values[0]

            print(f"\n【推荐 {i}】{name} ({code}.{exchange})")
            print("-" * 80)
            print(f"  最新价格: ¥{price:.2f}")
            print(f"  涨跌幅: {change_pct:+.2f}% ({change_amount:+.2f}元)")
            print(f"  今日开盘: ¥{open_price:.2f}")
            print(f"  今日最高: ¥{high:.2f}")
            print(f"  今日最低: ¥{low:.2f}")
            print(f"  成交量: {volume:,.0f}手")
            print(f"  成交额: ¥{amount:,.0f}")

            # 简单的买入建议
            if change_pct > 2:
                suggestion = "⚠️ 涨幅较大，建议观望或等回调"
            elif change_pct < -2:
                suggestion = "✅ 回调中，可考虑分批建仓"
            else:
                suggestion = "✅ 走势平稳，可适量建仓"

            print(f"  操作建议: {suggestion}")
        else:
            print(f"\n【推荐 {i}】{code}.{exchange} - 未找到数据")

    # 获取昨日数据进行对比
    print("\n" + "=" * 80)
    print("昨日市场回顾")
    print("=" * 80)

    yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')

    for code, exchange in recommended_codes[:3]:
        try:
            # 获取历史数据
            df_hist = ak.stock_zh_a_hist(symbol=code, period="daily", start_date=yesterday, adjust="qfq")

            if not df_hist.empty and len(df_hist) >= 1:
                last_row = df_hist.iloc[-1]
                stock_name = df_spot[df_spot['代码'] == code]['名称'].values[0] if not df_spot[df_spot['代码'] == code].empty else code

                print(f"\n{stock_name} ({code}.{exchange})")
                print(f"  昨日收盘: ¥{last_row['收盘']:.2f}")
                print(f"  昨日涨跌: {last_row['涨跌幅']:.2f}%")
                print(f"  昨日成交量: {last_row['成交量']:,.0f}手")
        except Exception as e:
            print(f"\n{code}.{exchange} - 昨日数据获取失败")

except Exception as e:
    print(f"\n❌ 数据获取失败: {e}")
    print("\n使用备用方案...")

    # 备用：显示股票代码和常见名称映射
    stock_names = {
        '300750': '宁德时代',
        '600519': '贵州茅台',
        '601318': '中国平安',
        '300308': '中际旭创',
        '601899': '紫金矿业'
    }

    print("\n" + "=" * 80)
    print("推荐股票列表（备用数据）")
    print("=" * 80)

    for i, (code, exchange) in enumerate(recommended_codes, 1):
        name = stock_names.get(code, '未知')
        print(f"{i}. {name} ({code}.{exchange})")

print("\n" + "=" * 80)
print("分析完成")
print("=" * 80)
