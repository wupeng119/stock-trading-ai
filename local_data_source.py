"""
本地数据源接入模块
接入 D:\BaiduNetdiskDownload 下的A股分时数据和金融数据
"""

import os
import sys
import pandas as pd
import numpy as np
from pathlib import Path
import zipfile
import logging
from datetime import datetime
from typing import Optional, List, Dict
import warnings
warnings.filterwarnings('ignore')

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class LocalDataSource:
    """本地数据源管理器"""

    def __init__(self):
        # 数据源路径
        self.minute_data_path = Path("D:/BaiduNetdiskDownload/A股分时数据")
        self.finance_data_path = Path("D:/BaiduNetdiskDownload/金融数据")

        # 子目录
        self.hs_minute_path = self.minute_data_path / "A股_分时数据_沪深"
        self.stock_data_path = self.finance_data_path / "A股全股票交易数据"
        self.indicator_path = self.finance_data_path / "股票指标"

        # 列名映射 (中文 -> 英文)
        self.column_mapping = {
            '时间': 'datetime',
            '代码': 'code',
            '名称': 'name',
            '开盘价': 'open',
            '收盘价': 'close',
            '最高价': 'high',
            '最低价': 'low',
            '成交量': 'volume',
            '成交额': 'amount',
            '涨幅': 'change_pct',
            '振幅': 'amplitude'
        }

        logger.info("LocalDataSource initialized")
        logger.info(f"  Minute data: {self.minute_data_path}")
        logger.info(f"  Finance data: {self.finance_data_path}")

    def get_available_periods(self) -> List[str]:
        """获取可用的时间周期"""
        periods = []
        if self.hs_minute_path.exists():
            for d in self.hs_minute_path.iterdir():
                if d.is_dir() and '按年汇总' in d.name:
                    period = d.name.split('_')[0]
                    periods.append(period)
        return sorted(set(periods))

    def get_available_years(self, period: str = '60分钟') -> List[int]:
        """获取可用的年份"""
        years = []
        period_path = self.hs_minute_path / f"{period}_按年汇总"
        if period_path.exists():
            for f in period_path.glob('*.zip'):
                try:
                    year = int(f.stem.split('_')[0])
                    years.append(year)
                except:
                    continue
        return sorted(years)

    def load_minute_data(self,
                         stock_code: str,
                         period: str = '60分钟',
                         year: int = 2024) -> Optional[pd.DataFrame]:
        """
        加载分时数据

        参数:
            stock_code: 股票代码 (如 sh600000, 600000)
            period: 时间周期 (1分钟, 5分钟, 15分钟, 30分钟, 60分钟)
            year: 年份

        返回:
            DataFrame
        """
        # 标准化股票代码
        if not stock_code.startswith(('sh', 'sz')):
            if stock_code.startswith('6'):
                stock_code = f'sh{stock_code}'
            else:
                stock_code = f'sz{stock_code}'

        # 构建文件路径
        period_map = {
            '1分钟': '1min', '5分钟': '5min', '15分钟': '15min',
            '30分钟': '30min', '60分钟': '60min'
        }
        period_suffix = period_map.get(period, '60min')

        zip_path = self.hs_minute_path / f"{period}_按年汇总" / f"{year}_{period_suffix}.zip"

        if not zip_path.exists():
            logger.warning(f"File not found: {zip_path}")
            return None

        # 从ZIP中读取
        csv_name = f"{stock_code}_{year}.csv"

        try:
            with zipfile.ZipFile(zip_path, 'r') as z:
                if csv_name not in z.namelist():
                    logger.warning(f"{csv_name} not in {zip_path.name}")
                    return None

                with z.open(csv_name) as f:
                    df = pd.read_csv(f, encoding='utf-8')
                    df = self._standardize_columns(df)
                    return df
        except Exception as e:
            logger.error(f"Error loading {csv_name}: {e}")
            return None

    def load_minute_data_batch(self,
                               stock_codes: List[str],
                               period: str = '60分钟',
                               years: List[int] = None) -> pd.DataFrame:
        """
        批量加载分时数据

        参数:
            stock_codes: 股票代码列表
            period: 时间周期
            years: 年份列表

        返回:
            合并后的DataFrame
        """
        if years is None:
            years = [2023, 2024]

        all_data = []

        for year in years:
            period_map = {'1分钟': '1min', '5分钟': '5min', '15分钟': '15min',
                         '30分钟': '30min', '60分钟': '60min'}
            period_suffix = period_map.get(period, '60min')
            zip_path = self.hs_minute_path / f"{period}_按年汇总" / f"{year}_{period_suffix}.zip"

            if not zip_path.exists():
                continue

            try:
                with zipfile.ZipFile(zip_path, 'r') as z:
                    for code in stock_codes:
                        # 标准化代码
                        if not code.startswith(('sh', 'sz')):
                            if code.startswith('6'):
                                code = f'sh{code}'
                            else:
                                code = f'sz{code}'

                        csv_name = f"{code}_{year}.csv"
                        if csv_name in z.namelist():
                            with z.open(csv_name) as f:
                                df = pd.read_csv(f, encoding='utf-8')
                                df = self._standardize_columns(df)
                                all_data.append(df)
            except Exception as e:
                logger.error(f"Error loading {zip_path}: {e}")
                continue

        if not all_data:
            return pd.DataFrame()

        return pd.concat(all_data, ignore_index=True)

    def load_stock_indicators(self, date: str = None) -> Optional[pd.DataFrame]:
        """
        加载股票指标数据

        参数:
            date: 日期 (格式: YYYYMMDD)，默认最新

        返回:
            DataFrame
        """
        if date is None:
            # 获取最新文件
            files = list(self.indicator_path.glob('股票指标数据_*.xlsx'))
            if not files:
                return None
            latest = max(files, key=lambda x: x.stem)
        else:
            latest = self.indicator_path / f"股票指标数据_{date}.xlsx"

        if not latest.exists():
            logger.warning(f"Indicator file not found: {latest}")
            return None

        try:
            df = pd.read_excel(latest)
            return df
        except Exception as e:
            logger.error(f"Error loading indicators: {e}")
            return None

    def load_daily_market_data(self, year: int = 2025) -> Optional[pd.DataFrame]:
        """
        加载每日大盘金融数据

        参数:
            year: 年份

        返回:
            DataFrame
        """
        if year >= 2025:
            file_path = self.finance_data_path / f"每日大盘金融数据-{year}.xlsx"
        else:
            file_path = self.finance_data_path / "每日大盘金融数据.xlsx"

        if not file_path.exists():
            logger.warning(f"Market data file not found: {file_path}")
            return None

        try:
            df = pd.read_excel(file_path)
            return df
        except Exception as e:
            logger.error(f"Error loading market data: {e}")
            return None

    def _standardize_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """标准化列名"""
        # 重命名列
        rename_dict = {}
        for col in df.columns:
            for cn, en in self.column_mapping.items():
                if cn in col:
                    rename_dict[col] = en
                    break

        if rename_dict:
            df = df.rename(columns=rename_dict)

        return df

    def get_stock_list_from_data(self, period: str = '60分钟', year: int = 2024) -> List[str]:
        """从数据文件获取股票列表"""
        period_map = {'1分钟': '1min', '5分钟': '5min', '15分钟': '15min',
                     '30分钟': '30min', '60分钟': '60min'}
        period_suffix = period_map.get(period, '60min')
        zip_path = self.hs_minute_path / f"{period}_按年汇总" / f"{year}_{period_suffix}.zip"

        if not zip_path.exists():
            return []

        stocks = []
        try:
            with zipfile.ZipFile(zip_path, 'r') as z:
                for name in z.namelist():
                    if name.endswith('.csv'):
                        code = name.split('_')[0]
                        stocks.append(code)
        except:
            pass

        return stocks


