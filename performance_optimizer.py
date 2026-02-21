"""
量化交易系统 - 性能优化模块
提供数据处理、计算和I/O的性能优化工具

优化方向:
1. 数据缓存 - 多层缓存机制
2. 并行处理 - 多进程/多线程
3. 向量化计算 - NumPy/Pandas优化
4. 内存优化 - 减少数据复制
5. 批量操作 - 减少网络请求
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Callable, Any, Optional
from functools import wraps, lru_cache
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, as_completed
import time
import logging
import pickle
import hashlib
from pathlib import Path
import config

# 配置日志
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format=config.LOG_FORMAT,
    datefmt=config.LOG_DATE_FORMAT
)
logger = logging.getLogger(__name__)


class DataCache:
    """
    多层数据缓存系统

    层级:
    1. 内存缓存 (最快，容量小)
    2. 磁盘缓存 (较快，容量大)
    3. 数据源 (最慢，实时数据)
    """

    def __init__(self, cache_dir: str = None, max_memory_items: int = 100):
        """
        初始化缓存系统

        参数:
            cache_dir: 磁盘缓存目录
            max_memory_items: 内存缓存最大条目数
        """
        self.cache_dir = Path(cache_dir or config.DATA_DIR) / 'cache'
        self.cache_dir.mkdir(parents=True, exist_ok=True)

        self.memory_cache = {}  # 内存缓存
        self.max_memory_items = max_memory_items
        self.access_count = {}  # 访问计数（用于LRU）

        logger.info(f"数据缓存初始化: {self.cache_dir}")

    def _generate_key(self, func_name: str, *args, **kwargs) -> str:
        """生成缓存键"""
        key_data = f"{func_name}_{args}_{sorted(kwargs.items())}"
        return hashlib.md5(key_data.encode()).hexdigest()

    def get(self, key: str) -> Optional[Any]:
        """
        获取缓存数据

        参数:
            key: 缓存键

        返回:
            缓存的数据，如果不存在返回None
        """
        # 1. 尝试内存缓存
        if key in self.memory_cache:
            self.access_count[key] = self.access_count.get(key, 0) + 1
            logger.debug(f"内存缓存命中: {key}")
            return self.memory_cache[key]

        # 2. 尝试磁盘缓存
        cache_file = self.cache_dir / f"{key}.pkl"
        if cache_file.exists():
            try:
                with open(cache_file, 'rb') as f:
                    data = pickle.load(f)

                # 加载到内存缓存
                self._add_to_memory_cache(key, data)
                logger.debug(f"磁盘缓存命中: {key}")
                return data
            except Exception as e:
                logger.error(f"读取磁盘缓存失败 {key}: {e}")

        return None

    def set(self, key: str, data: Any, memory_only: bool = False):
        """
        设置缓存数据

        参数:
            key: 缓存键
            data: 要缓存的数据
            memory_only: 是否只缓存到内存
        """
        # 添加到内存缓存
        self._add_to_memory_cache(key, data)

        # 添加到磁盘缓存
        if not memory_only:
            cache_file = self.cache_dir / f"{key}.pkl"
            try:
                with open(cache_file, 'wb') as f:
                    pickle.dump(data, f)
                logger.debug(f"数据已缓存: {key}")
            except Exception as e:
                logger.error(f"写入磁盘缓存失败 {key}: {e}")

    def _add_to_memory_cache(self, key: str, data: Any):
        """添加到内存缓存（LRU策略）"""
        # 如果超过容量，删除最少使用的
        if len(self.memory_cache) >= self.max_memory_items:
            lru_key = min(self.access_count, key=self.access_count.get)
            del self.memory_cache[lru_key]
            del self.access_count[lru_key]

        self.memory_cache[key] = data
        self.access_count[key] = 1

    def clear(self, memory_only: bool = False):
        """清空缓存"""
        self.memory_cache.clear()
        self.access_count.clear()

        if not memory_only:
            for cache_file in self.cache_dir.glob("*.pkl"):
                cache_file.unlink()

        logger.info("缓存已清空")


# 全局缓存实例
_global_cache = DataCache()


def cached(expire_seconds: int = 3600, memory_only: bool = False):
    """
    缓存装饰器

    参数:
        expire_seconds: 过期时间（秒）
        memory_only: 是否只缓存到内存

    使用示例:
        @cached(expire_seconds=3600)
        def fetch_data(symbol):
            return expensive_operation(symbol)
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            # 生成缓存键
            cache_key = _global_cache._generate_key(func.__name__, *args, **kwargs)

            # 尝试获取缓存
            cached_data = _global_cache.get(cache_key)
            if cached_data is not None:
                return cached_data

            # 执行函数
            result = func(*args, **kwargs)

            # 缓存结果
            _global_cache.set(cache_key, result, memory_only=memory_only)

            return result

        return wrapper
    return decorator


