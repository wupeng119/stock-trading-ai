"""
股票数据清洗模块
功能：
1. 缺失值处理
2. 异常值检测和处理
3. 重复数据删除
4. 数据格式标准化
5. 价格异常检测（涨跌停、停牌等）
6. 成交量异常检测
7. 数据完整性检查
"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
import logging
from typing import Dict, List, Optional, Tuple
import warnings
warnings.filterwarnings('ignore')

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class StockDataCleaner:
    """股票数据清洗器"""

    def __init__(self, config: Optional[Dict] = None):
        """
        初始化数据清洗器

        参数:
            config: 清洗配置
        """
        self.config = config or self._default_config()
        self.cleaning_report = {}

        logger.info("=" * 60)
        logger.info("📊 股票数据清洗模块初始化")
        logger.info("=" * 60)

    def _default_config(self) -> Dict:
        """默认清洗配置"""
        return {
            # 缺失值处理
            'missing_value': {
                'method': 'ffill',  # ffill, bfill, interpolate, drop
                'max_consecutive_missing': 5,  # 最大连续缺失数
                'drop_threshold': 0.3,  # 缺失比例超过此值则删除该列
            },
            # 异常值检测
            'outlier': {
                'method': 'iqr',  # iqr, zscore, percentile
                'iqr_multiplier': 3.0,  # IQR倍数
                'zscore_threshold': 3.0,  # Z-score阈值
                'percentile_range': (0.01, 0.99),  # 百分位范围
            },
            # 价格异常
            'price': {
                'max_daily_change': 0.20,  # 最大日涨跌幅（20%，考虑涨跌停）
                'min_price': 0.01,  # 最低价格
                'max_price': 10000,  # 最高价格
                'check_ohlc_consistency': True,  # 检查OHLC一致性
            },
            # 成交量异常
            'volume': {
                'min_volume': 0,  # 最小成交量
                'max_volume_ratio': 100,  # 最大成交量倍数（相对均值）
                'zero_volume_action': 'flag',  # flag, drop, interpolate
            },
            # 数据完整性
            'integrity': {
                'required_columns': ['open', 'high', 'low', 'close', 'volume'],
                'min_data_points': 10,  # 最少数据点数
                'check_date_continuity': True,  # 检查日期连续性
            },
        }

    def clean(self, df: pd.DataFrame, stock_code: str = '') -> Tuple[pd.DataFrame, Dict]:
        """
        执行完整的数据清洗流程

        参数:
            df: 原始数据
            stock_code: 股票代码（用于日志）

        返回:
            (清洗后的数据, 清洗报告)
        """
        if df.empty:
            logger.warning(f"[{stock_code}] 输入数据为空")
            return df, {'status': 'empty'}

        original_rows = len(df)
        report = {
            'stock_code': stock_code,
            'original_rows': original_rows,
            'steps': [],
        }

        logger.info(f"[{stock_code}] 开始清洗，原始数据: {original_rows} 行")

        # 1. 标准化列名
        df, step_report = self._standardize_columns(df)
        report['steps'].append(step_report)

        # 2. 删除重复数据
        df, step_report = self._remove_duplicates(df)
        report['steps'].append(step_report)

        # 3. 处理缺失值
        df, step_report = self._handle_missing_values(df)
        report['steps'].append(step_report)

        # 4. 检测和处理价格异常
        df, step_report = self._handle_price_anomalies(df)
        report['steps'].append(step_report)

        # 5. 检测和处理成交量异常
        df, step_report = self._handle_volume_anomalies(df)
        report['steps'].append(step_report)

        # 6. 检测和处理异常值
        df, step_report = self._handle_outliers(df)
        report['steps'].append(step_report)

        # 7. 数据完整性检查
        df, step_report = self._check_data_integrity(df)
        report['steps'].append(step_report)

        # 8. 最终清理
        df, step_report = self._final_cleanup(df)
        report['steps'].append(step_report)

        # 汇总报告
        final_rows = len(df)
        report['final_rows'] = final_rows
        report['rows_removed'] = original_rows - final_rows
        report['removal_rate'] = (original_rows - final_rows) / original_rows if original_rows > 0 else 0

        logger.info(f"[{stock_code}] 清洗完成: {original_rows} -> {final_rows} 行 "
                   f"(删除 {report['rows_removed']} 行, {report['removal_rate']:.1%})")

        return df, report

    def _standardize_columns(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
        """标准化列名"""
        report = {'step': 'standardize_columns', 'changes': []}

        # 列名映射
        column_mapping = {
            # 中文列名
            '开盘': 'open', '开盘价': 'open',
            '最高': 'high', '最高价': 'high',
            '最低': 'low', '最低价': 'low',
            '收盘': 'close', '收盘价': 'close',
            '成交量': 'volume', '成交额': 'amount',
            '换手率': 'turnover', '涨跌幅': 'change_pct',
            '日期': 'date', '时间': 'time',
            '代码': 'code', '股票代码': 'code',
            '名称': 'name', '股票名称': 'name',
            # 英文变体
            'Open': 'open', 'High': 'high', 'Low': 'low',
            'Close': 'close', 'Volume': 'volume', 'Amount': 'amount',
        }

        # 重命名列
        renamed =
        for old_name, new_name in column_mapping.items():
            if old_name in df.columns and new_name not in df.columns:
                df = df.rename(columns={old_name: new_name})
                renamed[old_name] = new_name

        if renamed:
            report['changes'].append(f"重命名列: {renamed}")

        # 转换为小写
        df.columns = df.columns.str.lower()

        report['status'] = 'success'
        return df, report

    def _remove_duplicates(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
        """删除重复数据"""
        report = {'step': 'remove_duplicates'}

        original_rows = len(df)

        # 根据日期/时间和代码去重
        subset_cols = []
        if 'date' in df.columns:
            subset_cols.append('date')
        if 'time' in df.columns:
            subset_cols.append('time')
        if 'code' in df.columns:
            subset_cols.append('code')
        if '代码' in df.columns:
            subset_cols.append('代码')

        if subset_cols:
            df = df.drop_duplicates(subset=subset_cols, keep='last')
        else:
            df = df.drop_duplicates(keep='last')

        duplicates_removed = original_rows - len(df)
        report['duplicates_removed'] = duplicates_removed
        report['status'] = 'success'

        if duplicates_removed > 0:
            logger.info(f"  删除重复数据: {duplicates_removed} 行")

        return df, report

    def _handle_missing_values(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
        """处理缺失值"""
        report = {'step': 'handle_missing_values', 'details': {}}

        config = self.config['missing_value']

        # 统计缺失值
        missing_stats = df.isnull().sum()
        missing_cols = missing_stats[missing_stats > 0]

        if len(missing_cols) == 0:
            report['status'] = 'no_missing'
            return df, report

        report['missing_before'] = missing_cols.to_dict()

        # 处理每列缺失值
        for col in missing_cols.index:
            missing_ratio = missing_cols[col] / len(df)

            # 如果缺失比例过高，标记该列
            if missing_ratio > config['drop_threshold']:
                report['details'][col] = f'高缺失率 ({missing_ratio:.1%})'
                continue

            # 根据配置方法处理
            if config['method'] == 'ffill':
                df[col] = df[col].fillna(method='ffill').fillna(method='bfill')
            elif config['method'] == 'bfill':
                df[col] = df[col].fillna(method='bfill').fillna(method='ffill')
            elif config['method'] == 'interpolate':
                if df[col].dtype in ['float64', 'float32', 'int64', 'int32']:
                    df[col] = df[col].interpolate(method='linear').fillna(method='ffill').fillna(method='bfill')
            elif config['method'] == 'drop':
                df = df.dropna(subset=[col])

        # 删除仍有缺失值的行（针对关键列）
        key_cols = ['open', 'high', 'low', 'close']
        existing_key_cols = [c for c in key_cols if c in df.columns]
        if existing_key_cols:
            df = df.dropna(subset=existing_key_cols)

        report['missing_after'] = df.isnull().sum().sum()
        report['status'] = 'success'

        logger.info(f"  处理缺失值: {sum(missing_cols)} -> {report['missing_after']}")

        return df, report

    def _handle_price_anomalies(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
        """处理价格异常"""
        report = {'step': 'handle_price_anomalies', 'anomalies': []}

        config = self.config['price']
        rows_before = len(df)

        # 检查必要列是否存在
        price_cols = ['open', 'high', 'low', 'close']
        existing_cols = [c for c in price_cols if c in df.columns]

        if not existing_cols:
            report['status'] = 'no_price_columns'
            return df, report

        # 1. 检查价格范围
        for col in existing_cols:
            # 过滤负价格和极端价格
            invalid_mask = (df[col] < config['min_price']) | (df[col] > config['max_price'])
            invalid_count = invalid_mask.sum()

            if invalid_count > 0:
                report['anomalies'].append(f"{col}: {invalid_count} 个无效价格")
                df.loc[invalid_mask, col] = np.nan

        # 2. 检查OHLC一致性 (High >= Low, High >= Open/Close, Low <= Open/Close)
        if config['check_ohlc_consistency'] and all(c in df.columns for c in price_cols):
            # High应该是最高的
            invalid_high = (df['high'] < df['open']) | (df['high'] < df['close']) | (df['high'] < df['low'])
            # Low应该是最低的
            invalid_low = (df['low'] > df['open']) | (df['low'] > df['close']) | (df['low'] > df['high'])

            ohlc_invalid = invalid_high | invalid_low
            invalid_count = ohlc_invalid.sum()

            if invalid_count > 0:
                report['anomalies'].append(f"OHLC不一致: {invalid_count} 行")
                # 修复：重新计算high和low
                df.loc[ohlc_invalid, 'high'] = df.loc[ohlc_invalid, ['open', 'high', 'low', 'close']].max(axis=1)
                df.loc[ohlc_invalid, 'low'] = df.loc[ohlc_invalid, ['open', 'high', 'low', 'close']].min(axis=1)

        # 3. 检查涨跌幅异常
        if 'close' in df.columns and len(df) > 1:
            df['_prev_close'] = df['close'].shift(1)
            df['_change_pct'] = (df['close'] - df['_prev_close']) / df['_prev_close']

            # 涨跌幅超过限制（考虑ST股票5%，普通股票10%，新股等20%）
            extreme_change = df['_change_pct'].abs() > config['max_daily_change']
            extreme_count = extreme_change.sum()

            if extreme_count > 0:
                report['anomalies'].append(f"极端涨跌幅: {extreme_count} 行")
                # 标记但不删除（可能是涨跌停）
                df['_extreme_change'] = extreme_change

            # 清理临时列
            df = df.drop(columns=['_prev_close', '_change_pct'], errors='ignore')

        # 删除价格为NaN的行
        df = df.dropna(subset=[c for c in existing_cols if c in df.columns])

        rows_after = len(df)
        report['rows_removed'] = rows_before - rows_after
        report['status'] = 'success'

        if report['anomalies']:
            logger.info(f"  价格异常: {', '.join(report['anomalies'])}")

        return df, report

    def _handle_volume_anomalies(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
        """处理成交量异常"""
        report = {'step': 'handle_volume_anomalies', 'anomalies': []}

        config = self.config['volume']

        if 'volume' not in df.columns:
            report['status'] = 'no_volume_column'
            return df, report

        # 1. 检查负成交量
        negative_volume = df['volume'] < 0
        if negative_volume.sum() > 0:
            report['anomalies'].append(f"负成交量: {negative_volume.sum()} 行")
            df.loc[negative_volume, 'volume'] = 0

        # 2. 检查零成交量
        zero_volume = df['volume'] == 0
        zero_count = zero_volume.sum()

        if zero_count > 0:
            report['anomalies'].append(f"零成交量: {zero_count} 行")

            if config['zero_volume_action'] == 'flag':
                df['_zero_volume'] = zero_volume
            elif config['zero_volume_action'] == 'drop':
                df = df[~zero_volume]
            elif config['zero_volume_action'] == 'interpolate':
                df.loc[zero_volume, 'volume'] = np.nan
                df['volume'] = df['volume'].interpolate(method='linear').fillna(0)

        # 3. 检查异常高成交量
        if len(df) > 20:
            volume_mean = df['volume'].rolling(window=20, min_periods=5).mean()
            volume_ratio = df['volume'] / volume_mean.replace(0, np.nan)

            extreme_volume = volume_ratio > config['max_volume_ratio']
            extreme_count = extreme_volume.sum()

            if extreme_count > 0:
                report['anomalies'].append(f"异常高成交量: {extreme_count} 行")
                df['_extreme_volume'] = extreme_volume

        report['status'] = 'success'

        if report['anomalies']:
            logger.info(f"  成交量异常: {', '.join(report['anomalies'])}")

        return df, report

    def _handle_outliers(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
        """处理异常值"""
        report = {'step': 'handle_outliers', 'details': {}}

        config = self.config['outlier']

        # 数值列
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        # 排除标记列
        numeric_cols = [c for c in numeric_cols if not c.startswith('_')]

        for col in numeric_cols:
            if col in ['volume', 'amount']:  # 成交量单独处理
                continue

            outliers_count = 0

            if config['method'] == 'iqr':
                Q1 = df[col].quantile(0.25)
                Q3 = df[col].quantile(0.75)
                IQR = Q3 - Q1
                lower_bound = Q1 - config['iqr_multiplier'] * IQR
                upper_bound = Q3 + config['iqr_multiplier'] * IQR

                outliers = (df[col] < lower_bound) | (df[col] > upper_bound)
                outliers_count = outliers.sum()

                if outliers_count > 0:
                    # 用边界值替换异常值
                    df.loc[df[col] < lower_bound, col] = lower_bound
                    df.loc[df[col] > upper_bound, col] = upper_bound

            elif config['method'] == 'zscore':
                mean = df[col].mean()
                std = df[col].std()

                if std > 0:
                    zscore = (df[col] - mean) / std
                    outliers = zscore.abs() > config['zscore_threshold']
                    outliers_count = outliers.sum()

                    if outliers_count > 0:
                        df.loc[outliers, col] = np.nan
                        df[col] = df[col].fillna(method='ffill').fillna(method='bfill')

            elif config['method'] == 'percentile':
                lower_pct, upper_pct = config['percentile_range']
                lower_bound = df[col].quantile(lower_pct)
                upper_bound = df[col].quantile(upper_pct)

                outliers = (df[col] < lower_bound) | (df[col] > upper_bound)
                outliers_count = outliers.sum()

                if outliers_count > 0:
                    df.loc[df[col] < lower_bound, col] = lower_bound
                    df.loc[df[col] > upper_bound, col] = upper_bound

            if outliers_count > 0:
                report['details'][col] = outliers_count

        report['status'] = 'success'
        report['total_outliers'] = sum(report['details'].values())

        if report['total_outliers'] > 0:
            logger.info(f"  异常值处理: {report['total_outliers']} 个")

        return df, report

    def _check_data_integrity(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
        """检查数据完整性"""
        report = {'step': 'check_data_integrity', 'issues': []}

        config = self.config['integrity']

        # 1. 检查必要列
        missing_cols = [c for c in config['required_columns'] if c not in df.columns]
        if missing_cols:
            report['issues'].append(f"缺少必要列: {missing_cols}")

        # 2. 检查最少数据点
        if len(df) < config['min_data_points']:
            report['issues'].append(f"数据点不足: {len(df)} < {config['min_data_points']}")

        # 3. 检查日期连续性
        if config['check_date_continuity'] and 'date' in df.columns:
            try:
                df['date'] = pd.to_datetime(df['date'])
                df = df.sort_values('date')

                # 检查是否有大的日期间隔（超过7天，排除周末和节假日）
                date_diff = df['date'].diff().dt.days
                large_gaps = date_diff[date_diff > 7]

                if len(large_gaps) > 0:
                    report['issues'].append(f"日期间隔过大: {len(large_gaps)} 处")
            except Exception as e:
                report['issues'].append(f"日期解析错误: {e}")

        report['status'] = 'success' if not report['issues'] else 'has_issues'

        if report['issues']:
            logger.info(f"  完整性问题: {', '.join(report['issues'])}")

        return df, report

    def _final_cleanup(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
        """最终清理"""
        report = {'step': 'final_cleanup'}

        # 删除临时标记列
        temp_cols = [c for c in df.columns if c.startswith('_')]
        if temp_cols:
            df = df.drop(columns=temp_cols)
            report['removed_temp_cols'] = temp_cols

        # 重置索引
        df = df.reset_index(drop=True)

        # 排序（如果有日期列）
        if 'date' in df.columns:
            df = df.sort_values('date').reset_index(drop=True)

        report['status'] = 'success'
        report['final_columns'] = list(df.columns)

        return df, report

    def clean_batch(self, data_dict: Dict[str, pd.DataFrame]) -> Tuple[Dict[str, pd.DataFrame], Dict]:
        """
        批量清洗多只股票数据

        参数:
            data_dict: {股票代码: DataFrame} 字典

        返回:
            (清洗后的数据字典, 汇总报告)
        """
        logger.info("=" * 60)
        logger.info(f"📊 批量清洗 {len(data_dict)} 只股票数据")
        logger.info("=" * 60)

        cleaned_data = {}
        all_reports = {}
        total_original = 0
        total_final = 0

        for stock_code, df in data_dict.items():
            cleaned_df, report = self.clean(df, stock_code)

            if not cleaned_df.empty:
                cleaned_data[stock_code] = cleaned_df

            all_reports[stock_code] = report
            total_original += report.get('original_rows', 0)
            total_final += report.get('final_rows', 0)

        summary = {
            'total_stocks': len(data_dict),
            'cleaned_stocks': len(cleaned_data),
            'total_original_rows': total_original,
            'total_final_rows': total_final,
            'total_removed': total_original - total_final,
            'removal_rate': (total_original - total_final) / total_original if total_original > 0 else 0,
        }

        logger.info("=" * 60)
        logger.info(f"✅ 批量清洗完成")
        logger.info(f"  股票数: {summary['total_stocks']} -> {summary['cleaned_stocks']}")
        logger.info(f"  数据行: {summary['total_original_rows']:,} -> {summary['total_final_rows']:,}")
        logger.info(f"  删除率: {summary['removal_rate']:.1%}")
        logger.info("=" * 60)

        return cleaned_data, {'summary': summary, 'details': all_reports}

    def generate_cleaning_report(self, report: Dict) -> str:
        """
        生成清洗报告文本

        参数:
            report: 清洗报告字典

        返回:
            报告文本
        """
        lines = []
        lines.append("=" * 60)
        lines.append("📊 数据清洗报告")
        lines.append("=" * 60)

        if 'summary' in report:
            summary = report['summary']
            lines.append(f"\n【汇总统计】")
            lines.append(f"  处理股票数: {summary['total_stocks']}")
            lines.append(f"  有效股票数: {summary['cleaned_stocks']}")
            lines.append(f"  原始数据行: {summary['total_original_rows']:,}")
            lines.append(f"  清洗后数据行: {summary['total_final_rows']:,}")
            lines.append(f"  删除数据行: {summary['total_removed']:,}")
            lines.append(f"  删除比例: {summary['removal_rate']:.1%}")

        lines.append("\n" + "=" * 60)

        return "\n".join(lines)


def main():
    """测试数据清洗模块"""
    print("\n" + "=" * 60)
    print("📊 股票数据清洗模块测试")
    print("=" * 60)

    # 创建测试数据
    np.random.seed(42)
    n = 100

    test_data = pd.DataFrame({
        'date': pd.date_range('2024-01-01', periods=n, freq='D'),
        'open': np.random.uniform(10, 20, n),
        'high': np.random.uniform(15, 25, n),
        'low': np.random.uniform(5, 15, n),
        'close': np.random.uniform(10, 20, n),
        'volume': np.random.uniform(1000000, 10000000, n),
    })

    # 添加一些异常数据
    test_data.loc[5, 'close'] = -10  # 负价格
    test_data.loc[10, 'volume'] = 0  # 零成交量
    test_data.loc[15, 'high'] = 5  # OHLC不一致
    test_data.loc[20, 'open'] = np.nan  # 缺失值
    test_data.loc[25, 'close'] = 1000  # 异常高价格

    print(f"\n原始数据: {len(test_data)} 行")
    print(f"异常数据点: 5个")

    # 清洗数据
    cleaner = StockDataCleaner()
    cleaned_data, report = cleaner.clean(test_data, 'TEST001')

    print(f"\n清洗后数据: {len(cleaned_data)} 行")
    print(f"\n清洗报告:")
    print(cleaner.generate_cleaning_report({'summary': {
        'total_stocks': 1,
        'cleaned_stocks': 1,
        'total_original_rows': report['original_rows'],
        'total_final_rows': report['final_rows'],
        'total_removed': report['rows_removed'],
        'removal_rate': report['removal_rate'],
    }}))


if __name__ == '__main__':
    main()
