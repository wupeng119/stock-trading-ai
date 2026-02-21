"""
实时行情查看器
"""
import akshare as ak
import pandas as pd
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

print("=" * 80)
print(f"实时行情 ({datetime.now().strftime('%Y-%m-%d %H:%M:%S')})")
print("=" * 80)

try:
    # 获取A股实时行情
    print("\n正在获取实时行情数据...")
    df = ak.stock_zh_a_spot_em()

    # 显示市场概况
    print("\n" + "=" * 80)
    print("市场概况")
    print("=" * 80)

    total_stocks = len(df)
    rising = len(df[df['涨跌幅'] > 0])
    falling = len(df[df['涨跌幅'] < 0])
    flat = len(df[df['涨跌幅'] == 0])

    print(f"\n总股票数: {total_stocks}")
    print(f"上涨: {rising} ({rising/total_stocks*100:.1f}%)")
    print(f"下跌: {falling} ({falling/total_stocks*100:.1f}%)")
    print(f"平盘: {flat} ({flat/total_stocks*100:.1f}%)")

    # 涨幅榜
    print("\n" + "=" * 80)
    print("涨幅榜 TOP 10")
    print("=" * 80)

    top_gainers = df.nlargest(10, '涨跌幅')
    print(f"\n{'排名':<4} {'代码':<10} {'名称':<12} {'最新价':<10} {'涨跌幅':<10} {'成交额(亿)':<12}")
    print("-" * 80)

    for idx, row in enumerate(top_gainers.itertuples(), 1):
        amount_yi = row.成交额 / 100000000
        print(f"{idx:<4} {row.代码:<10} {row.名称:<12} {row.最新价:<10.2f} {row.涨跌幅:>+7.2f}% {amount_yi:>10.2f}")

    # 跌幅榜
    print("\n" + "=" * 80)
    print("跌幅榜 TOP 10")
    print("=" * 80)

    top_losers = df.nsmallest(10, '涨跌幅')
    print(f"\n{'排名':<4} {'代码':<10} {'名称':<12} {'最新价':<10} {'涨跌幅':<10} {'成交额(亿)':<12}")
    print("-" * 80)

    for idx, row in enumerate(top_losers.itertuples(), 1):
        amount_yi = row.成交额 / 100000000
        print(f"{idx:<4} {row.代码:<10} {row.名称:<12} {row.最新价:<10.2f} {row.涨跌幅:>+7.2f}% {amount_yi:>10.2f}")

    # 成交额榜
    print("\n" + "=" * 80)
    print("成交额榜 TOP 10")
    print("=" * 80)

    top_volume = df.nlargest(10, '成交额')
    print(f"\n{'排名':<4} {'代码':<10} {'名称':<12} {'最新价':<10} {'涨跌幅':<10} {'成交额(亿)':<12}")
    print("-" * 80)

    for idx, row in enumerate(top_volume.itertuples(), 1):
        amount_yi = row.成交额 / 100000000
        print(f"{idx:<4} {row.代码:<10} {row.名称:<12} {row.最新价:<10.2f} {row.涨跌幅:>+7.2f}% {amount_yi:>10.2f}")

    # 查看持仓股票实时行情
    print("\n" + "=" * 80)
    print("持仓股票实时行情")
    print("=" * 80)

    import json
    from pathlib import Path

    positions_file = Path('data/positions.json')
    if positions_file.exists():
        with open(positions_file, 'r', encoding='utf-8') as f:
            positions_data = json.load(f)
            positions = positions_data.get('positions', {})

        if positions:
            print(f"\n{'代码':<10} {'名称':<12} {'持仓':<10} {'成本价':<10} {'现价':<10} {'涨跌幅':<10} {'盈亏':<12}")
            print("-" * 80)

            for code, pos in positions.items():
                # 提取纯数字代码
                stock_code = code.replace('sh', '').replace('sz', '')

                # 查找股票行情
                stock_data = df[df['代码'] == stock_code]

                if not stock_data.empty:
                    row = stock_data.iloc[0]
                    current_price = row['最新价']
                    change_pct = row['涨跌幅']

                    # 计算盈亏
                    cost = pos['成本']
                    quantity = pos['数量']
                    profit = (current_price - cost) * quantity
                    profit_pct = (current_price - cost) / cost * 100

                    print(f"{stock_code:<10} {pos['名称']:<12} {quantity:<10} {cost:<10.2f} {current_price:<10.2f} {change_pct:>+7.2f}% {profit:>+10.2f}")
                else:
                    print(f"{stock_code:<10} {pos['名称']:<12} {pos['数量']:<10} {pos['成本']:<10.2f} {'未找到':<10} {'--':<10} {'--':<12}")
        else:
            print("\n暂无持仓")
    else:
        print("\n持仓文件不存在")

    # 推荐股票实时行情
    print("\n" + "=" * 80)
    print("推荐股票实时行情")
    print("=" * 80)

    recommended_codes = ['300750', '600519', '601318', '300308', '601899']
    recommended_names = {
        '300750': '宁德时代',
        '600519': '贵州茅台',
        '601318': '中国平安',
        '300308': '中际旭创',
        '601899': '紫金矿业'
    }

    print(f"\n{'代码':<10} {'名称':<12} {'最新价':<10} {'涨跌幅':<10} {'涨跌额':<10} {'成交额(亿)':<12}")
    print("-" * 80)

    for code in recommended_codes:
        stock_data = df[df['代码'] == code]

        if not stock_data.empty:
            row = stock_data.iloc[0]
            amount_yi = row['成交额'] / 100000000
            print(f"{code:<10} {recommended_names[code]:<12} {row['最新价']:<10.2f} {row['涨跌幅']:>+7.2f}% {row['涨跌额']:>+8.2f} {amount_yi:>10.2f}")
        else:
            print(f"{code:<10} {recommended_names[code]:<12} {'未找到':<10} {'--':<10} {'--':<10} {'--':<12}")

    print("\n" + "=" * 80)
    print("数据更新时间: " + datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    print("=" * 80)

except Exception as e:
    print(f"\n获取行情失败: {e}")
    print("\n可能的原因:")
    print("1. 网络连接问题")
    print("2. 数据源服务异常")
    print("3. 请稍后重试")