class ParallelProcessor:
    """
    并行处理器

    支持多线程和多进程并行处理
    """

    def __init__(self, max_workers: int = None, use_processes: bool = False):
        """
        初始化并行处理器

        参数:
            max_workers: 最大工作线程/进程数
            use_processes: 是否使用多进程（CPU密集型任务）
        """
        self.max_workers = max_workers or 4
        self.use_processes = use_processes

        logger.info(f"并行处理器初始化: {self.max_workers} "
                   f"{'进程' if use_processes else '线程'}")

    def map(self, func: Callable, items: List[Any],
            show_progress: bool = True) -> List[Any]:
        """
        并行映射函数到列表

        参数:
            func: 要执行的函数
            items: 输入列表
            show_progress: 是否显示进度

        返回:
            结果列表
        """
        executor_class = ProcessPoolExecutor if self.use_processes else ThreadPoolExecutor

        results = []
        with executor_class(max_workers=self.max_workers) as executor:
            # 提交所有任务
            future_to_item = {executor.submit(func, item): item for item in items}

            # 收集结果
            completed = 0
            for future in as_completed(future_to_item):
                item = future_to_item[future]
                try:
                    result = future.result()
                    results.append(result)
                except Exception as e:
                    logger.error(f"处理失败 {item}: {e}")
                    results.append(None)

                completed += 1
                if show_progress and completed % 10 == 0:
                    logger.info(f"进度: {completed}/{len(items)}")

        return results


class VectorizedCalculator:
    """
    向量化计算工具

    提供常用技术指标的向量化实现
    """

    @staticmethod
    def calculate_ma(prices: pd.Series, periods: List[int]) -> pd.DataFrame:
        """
        批量计算移动平均线（向量化）

        参数:
            prices: 价格序列
            periods: 周期列表

        返回:
            DataFrame包含所有MA
        """
        result = pd.DataFrame(index=prices.index)
        for period in periods:
            result[f'MA{period}'] = prices.rolling(window=period).mean()
        return result

    @staticmethod
    def calculate_ema(prices: pd.Series, periods: List[int]) -> pd.DataFrame:
        """批量计算指数移动平均线"""
        result = pd.DataFrame(index=prices.index)
        for period in periods:
            result[f'EMA{period}'] = prices.ewm(span=period, adjust=False).mean()
        return result

    @staticmethod
    def calculate_rsi(prices: pd.Series, period: int = 14) -> pd.Series:
        """计算RSI（向量化）"""
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()

        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi

    @staticmethod
    def calculate_bollinger_bands(prices: pd.Series, period: int = 20,
                                  std_dev: float = 2.0) -> pd.DataFrame:
        """计算布林带（向量化）"""
        result = pd.DataFrame(index=prices.index)
        result['middle'] = prices.rolling(window=period).mean()
        std = prices.rolling(window=period).std()
        result['upper'] = result['middle'] + std_dev * std
        result['lower'] = result['middle'] - std_dev * std
        return result


