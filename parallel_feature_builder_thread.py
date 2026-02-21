# -*- coding: utf-8 -*-
"""
特征计算并行化 - ThreadPool版本（Windows兼容）
使用ThreadPoolExecutor代替ProcessPoolExecutor
"""
import pandas as pd
import numpy as np
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import time
import warnings
warnings.filterwarnings('ignore')

DATA_DIR = Path('data/cleaned')


def calculate_stock_features(args):
    """计算单只股票的特征"""
    code, group = args

    try:
        if len(group) < 60:
            return None

        # 中文列名映射
        close = group['收盘价'].values if '收盘价' in group.columns else group['close'].values
        high = group['最高价'].values if '最高价' in group.columns else group['high'].values
        low = group['最低价'].values if '最低价' in group.columns else group['low'].values
        volume = group['成交量(手)'].values if '成交量(手)' in group.columns else group['volume'].values
        date_col = '日期' if '日期' in group.columns else 'date'

        features = {
            'code': code,
            'date': group[date_col].values[-1],
            'close': close[-1],
        }

        # 价格位置
        features['price_position'] = (close[-1] - low[-1]) / (high[-1] - low[-1] + 1e-10)

        # 收益率
        features['return_1d'] = (close[-1] - close[-2]) / close[-2] if len(close) > 1 else 0
        features['return_5d'] = (close[-1] - close[-5]) / close[-5] if len(close) > 5 else 0
        features['return_20d'] = (close[-1] - close[-20]) / close[-20] if len(close) > 20 else 0

        # 均线比率
        features['ma5_ratio'] = close[-1] / (np.mean(close[-5:]) + 1e-10)
        features['ma10_ratio'] = close[-1] / (np.mean(close[-10:]) + 1e-10)
        features['ma20_ratio'] = close[-1] / (np.mean(close[-20:]) + 1e-10)
        features['ma60_ratio'] = close[-1] / (np.mean(close[-60:]) + 1e-10)

        # 成交量比率
        vol_ma5 = np.mean(volume[-5:])
        features['volume_ratio'] = volume[-1] / (vol_ma5 + 1)

        # 振幅
        features['amplitude'] = (high[-1] - low[-1]) / (close[-1] + 1e-10)
        features['amplitude_5d'] = np.mean((high[-5:] - low[-5:]) / (close[-5:] + 1e-10))

        # RSI
        delta = np.diff(close[-15:])
        gain = np.mean(delta[delta > 0]) if len(delta[delta > 0]) > 0 else 0
        loss = -np.mean(delta[delta < 0]) if len(delta[delta < 0]) > 0 else 0
        rs = gain / (loss + 1e-10)
        features['rsi'] = 100 - (100 / (1 + rs))

        # BOLL位置
        ma20 = np.mean(close[-20:])
        std20 = np.std(close[-20:])
        boll_upper = ma20 + 2 * std20
        boll_lower = ma20 - 2 * std20
        features['boll_position'] = (close[-1] - boll_lower) / (boll_upper - boll_lower + 1e-10)

        # 波动率
        features['volatility_20d'] = np.std(np.diff(close[-21:]) / close[-21:-1]) if len(close) > 21 else 0

        # 趋势强度
        features['trend_strength'] = (close[-1] - close[-20]) / (np.max(close[-20:]) - np.min(close[-20:]) + 1e-10)

        return features

    except Exception as e:
        return None


def build_features_parallel_thread(df, n_workers=None):
    """使用ThreadPoolExecutor并行计算"""
    import os
    if n_workers is None:
        n_workers = min(8, os.cpu_count())  # 限制最大worker数

    print(f"Building features with {n_workers} thread workers...")

    # 按股票分组
    code_col = '股票代码' if '股票代码' in df.columns else 'code'
    grouped = df.groupby(code_col)
    stock_data = [(code, group) for code, group in grouped]

    print(f"  Total stocks: {len(stock_data)}")

    # 并行计算
    results = []
    start = time.time()

    with ThreadPoolExecutor(max_workers=n_workers) as executor:
        futures = {executor.submit(calculate_stock_features, data): data[0] for data in stock_data}

        completed = 0
        for future in as_completed(futures):
            result = future.result()
            if result:
                results.append(result)
            completed += 1
            if completed % 1000 == 0:
                print(f"    Processed {completed}/{len(stock_data)} stocks...")

    elapsed = time.time() - start
    print(f"  Completed in {elapsed:.1f}s ({len(results)} stocks)")

    return pd.DataFrame(results)


def build_features_sequential(df):
    """串行计算（用于对比）"""
    print("Building features sequentially...")

    code_col = '股票代码' if '股票代码' in df.columns else 'code'
    grouped = df.groupby(code_col)
    stock_data = [(code, group) for code, group in grouped]

    results = []
    start = time.time()

    for i, data in enumerate(stock_data):
        result = calculate_stock_features(data)
        if result:
            results.append(result)
        if (i + 1) % 1000 == 0:
            print(f"    Processed {i+1}/{len(stock_data)} stocks...")

    elapsed = time.time() - start
    print(f"  Completed in {elapsed:.1f}s ({len(results)} stocks)")

    return pd.DataFrame(results)


def benchmark():
    """性能对比测试"""
    print("=" * 60)
    print("Feature Calculation Benchmark (ThreadPool)")
    print("=" * 60)

    # 加载数据
    parquet_file = DATA_DIR / 'cleaned_stocks.parquet'
    print(f"\nLoading data from {parquet_file}...")

    start = time.time()
    df = pd.read_parquet(parquet_file)
    print(f"  Loaded {len(df)} rows in {time.time()-start:.1f}s")

    # 串行计算
    print("\n[1] Sequential calculation:")
    start = time.time()
    df_seq = build_features_sequential(df)
    seq_time = time.time() - start

    # 并行计算（4 workers）
    print("\n[2] Parallel calculation (4 workers):")
    start = time.time()
    df_par4 = build_features_parallel_thread(df, n_workers=4)
    par4_time = time.time() - start

    # 并行计算（8 workers）
    print("\n[3] Parallel calculation (8 workers):")
    start = time.time()
    df_par8 = build_features_parallel_thread(df, n_workers=8)
    par8_time = time.time() - start

    # 结果对比
    print("\n" + "=" * 60)
    print("Results")
    print("=" * 60)
    print(f"Sequential:        {seq_time:.1f}s")
    print(f"Parallel (4w):     {par4_time:.1f}s  (speedup: {seq_time/par4_time:.2f}x)")
    print(f"Parallel (8w):     {par8_time:.1f}s  (speedup: {seq_time/par8_time:.2f}x)")

    # 保存结果
    output_file = DATA_DIR / 'thread_parallel_features.parquet'
    df_par8.to_parquet(output_file)
    print(f"\nFeatures saved to: {output_file}")

    return df_par8


if __name__ == '__main__':
    benchmark()
