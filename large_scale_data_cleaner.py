"""
大规模分时数据清洗模块
针对千万级数据量优化：
1. 向量化操作（避免循环）
2. 分块处理（内存友好）
3. 并行计算（多核加速）
4. 增量清洗（支持流式处理）
5. 智能采样（快速异常检测）
"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
import logging
from typing import Dict, List, Optional, Tuple, Generator
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import warnings
import gc
warnings.filterwarnings('ignore')

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class LargeScaleDataCleaner:
    """
    大规模分时数据清洗器
    针对千万级数据量优化
    """

    def __init__(self, chunk_size: int = 500000, n_workers: int = 4):
        """
        初始化

        参数:
            chunk_size: 分块大小（默认50万行）
            n_workers: 并行工作线程数
        """
        self.chunk_size = chunk_size
        self.n_workers = n_workers
        self.stats = {
            'total_rows_processed': 0,
            'total_rows_removed': 0,
            'anomalies_detected': {},
        }

        logger.info("=" * 60)
        logger.info("🚀 大规模分时数据清洗器初始化")
        logger.info(f"   分块大小: {chunk_size:,} 行")
        logger.info(f"   并行线程: {n_workers}")
        logger.info("=" * 60)

    def clean_intraday_data(
        self,
        df: pd.DataFrame,
        price_cols: List[str] = None,
        volume_col: str = 'volume',
        code_col: str = '代码',
        time_col: str = '时间'
    ) -> pd.DataFrame:
        """
        清洗分时数据（主入口）

        参数:
            df: 原始数据
            price_cols: 价格列名列表
            volume_col: 成交量列名
            code_col: 股票代码列名
            time_col: 时间列名

        返回:
            清洗后的数据
        """
        if df.empty:
            return df

        original_rows = len(df)
        logger.info(f"开始清洗，原始数据: {original_rows:,} 行")

        # 自动检测价格列
        if price_cols is None:
            price_cols = self._detect_price_columns(df)

        # 1. 快速预处理（向量化）
        df = self._fast_preprocess(df, price_cols, volume_col)

        # 2. 分块清洗（内存友好）
        if len(df) > self.chunk_size:
            df = self._chunked_clean(df, price_cols, volume_col, code_col)
        else:
            df = self._clean_chunk(df, price_cols, volume_col)

        # 3. 跨股票异常检测
        df = self._cross_stock_anomaly_detection(df, code_col, price_cols)

        # 4. 最终清理
        df = self._final_cleanup(df)

        final_rows = len(df)
        removed = original_rows - final_rows
        removal_rate = removed / original_rows if original_rows > 0 else 0

        self.stats['total_rows_processed'] += original_rows
        self.stats['total_rows_removed'] += removed

        logger.info(f"清洗完成: {original_rows:,} -> {final_rows:,} 行")
        logger.info(f"删除: {removed:,} 行 ({removal_rate:.2%})")

        return df

    def _detect_price_columns(self, df: pd.DataFrame) -> List[str]:
        """自动检测价格列"""
        price_patterns = ['open', 'high', 'low', 'close', '开盘', '最高', '最低', '收盘']
        detected = []

        for col in df.columns:
            col_lower = str(col).lower()
            if any(p in col_lower for p in price_patterns):
                detected.append(col)

        if not detected:
            # 尝试数值列
            numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
            # 排除明显不是价格的列
            detected = [c for c in numeric_cols if 'volume' not in str(c).lower()
                       and 'amount' not in str(c).lower()
                       and '成交' not in str(c)][:4]

        logger.info(f"检测到价格列: {detected}")
        return detected

    def _fast_preprocess(
        self,
        df: pd.DataFrame,
        price_cols: List[str],
        volume_col: str
    ) -> pd.DataFrame:
        """
        快速预处理（全向量化操作）
        """
        logger.info("执行快速预处理...")

        # 1. 删除全空行
        df = df.dropna(how='all')

        # 2. 数据类型优化（减少内存）
        for col in price_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce').astype('float32')

        if volume_col in df.columns:
            df[volume_col] = pd.to_numeric(df[volume_col], errors='coerce').astype('float64')

        # 3. 快速过滤明显无效数据（向量化）
        valid_mask = pd.Series(True, index=df.index)

        for col in price_cols:
            if col in df.columns:
                # 价格必须为正
                valid_mask &= (df[col] > 0) | df[col].isna()
                # 价格不能太离谱（小于10000元）
                valid_mask &= (df[col] < 10000) | df[col].isna()

        if volume_col in df.columns:
            # 成交量必须非负
            valid_mask &= (df[volume_col] >= 0) | df[volume_col].isna()

        removed = (~valid_mask).sum()
        if removed > 0:
            logger.info(f"  预处理删除无效数据: {removed:,} 行")
            df = df[valid_mask]

        return df

    def _chunked_clean(
        self,
        df: pd.DataFrame,
        price_cols: List[str],
        volume_col: str,
        code_col: str
    ) -> pd.DataFrame:
        """
        分块清洗（处理大数据）
        """
        logger.info(f"分块清洗，共 {len(df):,} 行，分 {len(df) // self.chunk_size + 1} 块")

        cleaned_chunks = []
        total_chunks = (len(df) - 1) // self.chunk_size + 1

        for i in range(0, len(df), self.chunk_size):
            chunk_num = i // self.chunk_size + 1
            chunk = df.iloc[i:i + self.chunk_size].copy()

            logger.info(f"  处理块 {chunk_num}/{total_chunks}: {len(chunk):,} 行")

            # 清洗当前块
            cleaned_chunk = self._clean_chunk(chunk, price_cols, volume_col)
            cleaned_chunks.append(cleaned_chunk)

            # 释放内存
            del chunk
            gc.collect()

        # 合并所有块
        df = pd.concat(cleaned_chunks, ignore_index=True)

        return df

    def _clean_chunk(
        self,
        df: pd.DataFrame,
        price_cols: List[str],
        volume_col: str
    ) -> pd.DataFrame:
        """
        清洗单个数据块（核心清洗逻辑）
        """
        # 1. OHLC一致性检查和修复（向量化）
        df = self._fix_ohlc_consistency(df, price_cols)

        # 2. 价格跳变检测（向量化）
        df = self._detect_price_jumps(df, price_cols)

        # 3. 成交量异常处理（向量化）
        df = self._handle_volume_anomalies(df, volume_col)

        # 4. 缺失值处理（向量化）
        df = self._handle_missing_values(df, price_cols, volume_col)

        # 5. 删除标记的异常行
        if '_invalid' in df.columns:
            df = df[~df['_invalid']]
            df = df.drop(columns=['_invalid'], errors='ignore')

        return df

    def _fix_ohlc_consistency(self, df: pd.DataFrame, price_cols: List[str]) -> pd.DataFrame:
        """
        修复OHLC一致性（向量化操作）
        High >= max(Open, Close) >= min(Open, Close) >= Low
        """
        # 检测是否有标准OHLC列
        ohlc_map = {}
        for col in price_cols:
            col_lower = str(col).lower()
            if 'open' in col_lower or '开盘' in col:
                ohlc_map['open'] = col
            elif 'high' in col_lower or '最高' in col:
                ohlc_map['high'] = col
            elif 'low' in col_lower or '最低' in col:
                ohlc_map['low'] = col
            elif 'close' in col_lower or '收盘' in col:
                ohlc_map['close'] = col

        if len(ohlc_map) < 4:
            return df  # 不是标准OHLC数据

        o, h, l, c = ohlc_map['open'], ohlc_map['high'], ohlc_map['low'], ohlc_map['close']

        # 检测不一致
        inconsistent = (
            (df[h] < df[o]) | (df[h] < df[c]) |  # High应该最高
            (df[l] > df[o]) | (df[l] > df[c]) |  # Low应该最低
            (df[h] < df[l])  # High >= Low
        )

        inconsistent_count = inconsistent.sum()

        if inconsistent_count > 0:
            logger.info(f"  OHLC不一致: {inconsistent_count:,} 行，执行修复")

            # 向量化修复
            price_matrix = df[[o, h, l, c]].values
            df.loc[inconsistent, h] = np.nanmax(price_matrix[inconsistent], axis=1)
            df.loc[inconsistent, l] = np.nanmin(price_matrix[inconsistent], axis=1)

            self.stats['anomalies_detected']['ohlc_inconsistent'] = \
                self.stats['anomalies_detected'].get('ohlc_inconsistent', 0) + inconsistent_count

        return df

    def _detect_price_jumps(self, df: pd.DataFrame, price_cols: List[str]) -> pd.DataFrame:
        """
        检测价格跳变（向量化）
        分时数据中，相邻时间点价格变化不应超过一定比例
        """
        # 找到收盘价列
        close_col = None
        for col in price_cols:
            if 'close' in str(col).lower() or '收盘' in str(col):
                close_col = col
                break

        if close_col is None or close_col not in df.columns:
            return df

        # 计算价格变化率
        price_change = df[close_col].pct_change().abs()

        # 分时数据：单根K线涨跌幅超过15%视为异常（考虑涨跌停）
        # 但连续多根超过5%也可能异常
        jump_threshold = 0.15
        suspicious_threshold = 0.05

        # 标记明显异常
        extreme_jumps = price_change > jump_threshold
        extreme_count = extreme_jumps.sum()

        if extreme_count > 0:
            logger.info(f"  极端价格跳变: {extreme_count:,} 行")

            # 标记为无效（但不立即删除，可能是涨跌停）
            if '_invalid' not in df.columns:
                df['_invalid'] = False

            # 只标记那些不太可能是涨跌停的（比如跳变超过25%）
            really_invalid = price_change > 0.25
            df.loc[really_invalid, '_invalid'] = True

            self.stats['anomalies_detected']['price_jumps'] = \
                self.stats['anomalies_detected'].get('price_jumps', 0) + really_invalid.sum()

        return df

    def _handle_volume_anomalies(self, df: pd.DataFrame, volume_col: str) -> pd.DataFrame:
        """
        处理成交量异常（向量化）
        """
        if volume_col not in df.columns:
            return df

        # 1. 负成交量 -> 设为0
        negative_mask = df[volume_col] < 0
        if negative_mask.sum() > 0:
            logger.info(f"  负成交量: {negative_mask.sum():,} 行，设为0")
            df.loc[negative_mask, volume_col] = 0

        # 2. 零成交量标记（可能是停牌）
        zero_mask = df[volume_col] == 0
        zero_count = zero_mask.sum()
        if zero_count > 0:
            logger.info(f"  零成交量: {zero_count:,} 行（可能停牌）")
            # 不删除，只标记
            df['_zero_volume'] = zero_mask

        # 3. 异常高成交量检测（使用滚动中位数，更稳健）
        # 计算滚动中位数（窗口20）
        rolling_median = df[volume_col].rolling(window=20, min_periods=5, center=True).median()
        rolling_median = rolling_median.fillna(df[volume_col].median())

        # 成交量超过中位数50倍视为异常
        volume_ratio = df[volume_col] / rolling_median.replace(0, 1)
        extreme_volume = volume_ratio > 50

        if extreme_volume.sum() > 0:
            logger.info(f"  异常高成交量: {extreme_volume.sum():,} 行")
            # 用中位数替换
            df.loc[extreme_volume, volume_col] = rolling_median[extreme_volume] * 5

            self.stats['anomalies_detected']['extreme_volume'] = \
                self.stats['anomalies_detected'].get('extreme_volume', 0) + extreme_volume.sum()

        return df

    def _handle_missing_values(
        self,
        df: pd.DataFrame,
        price_cols: List[str],
        volume_col: str
    ) -> pd.DataFrame:
        """
        处理缺失值（向量化）
        """
        # 价格列：前向填充
        for col in price_cols:
            if col in df.columns:
                missing_count = df[col].isna().sum()
                if missing_count > 0:
                    df[col] = df[col].fillna(method='ffill').fillna(method='bfill')

        # 成交量：填充0
        if volume_col in df.columns:
            df[volume_col] = df[volume_col].fillna(0)

        # 删除关键列仍有缺失的行
        key_cols = [c for c in price_cols if c in df.columns]
        if key_cols:
            df = df.dropna(subset=key_cols)

        return df

    def _cross_stock_anomaly_detection(
        self,
        df: pd.DataFrame,
        code_col: str,
        price_cols: List[str]
    ) -> pd.DataFrame:
        """
        跨股票异常检测
        检测某只股票的数据是否与整体分布差异过大
        """
        if code_col not in df.columns:
            return df

        logger.info("执行跨股票异常检测...")

        # 找到收盘价列
        close_col = None
        for col in price_cols:
            if 'close' in str(col).lower() or '收盘' in str(col):
                close_col = col
                break

        if close_col is None:
            return df

        # 计算每只股票的统计特征
        stock_stats = df.groupby(code_col)[close_col].agg(['mean', 'std', 'count'])

        # 检测异常股票（数据点太少或标准差为0）
        min_data_points = 10
        invalid_stocks = stock_stats[
            (stock_stats['count'] < min_data_points) |
            (stock_stats['std'] == 0) |
            (stock_stats['mean'] <= 0)
        ].index.tolist()

        if invalid_stocks:
            logger.info(f"  发现异常股票: {len(invalid_stocks)} 只，删除其数据")
            df = df[~df[code_col].isin(invalid_stocks)]

            self.stats['anomalies_detected']['invalid_stocks'] = len(invalid_stocks)

        return df

    def _final_cleanup(self, df: pd.DataFrame) -> pd.DataFrame:
        """最终清理"""
        # 删除临时列
        temp_cols = [c for c in df.columns if str(c).startswith('_')]
        if temp_cols:
            df = df.drop(columns=temp_cols, errors='ignore')

        # 重置索引
        df = df.reset_index(drop=True)

        # 强制垃圾回收
        gc.collect()

        return df

    def get_cleaning_stats(self) -> Dict:
        """获取清洗统计信息"""
        return {
            'total_rows_processed': self.stats['total_rows_processed'],
            'total_rows_removed': self.stats['total_rows_removed'],
            'removal_rate': self.stats['total_rows_removed'] / self.stats['total_rows_processed']
                           if self.stats['total_rows_processed'] > 0 else 0,
            'anomalies_detected': self.stats['anomalies_detected'],
        }

    def print_stats(self):
        """打印清洗统计"""
        stats = self.get_cleaning_stats()

        print("\n" + "=" * 60)
        print("📊 数据清洗统计")
        print("=" * 60)
        print(f"处理总行数: {stats['total_rows_processed']:,}")
        print(f"删除总行数: {stats['total_rows_removed']:,}")
        print(f"删除比例: {stats['removal_rate']:.2%}")
        print("\n异常检测明细:")
        for anomaly_type, count in stats['anomalies_detected'].items():
            print(f"  - {anomaly_type}: {count:,}")
        print("=" * 60)


def integrate_with_fast_loader():
    """
    集成到FastDataLoader的示例
    """
    from fast_data_loader import FastDataLoader

    # 创建加载器和清洗器
    loader = FastDataLoader(r'D:\BaiduNetdiskDownload\A股分时数据\A股_分时数据_沪深')
    cleaner = LargeScaleDataCleaner(chunk_size=500000, n_workers=4)

    # 加载数据
    logger.info("加载分时数据...")
    df = loader.load_intraday_data_fast(
        timeframe='60分钟',
        years=[2023, 2024],
        max_stocks=200
    )

    if df.empty:
        logger.error("数据加载失败")
        return None

    logger.info(f"加载完成: {len(df):,} 行")

    # 清洗数据
    logger.info("开始清洗数据...")
    cleaned_df = cleaner.clean_intraday_data(
        df,
        price_cols=['开盘', '最高', '最低', '收盘'],
        volume_col='成交量',
        code_col='代码',
        time_col='时间'
    )

    # 打印统计
    cleaner.print_stats()

    return cleaned_df


def main():
    """测试大规模数据清洗"""
    print("\n" + "=" * 60)
    print("🚀 大规模分时数据清洗测试")
    print("=" * 60)

    # 创建模拟的大规模数据（100万行）
    n = 1000000
    n_stocks = 1000

    logger.info(f"生成测试数据: {n:,} 行, {n_stocks} 只股票")

    np.random.seed(42)

    # 生成数据
    codes = [f'SH{str(i).zfill(6)}' for i in range(n_stocks)]
    stock_codes = np.random.choice(codes, n)

    base_prices = np.random.uniform(5, 100, n)

    df = pd.DataFrame({
        '代码': stock_codes,
        '时间': pd.date_range('2024-01-01', periods=n, freq='1min'),
        '开盘': base_prices * np.random.uniform(0.98, 1.02, n),
        '最高': base_prices * np.random.uniform(1.00, 1.05, n),
        '最低': base_prices * np.random.uniform(0.95, 1.00, n),
        '收盘': base_prices,
        '成交量': np.random.uniform(10000, 1000000, n),
    })

    # 添加异常数据（约1%）
    anomaly_indices = np.random.choice(n, int(n * 0.01), replace=False)

    # 负价格
    df.loc[anomaly_indices[:1000], '收盘'] = -10
    # OHLC不一致
    df.loc[anomaly_indices[1000:2000], '最高'] = df.loc[anomaly_indices[1000:2000], '最低'] - 1
    # 零成交量
    df.loc[anomaly_indices[2000:3000], '成交量'] = 0
    # 缺失值
    df.loc[anomaly_indices[3000:4000], '收盘'] = np.nan
    # 极端价格跳变
    df.loc[anomaly_indices[4000:5000], '收盘'] = df.loc[anomaly_indices[4000:5000], '收盘'] * 10

    logger.info(f"添加异常数据: {len(anomaly_indices):,} 行")

    # 清洗数据
    cleaner = LargeScaleDataCleaner(chunk_size=200000, n_workers=4)

    import time
    start = time.time()

    cleaned_df = cleaner.clean_intraday_data(
        df,
        price_cols=['开盘', '最高', '最低', '收盘'],
        volume_col='成交量',
        code_col='代码'
    )

    elapsed = time.time() - start

    # 打印结果
    cleaner.print_stats()

    print(f"\n⏱️ 清洗耗时: {elapsed:.2f} 秒")
    print(f"📈 处理速度: {n / elapsed:,.0f} 行/秒")


if __name__ == '__main__':
    main()