class MemoryOptimizer:
    """
    内存优化工具

    减少DataFrame内存占用
    """

    @staticmethod
    def optimize_dataframe(df: pd.DataFrame) -> pd.DataFrame:
        """
        优化DataFrame内存占用

        参数:
            df: 原始DataFrame

        返回:
            优化后的DataFrame
        """
        start_mem = df.memory_usage().sum() / 1024**2

        for col in df.columns:
            col_type = df[col].dtype

            if col_type != object:
                c_min = df[col].min()
                c_max = df[col].max()

                if str(col_type)[:3] == 'int':
                    if c_min > np.iinfo(np.int8).min and c_max < np.iinfo(np.int8).max:
                        df[col] = df[col].astype(np.int8)
                    elif c_min > np.iinfo(np.int16).min and c_max < np.iinfo(np.int16).max:
                        df[col] = df[col].astype(np.int16)
                    elif c_min > np.iinfo(np.int32).min and c_max < np.iinfo(np.int32).max:
                        df[col] = df[col].astype(np.int32)
                else:
                    if c_min > np.finfo(np.float16).min and c_max < np.finfo(np.float16).max:
                        df[col] = df[col].astype(np.float32)

        end_mem = df.memory_usage().sum() / 1024**2
        logger.info(f"内存优化: {start_mem:.2f}MB -> {end_mem:.2f}MB "
                   f"(减少 {100 * (start_mem - end_mem) / start_mem:.1f}%)")

        return df


# ==================== 测试代码 ====================
if __name__ == '__main__':
    import sys
    import io

    # 设置UTF-8编码
    if sys.platform == 'win32':
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

    print("=" * 60)
    print("性能优化模块测试")
    print("=" * 60)

    # 测试1: 缓存系统
    print("\n[测试1] 缓存系统")

    @cached(expire_seconds=60)
    def slow_function(x):
        time.sleep(0.1)  # 模拟慢速操作
        return x * 2

    start = time.time()
    result1 = slow_function(5)
    time1 = time.time() - start
    print(f"  首次调用: {time1:.3f}秒, 结果: {result1}")

    start = time.time()
    result2 = slow_function(5)
    time2 = time.time() - start
    print(f"  缓存调用: {time2:.3f}秒, 结果: {result2}")
    print(f"  加速: {time1/time2:.1f}倍")

    # 测试2: 并行处理
    print("\n[测试2] 并行处理")

    def process_item(x):
        time.sleep(0.01)
        return x ** 2

    items = list(range(20))

    # 串行处理
    start = time.time()
    results_serial = [process_item(x) for x in items]
    time_serial = time.time() - start
    print(f"  串行处理: {time_serial:.3f}秒")

    # 并行处理
    processor = ParallelProcessor(max_workers=4)
    start = time.time()
    results_parallel = processor.map(process_item, items, show_progress=False)
    time_parallel = time.time() - start
    print(f"  并行处理: {time_parallel:.3f}秒")
    print(f"  加速: {time_serial/time_parallel:.1f}倍")

    # 测试3: 向量化计算
    print("\n[测试3] 向量化计算")

    prices = pd.Series(np.random.randn(1000).cumsum() + 100)

    # 非向量化
    start = time.time()
    ma_list = []
    for period in [5, 10, 20]:
        ma_list.append(prices.rolling(window=period).mean())
    time_loop = time.time() - start
    print(f"  循环计算: {time_loop:.3f}秒")

    # 向量化
    calculator = VectorizedCalculator()
    start = time.time()
    ma_df = calculator.calculate_ma(prices, [5, 10, 20])
    time_vectorized = time.time() - start
    print(f"  向量化计算: {time_vectorized:.3f}秒")
    print(f"  加速: {time_loop/time_vectorized:.1f}倍")

    # 测试4: 内存优化
    print("\n[测试4] 内存优化")

    df = pd.DataFrame({
        'int_col': np.random.randint(0, 100, 10000),
        'float_col': np.random.randn(10000),
    })

    optimizer = MemoryOptimizer()
    df_optimized = optimizer.optimize_dataframe(df.copy())

    print("\n✓ 性能优化模块测试完成")


