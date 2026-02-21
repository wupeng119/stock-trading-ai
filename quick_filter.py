"""
快速选股模式 - 减少网络请求
策略：先用简单规则筛选，再详细分析
"""

import akshare as ak
import pandas as pd
import time
import random

def quick_filter_stocks(stock_pool='hs300', target_count=20):
    """
    快速筛选股票（减少网络请求）

    参数:
        stock_pool: 股票池
        target_count: 目标数量

    返回:
        list: 筛选后的股票代码列表
    """
    print(f"正在获取{stock_pool}股票池...")

    # 获取股票池
    if stock_pool == 'hs300':
        df = ak.index_stock_cons(symbol="000300")
        stock_list = df['品种代码'].tolist()
    else:
        df = ak.stock_zh_a_spot_em()
        stock_list = df['代码'].tolist()

    print(f"股票池共 {len(stock_list)} 只股票")

    # 获取实时行情（一次性获取所有股票）
    print("正在获取实时行情...")
    time.sleep(random.uniform(1, 2))

    spot_df = ak.stock_zh_a_spot_em()

    # 筛选条件
    filtered = spot_df[spot_df['代码'].isin(stock_list)].copy()

    # 过滤条件：
    # 1. 涨跌幅在 -2% 到 +5% 之间（避免极端情况）
    # 2. 成交量 > 0
    # 3. 市盈率 > 0 且 < 100（排除亏损和高估值）
    # 4. 换手率 > 0.5%（有一定流动性）

    filtered = filtered[
        (filtered['涨跌幅'] > -2) &
        (filtered['涨跌幅'] < 5) &
        (filtered['成交量'] > 0) &
        (filtered['市盈率-动态'] > 0) &
        (filtered['市盈率-动态'] < 100) &
        (filtered['换手率'] > 0.5)
    ]

    print(f"初步筛选后剩余 {len(filtered)} 只股票")

    # 按综合指标排序
    # 简单评分：涨跌幅 + 换手率 - 市盈率/10
    filtered['简单评分'] = (
        filtered['涨跌幅'] * 0.3 +
        filtered['换手率'] * 0.2 -
        filtered['市盈率-动态'] / 10
    )

    # 取前N只
    top_stocks = filtered.nlargest(target_count, '简单评分')

    result = top_stocks['代码'].tolist()

    print(f"最终筛选出 {len(result)} 只候选股票")
    print("候选股票:", result[:10], "..." if len(result) > 10 else "")

    return result


if __name__ == "__main__":
    # 测试
    stocks = quick_filter_stocks('hs300', 20)
    print(f"\n筛选完成，共 {len(stocks)} 只股票")
