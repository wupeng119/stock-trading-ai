"""
高性能数据处理模块
- 向量化计算
- 并行处理
- 内存优化
- 缓存管理
"""

import numpy as np
import pandas as pd
import logging
from typing import List, Dict, Optional, Callable
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import time
from functools import lru_cache
import gc

logger = logging.getLogger(__name__)


class HighPerformanceDataProcessor:
    """高性能数据处理器"""

    def __init__(self, n_workers: int = 4):
        self.n_workers = n_workers
        self.cache = {}
        self.cache_hits = 0
        self.cache_misses = 0

    def load_parquet_optimized(self, file_path: str, columns: List[str] = None) -> pd.DataFrame:
        """
        优化的Parquet加载

        参数:
            file_path: 文件路径
            columns: 需要的列（减少内存）
        """
        start = time.time()

        # 使用pyarrow引擎，只读取需要的列
        df = pd.read_parquet(file_path, columns=columns, engine='pyarrow')

        # 优化数据类型
        df = self.optimize_dtypes(df)

        elapsed = time.time() - start
        logger.info(f"加载完成: {len(df)} 行, {elapsed:.2f}秒, "
                   f"内存: {df.memory_usage(deep=True).sum() / 1024 / 1024:.1f}MB")

        return df

    def optimize_dtypes(self, df: pd.DataFrame) -> pd.DataFrame:
        """优化数据类型减少内存"""
        for col in df.columns:
            col_type = df[col].dtype

            if col_type == 'float64':
                df[col] = df[col].astype('float32')
            elif col_type == 'int64':
                # 根据范围选择最小类型
                col_min = df[col].min()
                col_max = df[col].max()
                if col_min >= 0:
                    if col_max < 255:
                        df[col] = df[col].astype('uint8')
                    elif col_max < 65535:
                        df[col] = df[col].astype('uint16')
                    else:
                        df[col] = df[col].astype('uint32')
                else:
                    if col_min > -128 and col_max < 127:
                        df[col] = df[col].astype('int8')
                    elif col_min > -32768 and col_max < 32767:
                        df[col] = df[col].astype('int16')
                    else:
                        df[col] = df[col].astype('int32')
            elif col_type == 'object':
                # 字符串列：如果唯一值少，转为category
                if df[col].nunique() / len(df) < 0.5:
                    df[col] = df[col].astype('category')

        return df

    def calculate_indicators_vectorized(self, df: pd.DataFrame) -> pd.DataFrame:
        """向量化计算技术指标"""
        start = time.time()

        close = df['收盘价'].values
        high = df['最高价'].values
        low = df['最低价'].values
        volume = df['成交量(手)'].values

        # MA - 向量化
        for period in [5, 10, 20, 60]:
            df[f'MA{period}'] = self._rolling_mean(close, period)

        # EMA - 向量化
        for period in [12, 26]:
            df[f'EMA{period}'] = self._ema(close, period)

        # MACD
        ema12 = self._ema(close, 12)
        ema26 = self._ema(close, 26)
        df['MACD'] = ema12 - ema26
        df['MACD_Signal'] = self._ema(df['MACD'].values, 9)
        df['MACD_Hist'] = df['MACD'] - df['MACD_Signal']

        # RSI - 向量化
        df['RSI'] = self._rsi(close, 14)

        # ATR - 向量化
        df['ATR'] = self._atr(high, low, close, 14)

        # 布林带
        ma20 = self._rolling_mean(close, 20)
        std20 = self._rolling_std(close, 20)
        df['BB_Upper'] = ma20 + 2 * std20
        df['BB_Middle'] = ma20
        df['BB_Lower'] = ma20 - 2 * std20

        # 成交量指标
        df['Vol_MA5'] = self._rolling_mean(volume, 5)
        df['Vol_Ratio'] = volume / df['Vol_MA5'].values

        elapsed = time.time() - start
        logger.info(f"指标计算完成: {elapsed:.2f}秒")

        return df

    @staticmethod
    def _rolling_mean(arr: np.ndarray, window: int) -> np.ndarray:
        """向量化滚动均值"""
        result = np.full(len(arr), np.nan)
        cumsum = np.cumsum(np.insert(arr, 0, 0))
        result[window-1:] = (cumsum[window:] - cumsum[:-window]) / window
        return result

    @staticmethod
    def _rolling_std(arr: np.ndarray, window: int) -> np.ndarray:
        """向量化滚动标准差"""
        result = np.full(len(arr), np.nan)
        for i in range(window - 1, len(arr)):
            result[i] = np.std(arr[i-window+1:i+1])
        return result

    @staticmethod
    def _ema(arr: np.ndarray, period: int) -> np.ndarray:
        """向量化EMA"""
        result = np.zeros(len(arr))
        multiplier = 2 / (period + 1)
        result[0] = arr[0]
        for i in range(1, len(arr)):
            result[i] = (arr[i] - result[i-1]) * multiplier + result[i-1]
        return result

    @staticmethod
    def _rsi(close: np.ndarray, period: int = 14) -> np.ndarray:
        """向量化RSI"""
        delta = np.diff(close, prepend=close[0])
        gain = np.where(delta > 0, delta, 0)
        loss = np.where(delta < 0, -delta, 0)

        avg_gain = np.zeros(len(close))
        avg_loss = np.zeros(len(close))

        # 初始平均
        avg_gain[period] = np.mean(gain[1:period+1])
        avg_loss[period] = np.mean(loss[1:period+1])

        # 平滑平均
        for i in range(period + 1, len(close)):
            avg_gain[i] = (avg_gain[i-1] * (period - 1) + gain[i]) / period
            avg_loss[i] = (avg_loss[i-1] * (period - 1) + loss[i]) / period

        rs = np.where(avg_loss != 0, avg_gain / avg_loss, 0)
        rsi = 100 - (100 / (1 + rs))
        rsi[:period] = np.nan

        return rsi

    @staticmethod
    def _atr(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> np.ndarray:
        """向量化ATR"""
        prev_close = np.roll(close, 1)
        prev_close[0] = close[0]

        tr = np.maximum(
            high - low,
            np.maximum(
                np.abs(high - prev_close),
                np.abs(low - prev_close)
            )
        )

        atr = np.zeros(len(close))
        atr[period-1] = np.mean(tr[:period])

        for i in range(period, len(close)):
            atr[i] = (atr[i-1] * (period - 1) + tr[i]) / period

        atr[:period-1] = np.nan
        return atr

    def process_parallel(self, df: pd.DataFrame, func: Callable,
                        group_col: str = '股票代码') -> pd.DataFrame:
        """
        并行处理数据

        参数:
            df: 数据
            func: 处理函数
            group_col: 分组列
        """
        start = time.time()

        groups = [group for _, group in df.groupby(group_col)]

        with ProcessPoolExecutor(max_workers=self.n_workers) as executor:
            results = list(executor.map(func, groups))

        result_df = pd.concat(results, ignore_index=True)

        elapsed = time.time() - start
        logger.info(f"并行处理完成: {len(groups)} 组, {elapsed:.2f}秒")

        return result_df

    def batch_process(self, df: pd.DataFrame, batch_size: int = 10000,
                     func: Callable = None) -> pd.DataFrame:
        """
        分批处理大数据

        参数:
            df: 数据
            batch_size: 批次大小
            func: 处理函数
        """
        start = time.time()
        results = []

        n_batches = (len(df) + batch_size - 1) // batch_size

        for i in range(n_batches):
            batch_start = i * batch_size
            batch_end = min((i + 1) * batch_size, len(df))
            batch = df.iloc[batch_start:batch_end].copy()

            if func:
                batch = func(batch)

            results.append(batch)

            # 释放内存
            if i % 10 == 0:
                gc.collect()

            logger.info(f"处理批次 {i+1}/{n_batches}")

        result_df = pd.concat(results, ignore_index=True)

        elapsed = time.time() - start
        logger.info(f"分批处理完成: {n_batches} 批, {elapsed:.2f}秒")

        return result_df

    def cache_get(self, key: str) -> Optional[pd.DataFrame]:
        """获取缓存"""
        if key in self.cache:
            self.cache_hits += 1
            return self.cache[key]
        self.cache_misses += 1
        return None

    def cache_set(self, key: str, data: pd.DataFrame, max_size_mb: float = 100):
        """设置缓存"""
        size_mb = data.memory_usage(deep=True).sum() / 1024 / 1024
        if size_mb <= max_size_mb:
            self.cache[key] = data

    def cache_stats(self) -> Dict:
        """缓存统计"""
        total = self.cache_hits + self.cache_misses
        hit_rate = self.cache_hits / total if total > 0 else 0
        return {
            'hits': self.cache_hits,
            'misses': self.cache_misses,
            'hit_rate': hit_rate,
            'cache_size': len(self.cache)
        }

    def clear_cache(self):
        """清除缓存"""
        self.cache.clear()
        gc.collect()


def benchmark():
    """性能基准测试"""
    print("=" * 60)
    print("高性能数据处理基准测试")
    print("=" * 60)

    processor = HighPerformanceDataProcessor(n_workers=4)

    # 生成测试数据
    n_rows = 100000
    print(f"\n生成测试数据: {n_rows} 行")

    np.random.seed(42)
    df = pd.DataFrame({
        '股票代码': np.random.choice(['600000', '600001', '600002'], n_rows),
        '日期': pd.date_range('2020-01-01', periods=n_rows, freq='T'),
        '开盘价': np.random.uniform(10, 20, n_rows),
        '最高价': np.random.uniform(10, 20, n_rows),
        '最低价': np.random.uniform(10, 20, n_rows),
        '收盘价': np.random.uniform(10, 20, n_rows),
        '成交量(手)': np.random.randint(1000, 100000, n_rows),
    })

    # 测试数据类型优化
    print("\n1. 数据类型优化")
    original_mem = df.memory_usage(deep=True).sum() / 1024 / 1024
    start = time.time()
    df_opt = processor.optimize_dtypes(df.copy())
    elapsed = time.time() - start
    optimized_mem = df_opt.memory_usage(deep=True).sum() / 1024 / 1024
    print(f"   原始内存: {original_mem:.1f}MB")
    print(f"   优化后: {optimized_mem:.1f}MB")
    print(f"   减少: {(1 - optimized_mem/original_mem)*100:.1f}%")
    print(f"   耗时: {elapsed:.3f}秒")

    # 测试向量化指标计算
    print("\n2. 向量化指标计算")
    start = time.time()
    df_indicators = processor.calculate_indicators_vectorized(df.copy())
    elapsed = time.time() - start
    print(f"   新增列: {len(df_indicators.columns) - len(df.columns)}")
    print(f"   耗时: {elapsed:.3f}秒")

    # 缓存测试
    print("\n3. 缓存测试")
    processor.cache_set('test_data', df)
    for _ in range(10):
        processor.cache_get('test_data')
    for _ in range(5):
        processor.cache_get('not_exist')
    stats = processor.cache_stats()
    print(f"   命中率: {stats['hit_rate']:.1%}")

    print("\n" + "=" * 60)
    print("基准测试完成!")
    print("=" * 60)


if __name__ == '__main__':
    benchmark()