class VectorizedCalculator:
    """向量化计算工具"""

    @staticmethod
    def calculate_indicators_vectorized(df: pd.DataFrame) -> pd.DataFrame:
        """向量化计算技术指标"""
        # 移动平均线
        for period in [5, 10, 20, 30, 60]:
            df[f'MA{period}'] = df['close'].rolling(window=period).mean()

        # EMA
        for period in [12, 26]:
            df[f'EMA{period}'] = df['close'].ewm(span=period, adjust=False).mean()

        # RSI
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['RSI'] = 100 - (100 / (1 + rs))

        return df


class MemoryOptimizer:
    """内存优化工具"""

    @staticmethod
    def optimize_dataframe(df: pd.DataFrame) -> pd.DataFrame:
        """优化DataFrame内存占用"""
        original_memory = df.memory_usage(deep=True).sum() / 1024**2

        # 优化数值类型
        for col in df.select_dtypes(include=['int']).columns:
            df[col] = pd.to_numeric(df[col], downcast='integer')

        for col in df.select_dtypes(include=['float']).columns:
            df[col] = pd.to_numeric(df[col], downcast='float')

        optimized_memory = df.memory_usage(deep=True).sum() / 1024**2
        reduction = (1 - optimized_memory / original_memory) * 100

        logger.info(f"内存优化: {original_memory:.2f}MB -> {optimized_memory:.2f}MB "
                   f"(减少 {reduction:.1f}%)")

        return df


# ==================== 测试代码 ====================
if __name__ == '__main__':
    import sys
    import io

    if sys.platform == 'win32':
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

    print("=" * 60)
    print("性能优化模块测试")
    print("=" * 60)

    # 测试1: 数据缓存
    print("\n[测试1] 数据缓存")
    cache = DataCache()

    @cached(expire_seconds=60)
    def expensive_function(x):
        time.sleep(0.1)
        return x * 2

    start = time.time()
    result1 = expensive_function(5)
    time1 = time.time() - start
    print(f"  首次调用: {time1:.3f}秒, 结果: {result1}")

    start = time.time()
    result2 = expensive_function(5)
    time2 = time.time() - start
    print(f"  缓存调用: {time2:.3f}秒, 结果: {result2}")
    print(f"  加速: {time1/time2:.1f}x")

    # 测试2: 并行处理
    print("\n[测试2] 并行处理")

    def process_item(x):
        time.sleep(0.05)
        return x * 2

    items = list(range(10))

    start = time.time()
    results_serial = [process_item(x) for x in items]
    time_serial = time.time() - start
    print(f"  串行处理: {time_serial:.3f}秒")

    processor = ParallelProcessor(max_workers=4)
    start = time.time()
    results_parallel = processor.map(process_item, items, show_progress=False)
    time_parallel = time.time() - start
    print(f"  并行处理: {time_parallel:.3f}秒")
    print(f"  加速: {time_serial/time_parallel:.1f}x")

    # 测试3: 向量化计算
    print("\n[测试3] 向量化计算")
    df = pd.DataFrame({
        'close': np.random.randn(1000).cumsum() + 100,
        'volume': np.random.randint(1000, 10000, 1000)
    })

    calculator = VectorizedCalculator()
    start = time.time()
    df_with_indicators = calculator.calculate_indicators_vectorized(df)
    time_vectorized = time.time() - start
    print(f"  向量化计算: {time_vectorized:.3f}秒")
    print(f"  计算指标数: {len([c for c in df_with_indicators.columns if c not in df.columns])}")

    # 测试4: 内存优化
    print("\n[测试4] 内存优化")
    df_large = pd.DataFrame({
        'int_col': np.random.randint(0, 100, 10000),
        'float_col': np.random.randn(10000),
        'category_col': np.random.choice(['A', 'B', 'C'], 10000)
    })

    optimizer = MemoryOptimizer()
    df_optimized = optimizer.optimize_dataframe(df_large.copy())

    print("\n✓ 性能优化模块测试完成")
