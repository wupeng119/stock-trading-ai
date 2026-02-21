"""
金融数据加载器
从百度网盘下载的金融数据文件夹中加载数据，整合到机器学习系统

数据来源:
1. A股全股票交易数据 (2016-2026)
2. A股指数数据 (1990-2026)
3. 股票指标数据 (每日更新)
"""

import pandas as pd
import numpy as np
from pathlib import Path
import zipfile
import logging
from typing import Dict, List, Optional
from datetime import datetime
import glob

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FinancialDataLoader:
    """金融数据加载器"""

    def __init__(self, data_root="D:\\BaiduNetdiskDownload\\金融数据"):
        """
        初始化数据加载器

        参数:
            data_root: 数据根目录
        """
        self.data_root = Path(data_root)

        # 数据目录
        self.stock_data_dir = self.data_root / "A股全股票交易数据"
        self.index_data_dir = self.data_root / "A股指数"
        self.indicator_data_dir = self.data_root / "股票指标"

        logger.info(f"金融数据加载器初始化")
        logger.info(f"数据根目录: {self.data_root}")

        # 检查目录是否存在
        self._check_directories()

    def _check_directories(self):
        """检查数据目录是否存在"""
        if not self.data_root.exists():
            raise FileNotFoundError(f"数据根目录不存在: {self.data_root}")

        if not self.stock_data_dir.exists():
            logger.warning(f"股票数据目录不存在: {self.stock_data_dir}")

        if not self.index_data_dir.exists():
            logger.warning(f"指数数据目录不存在: {self.index_data_dir}")

        if not self.indicator_data_dir.exists():
            logger.warning(f"指标数据目录不存在: {self.indicator_data_dir}")

    def load_index_data(self, start_year=2020, end_year=2026) -> pd.DataFrame:
        """
        加载指数数据

        参数:
            start_year: 开始年份
            end_year: 结束年份

        返回:
            DataFrame: 指数数据
        """
        logger.info(f"加载指数数据 ({start_year}-{end_year})")

        # 获取所有指数数据文件
        csv_files = sorted(self.index_data_dir.glob("指数数据_*.csv"))

        if not csv_files:
            logger.error("未找到指数数据文件")
            return pd.DataFrame()

        # 读取并合并数据
        dfs = []
        for csv_file in csv_files:
            try:
                df = pd.read_csv(csv_file, encoding='utf-8')
                dfs.append(df)
                logger.info(f"  加载: {csv_file.name} ({len(df)} 条记录)")
            except Exception as e:
                logger.error(f"  加载失败: {csv_file.name} - {e}")

        if not dfs:
            return pd.DataFrame()

        # 合并所有数据
        all_data = pd.concat(dfs, ignore_index=True)

        # 转换日期格式
        all_data['日期'] = pd.to_datetime(all_data['日期'])

        # 筛选年份范围
        all_data = all_data[
            (all_data['日期'].dt.year >= start_year) &
            (all_data['日期'].dt.year <= end_year)
        ]

        logger.info(f"指数数据加载完成: {len(all_data)} 条记录")
        logger.info(f"  日期范围: {all_data['日期'].min()} 至 {all_data['日期'].max()}")
        logger.info(f"  指数数量: {all_data['指数代码'].nunique()}")

        return all_data

    def load_stock_data_from_zip(self, zip_file: Path) -> pd.DataFrame:
        """
        从ZIP文件加载股票数据

        参数:
            zip_file: ZIP文件路径

        返回:
            DataFrame: 股票数据
        """
        try:
            with zipfile.ZipFile(zip_file, 'r') as zf:
                # 获取ZIP中的CSV文件
                csv_files = [f for f in zf.namelist() if f.endswith('.csv')]

                if not csv_files:
                    logger.warning(f"  ZIP文件中没有CSV文件: {zip_file.name}")
                    return pd.DataFrame()

                # 读取第一个CSV文件
                with zf.open(csv_files[0]) as f:
                    df = pd.read_csv(f, encoding='utf-8')

                return df

        except Exception as e:
            logger.error(f"  加载ZIP文件失败: {zip_file.name} - {e}")
            return pd.DataFrame()

    def load_stock_data(self, market='上证', years=None) -> pd.DataFrame:
        """
        加载股票交易数据

        参数:
            market: 市场 ('上证' 或 '深圳')
            years: 年份列表，如 [2020, 2021, 2022]，None表示所有年份

        返回:
            DataFrame: 股票数据
        """
        logger.info(f"加载{market}股票数据")

        # 获取ZIP文件
        pattern = f"A股交易数据{market}-*.zip"
        zip_files = sorted(self.stock_data_dir.glob(pattern))

        if not zip_files:
            logger.error(f"未找到{market}股票数据文件")
            return pd.DataFrame()

        # 筛选年份
        if years:
            zip_files = [f for f in zip_files if any(str(y) in f.name for y in years)]

        # 读取并合并数据
        dfs = []
        for zip_file in zip_files:
            logger.info(f"  加载: {zip_file.name}")
            df = self.load_stock_data_from_zip(zip_file)

            if not df.empty:
                dfs.append(df)
                logger.info(f"    记录数: {len(df)}")

        if not dfs:
            return pd.DataFrame()

        # 合并所有数据
        all_data = pd.concat(dfs, ignore_index=True)

        # 转换日期格式
        all_data['日期'] = pd.to_datetime(all_data['日期'])

        logger.info(f"{market}股票数据加载完成: {len(all_data)} 条记录")
        logger.info(f"  日期范围: {all_data['日期'].min()} 至 {all_data['日期'].max()}")
        logger.info(f"  股票数量: {all_data['股票代码'].nunique()}")

        return all_data

    def load_stock_indicators(self, start_date=None, end_date=None) -> pd.DataFrame:
        """
        加载股票指标数据

        参数:
            start_date: 开始日期 (YYYYMMDD)
            end_date: 结束日期 (YYYYMMDD)

        返回:
            DataFrame: 股票指标数据
        """
        logger.info("加载股票指标数据")

        # 获取所有Excel文件
        excel_files = sorted(self.indicator_data_dir.glob("股票指标数据_*.xlsx"))

        if not excel_files:
            logger.error("未找到股票指标数据文件")
            return pd.DataFrame()

        # 筛选日期范围
        if start_date or end_date:
            filtered_files = []
            for f in excel_files:
                date_str = f.stem.split('_')[1]  # 提取日期
                if start_date and date_str < start_date:
                    continue
                if end_date and date_str > end_date:
                    continue
                filtered_files.append(f)
            excel_files = filtered_files

        # 读取并合并数据
        dfs = []
        for excel_file in excel_files[:10]:  # 限制读取前10个文件（避免内存溢出）
            try:
                df = pd.read_excel(excel_file)
                dfs.append(df)
                logger.info(f"  加载: {excel_file.name} ({len(df)} 条记录)")
            except Exception as e:
                logger.error(f"  加载失败: {excel_file.name} - {e}")

        if not dfs:
            return pd.DataFrame()

        # 合并所有数据
        all_data = pd.concat(dfs, ignore_index=True)

        logger.info(f"股票指标数据加载完成: {len(all_data)} 条记录")

        return all_data

    def get_stock_data_for_symbol(self, symbol: str, start_date: str, end_date: str) -> pd.DataFrame:
        """
        获取指定股票的数据

        参数:
            symbol: 股票代码 (如 '600000' 或 'sh600000')
            start_date: 开始日期 (YYYY-MM-DD)
            end_date: 结束日期 (YYYY-MM-DD)

        返回:
            DataFrame: 股票数据
        """
        # 标准化股票代码（添加市场前缀）
        original_symbol = symbol
        if not symbol.startswith(('sh', 'sz', 'bj')):
            if symbol.startswith('6'):
                symbol = 'sh' + symbol
                market = '上证'
            elif symbol.startswith('0') or symbol.startswith('3'):
                symbol = 'sz' + symbol
                market = '深圳'
            else:
                logger.error(f"无法识别股票代码: {symbol}")
                return pd.DataFrame()
        else:
            # 已经有前缀，判断市场
            if symbol.startswith('sh'):
                market = '上证'
            elif symbol.startswith('sz'):
                market = '深圳'
            else:
                market = '上证'  # 默认

        # 提取年份
        start_year = int(start_date[:4])
        end_year = int(end_date[:4])
        years = list(range(start_year, end_year + 1))

        # 加载数据
        all_data = self.load_stock_data(market=market, years=years)

        if all_data.empty:
            return pd.DataFrame()

        # 筛选股票和日期（使用标准化后的代码）
        stock_data = all_data[all_data['股票代码'] == symbol].copy()
        stock_data = stock_data[
            (stock_data['日期'] >= start_date) &
            (stock_data['日期'] <= end_date)
        ]

        # 排序
        stock_data = stock_data.sort_values('日期').reset_index(drop=True)

        logger.info(f"获取 {original_symbol} ({symbol}) 数据: {len(stock_data)} 条记录")

        return stock_data

    def convert_to_backtrader_format(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        转换为Backtrader格式

        参数:
            df: 原始数据

        返回:
            DataFrame: Backtrader格式数据
        """
        # 重命名列
        column_mapping = {
            '日期': 'datetime',
            '开盘价': 'open',
            '最高价': 'high',
            '最低价': 'low',
            '收盘价': 'close',
            '成交量(手)': 'volume',
            '成交额(元)': 'amount'
        }

        # 选择需要的列
        available_cols = [col for col in column_mapping.keys() if col in df.columns]
        bt_df = df[available_cols].copy()

        # 重命名
        bt_df = bt_df.rename(columns=column_mapping)

        # 设置日期为索引
        bt_df['datetime'] = pd.to_datetime(bt_df['datetime'])
        bt_df = bt_df.set_index('datetime')

        # 确保数值类型
        for col in ['open', 'high', 'low', 'close', 'volume']:
            if col in bt_df.columns:
                bt_df[col] = pd.to_numeric(bt_df[col], errors='coerce')

        # 删除缺失值
        bt_df = bt_df.dropna()

        return bt_df


# 便捷函数
def load_index_data(start_year=2020, end_year=2026) -> pd.DataFrame:
    """加载指数数据（便捷函数）"""
    loader = FinancialDataLoader()
    return loader.load_index_data(start_year, end_year)


def load_stock_data(symbol: str, start_date: str, end_date: str) -> pd.DataFrame:
    """加载股票数据（便捷函数）"""
    loader = FinancialDataLoader()
    return loader.get_stock_data_for_symbol(symbol, start_date, end_date)


# 测试代码
if __name__ == '__main__':
    print("=" * 70)
    print("金融数据加载器测试")
    print("=" * 70)

    loader = FinancialDataLoader()

    # 测试1: 加载指数数据
    print("\n[测试1] 加载指数数据")
    print("-" * 70)
    index_data = loader.load_index_data(start_year=2025, end_year=2026)
    if not index_data.empty:
        print(f"加载成功: {len(index_data)} 条记录")
        print("\n数据预览:")
        print(index_data.head())

    # 测试2: 加载股票数据
    print("\n[测试2] 加载股票数据")
    print("-" * 70)
    stock_data = loader.get_stock_data_for_symbol('600000', '2025-01-01', '2025-12-31')
    if not stock_data.empty:
        print(f"加载成功: {len(stock_data)} 条记录")
        print("\n数据预览:")
        print(stock_data.head())

        # 转换为Backtrader格式
        bt_data = loader.convert_to_backtrader_format(stock_data)
        print("\nBacktrader格式:")
        print(bt_data.head())

    print("\n" + "=" * 70)
    print("测试完成")
    print("=" * 70)
