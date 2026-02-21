"""
快速数据加载器 - 使用Parquet格式
目标: 数据加载时间 <10秒, 内存占用减半
"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import pandas as pd
import numpy as np
from pathlib import Path
import time
import logging
from typing import List, Optional
import pyarrow as pa
import pyarrow.parquet as pq
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import warnings
warnings.filterwarnings('ignore')

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class FastDataLoader:
    """快速数据加载器"""

    def __init__(self, data_root: str):
        """
        初始化

        参数:
            data_root: 数据根目录
        """
        self.data_root = Path(data_root)
        self.cache_dir = Path('data/fast_cache')
        self.cache_dir.mkdir(parents=True, exist_ok=True)

        logger.info(f"快速数据加载器初始化: {data_root}")

    def convert_pkl_to_parquet(self, pkl_file: Path, parquet_file: Path):
        """
        将Pickle文件转换为Parquet格式

        参数:
            pkl_file: Pickle文件路径
            parquet_file: Parquet文件路径
        """
        logger.info(f"转换 {pkl_file.name} -> {parquet_file.name}")

        try:
            # 读取Pickle
            start = time.time()
            df = pd.read_pickle(pkl_file)
            pkl_time = time.time() - start

            # 优化数据类型
            df = self.optimize_dtypes(df)

            # 保存为Parquet
            start = time.time()
            df.to_parquet(
                parquet_file,
                engine='pyarrow',
                compression='snappy',  # 快速压缩
                index=False
            )
            parquet_time = time.time() - start

            logger.info(f"✓ 转换完成")
            logger.info(f"  Pickle读取: {pkl_time:.2f}秒")
            logger.info(f"  Parquet写入: {parquet_time:.2f}秒")
            logger.info(f"  文件大小: {parquet_file.stat().st_size / 1024 / 1024:.1f}MB")

            return True

        except Exception as e:
            logger.error(f"转换失败: {e}")
            return False

    def optimize_dtypes(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        优化数据类型，减少内存占用

        参数:
            df: 原始DataFrame

        返回:
            优化后的DataFrame
        """
        logger.info("优化数据类型...")

        original_memory = df.memory_usage(deep=True).sum() / 1024 / 1024

        # 优化数值列
        for col in df.select_dtypes(include=['float64']).columns:
            df[col] = df[col].astype('float32')

        for col in df.select_dtypes(include=['int64']).columns:
            df[col] = df[col].astype('int32')

        # 优化字符串列
        for col in df.select_dtypes(include=['object']).columns:
            if df[col].nunique() / len(df) < 0.5:  # 重复值多，使用category
                df[col] = df[col].astype('category')

        optimized_memory = df.memory_usage(deep=True).sum() / 1024 / 1024

        logger.info(f"✓ 内存优化完成")
        logger.info(f"  原始: {original_memory:.1f}MB")
        logger.info(f"  优化后: {optimized_memory:.1f}MB")
        logger.info(f"  减少: {(1 - optimized_memory/original_memory)*100:.1f}%")

        return df

    def load_parquet_fast(self, parquet_file: Path, columns: Optional[List[str]] = None) -> pd.DataFrame:
        """
        快速加载Parquet文件

        参数:
            parquet_file: Parquet文件路径
            columns: 需要加载的列，None表示全部

        返回:
            DataFrame
        """
        start = time.time()

        try:
            # 使用PyArrow读取（比pandas快）
            table = pq.read_table(parquet_file, columns=columns)
            df = table.to_pandas()

            load_time = time.time() - start

            logger.info(f"✓ 加载完成: {parquet_file.name}")
            logger.info(f"  耗时: {load_time:.2f}秒")
            logger.info(f"  数据量: {len(df):,} 行")
            logger.info(f"  内存: {df.memory_usage(deep=True).sum() / 1024 / 1024:.1f}MB")

            return df

        except Exception as e:
            logger.error(f"加载失败: {e}")
            return pd.DataFrame()

    def load_intraday_data_fast(
        self,
        timeframe: str = '60分钟',
        years: List[int] = [2023, 2024],
        max_stocks: int = 200
    ) -> pd.DataFrame:
        """
        快速加载分时数据

        参数:
            timeframe: 时间周期
            years: 年份列表
            max_stocks: 最大股票数

        返回:
            DataFrame
        """
        logger.info("=" * 80)
        logger.info("🚀 快速加载分时数据")
        logger.info("=" * 80)
        logger.info(f"时间周期: {timeframe}")
        logger.info(f"年份: {years}")
        logger.info(f"最大股票数: {max_stocks}")

        start_total = time.time()

        # 检查Parquet缓存
        cache_file = self.cache_dir / f"{timeframe}_{'_'.join(map(str, years))}.parquet"

        if cache_file.exists():
            logger.info(f"从Parquet缓存加载: {cache_file.name}")
            df = self.load_parquet_fast(cache_file)

            if not df.empty:
                # 限制股票数量
                unique_stocks = df['代码'].unique()[:max_stocks]
                df = df[df['代码'].isin(unique_stocks)]

                total_time = time.time() - start_total
                logger.info("=" * 80)
                logger.info(f"✅ 加载完成！总耗时: {total_time:.2f}秒")
                logger.info("=" * 80)

                return df

        # 如果没有Parquet缓存，从Pickle转换
        logger.info("Parquet缓存不存在，从Pickle转换...")

        pkl_file = Path('data/intraday_cache') / f"{timeframe}_{'_'.join(map(str, years))}.pkl"

        if pkl_file.exists():
            # 转换为Parquet
            self.convert_pkl_to_parquet(pkl_file, cache_file)

            # 加载Parquet
            df = self.load_parquet_fast(cache_file)

            if not df.empty:
                # 限制股票数量
                unique_stocks = df['代码'].unique()[:max_stocks]
                df = df[df['代码'].isin(unique_stocks)]

                total_time = time.time() - start_total
                logger.info("=" * 80)
                logger.info(f"✅ 加载完成！总耗时: {total_time:.2f}秒")
                logger.info("=" * 80)

                return df
        else:
            logger.error(f"数据文件不存在: {pkl_file}")
            return pd.DataFrame()

    def parallel_load_multiple_files(self, file_list: List[Path]) -> pd.DataFrame:
        """
        并行加载多个文件

        参数:
            file_list: 文件路径列表

        返回:
            合并后的DataFrame
        """
        logger.info(f"并行加载 {len(file_list)} 个文件...")

        start = time.time()

        with ThreadPoolExecutor(max_workers=4) as executor:
            dfs = list(executor.map(self.load_parquet_fast, file_list))

        # 合并
        df = pd.concat([d for d in dfs if not d.empty], ignore_index=True)

        load_time = time.time() - start

        logger.info(f"✓ 并行加载完成")
        logger.info(f"  耗时: {load_time:.2f}秒")
        logger.info(f"  总数据量: {len(df):,} 行")

        return df