def test_data_source():
    """测试数据源"""
    print("=" * 80)
    print("Testing Local Data Source")
    print("=" * 80)

    ds = LocalDataSource()

    # 测试可用周期
    periods = ds.get_available_periods()
    print(f"\nAvailable periods: {periods}")

    # 测试可用年份
    years = ds.get_available_years('60分钟')
    print(f"Available years (60min): {years}")

    # 测试加载单只股票
    print("\nLoading sh600000 60min data for 2024...")
    df = ds.load_minute_data('sh600000', '60分钟', 2024)
    if df is not None:
        print(f"  Records: {len(df)}")
        print(f"  Columns: {list(df.columns)}")
        print(df.head())

    # 测试股票列表
    stocks = ds.get_stock_list_from_data('60分钟', 2024)
    print(f"\nStocks in 2024 60min data: {len(stocks)}")
    print(f"  Sample: {stocks[:10]}")

    # 测试股票指标
    print("\nLoading stock indicators...")
    indicators = ds.load_stock_indicators()
    if indicators is not None:
        print(f"  Records: {len(indicators)}")
        print(f"  Columns: {list(indicators.columns)}")

    print("\n" + "=" * 80)
    print("Test completed!")
    print("=" * 80)


if __name__ == '__main__':
    test_data_source()