def benchmark_loading_speed():
    """性能基准测试"""
    print("\n" + "=" * 80)
    print("📊 数据加载性能测试")
    print("=" * 80)

    loader = FastDataLoader(r'D:\BaiduNetdiskDownload\A股分时数据\A股_分时数据_沪深')

    # 测试1: Pickle加载（原方法）
    print("\n[测试1] Pickle格式加载")
    pkl_file = Path('data/intraday_cache/60分钟_2023_2024.pkl')

    if pkl_file.exists():
        start = time.time()
        df_pkl = pd.read_pickle(pkl_file)
        pkl_time = time.time() - start

        print(f"  耗时: {pkl_time:.2f}秒")
        print(f"  数据量: {len(df_pkl):,} 行")
        print(f"  内存: {df_pkl.memory_usage(deep=True).sum() / 1024 / 1024:.1f}MB")
    else:
        print("  Pickle文件不存在")
        pkl_time = None

    # 测试2: Parquet加载（新方法）
    print("\n[测试2] Parquet格式加载")
    start = time.time()
    df_parquet = loader.load_intraday_data_fast(
        timeframe='60分钟',
        years=[2023, 2024],
        max_stocks=200
    )
    parquet_time = time.time() - start

    print(f"  耗时: {parquet_time:.2f}秒")
    print(f"  数据量: {len(df_parquet):,} 行")
    print(f"  内存: {df_parquet.memory_usage(deep=True).sum() / 1024 / 1024:.1f}MB")

    # 对比
    print("\n" + "=" * 80)
    print("📈 性能对比")
    print("=" * 80)

    if pkl_time:
        speedup = pkl_time / parquet_time
        print(f"Pickle加载: {pkl_time:.2f}秒")
        print(f"Parquet加载: {parquet_time:.2f}秒")
        print(f"提速: {speedup:.1f}倍")

        if parquet_time < 10:
            print(f"\n✅ 达标！加载时间 {parquet_time:.2f}秒 < 10秒")
        else:
            print(f"\n❌ 未达标！加载时间 {parquet_time:.2f}秒 >= 10秒")
    else:
        print(f"Parquet加载: {parquet_time:.2f}秒")

        if parquet_time < 10:
            print(f"\n✅ 达标！加载时间 {parquet_time:.2f}秒 < 10秒")
        else:
            print(f"\n❌ 未达标！加载时间 {parquet_time:.2f}秒 >= 10秒")

    print("=" * 80)

def main():
    """主函数"""
    print("\n" + "=" * 80)
    print("🚀 快速数据加载器")
    print("=" * 80)
    print()

    # 运行性能测试
    benchmark_loading_speed()

if __name__ == '__main__':
    main()
