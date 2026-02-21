"""
外部数据加载器
功能：整合 D:\BaiduNetdiskDownload 中的所有金融数据
包括：A股分时数据、金融数据、股票指标等
"""

import os
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta
import logging
import zipfile
import glob

logger = logging.getLogger(__name__)


class ExternalDataLoader:
    """外部数据加载器"""

    def __init__(self, base_path=r"D:\BaiduNetdiskDownload"):
        """初始化数据加载器"""
        self.base_path = Path(base_path)
        self.stock_data_path = self.base_path / "A股分时数据"
        self.financial_data_path = self.base_path / "金融数据"

        logger.info(f"初始化外部数据加载器: {base_path}")

    def load_stock_indicators(self, date=None):
        """
        加载股票指标数据
        Args:
            date: 日期，格式 YYYYMMDD，默认最新
        Returns:
            DataFrame: 股票指标数据
        """
        try:
            indicators_path = self.financial_data_path / "股票指标"

            if date:
                file_name = f"股票指标数据_{date}.xlsx"
                file_path = indicators_path / file_name
            else:
                # 获取最新文件
                files = list(indicators_path.glob("股票指标数据_*.xlsx"))
                if not files:
                    logger.warning("未找到股票指标数据文件")
                    return None
                file_path = max(files, key=lambda x: x.stat().st_mtime)

            if file_path.exists():
                df = pd.read_excel(file_path)
                logger.info(f"加载股票指标数据: {file_path.name}, 共 {len(df)} 条记录")
                return df
            else:
                logger.warning(f"文件不存在: {file_path}")
                return None

        except Exception as e:
            logger.error(f"加载股票指标数据失败: {e}")
            return None

    def load_intraday_data(self, symbol, period='1分钟', start_date=None, end_date=None):
        """
        加载分时数据
        Args:
            symbol: 股票代码
            period: 时间周期 ('1分钟', '5分钟', '15分钟', '30分钟', '60分钟')
            start_date: 开始日期
            end_date: 结束日期
        Returns:
            DataFrame: 分时数据
        """
        try:
            intraday_path = self.stock_data_path / "A股_分时数据_沪深" / f"{period}_按月归档"

            if not intraday_path.exists():
                logger.warning(f"分时数据路径不存在: {intraday_path}")
                return None

            # 获取所有相关文件
            all_data = []
            for file in intraday_path.glob("*.csv"):
                try:
                    df = pd.read_csv(file, encoding='gbk')
                    if '代码' in df.columns and symbol in df['代码'].values:
                        stock_data = df[df['代码'] == symbol].copy()
                        all_data.append(stock_data)
                except Exception as e:
                    logger.debug(f"读取文件失败 {file.name}: {e}")
                    continue

            if all_data:
                result = pd.concat(all_data, ignore_index=True)
                logger.info(f"加载 {symbol} 分时数据: {len(result)} 条记录")
                return result
            else:
                logger.warning(f"未找到 {symbol} 的分时数据")
                return None

        except Exception as e:
            logger.error(f"加载分时数据失败: {e}")
            return None

    def load_daily_trading_data(self, year=None, market='上证'):
        """
        加载A股日交易数据
        Args:
            year: 年份，默认最新
            market: 市场 ('上证', '深圳')
        Returns:
            DataFrame: 交易数据
        """
        try:
            trading_path = self.financial_data_path / "A股全股票交易数据"

            if year is None:
                year = datetime.now().year

            zip_file = trading_path / f"A股交易数据{market}-{year}.zip"

            if not zip_file.exists():
                logger.warning(f"交易数据文件不存在: {zip_file}")
                return None

            # 解压并读取
            with zipfile.ZipFile(zip_file, 'r') as z:
                csv_files = [f for f in z.namelist() if f.endswith('.csv')]
                if not csv_files:
                    logger.warning(f"压缩包中无CSV文件: {zip_file}")
                    return None

                all_data = []
                for csv_file in csv_files:
                    with z.open(csv_file) as f:
                        df = pd.read_csv(f, encoding='gbk')
                        all_data.append(df)

                result = pd.concat(all_data, ignore_index=True)
                logger.info(f"加载 {market} {year}年交易数据: {len(result)} 条记录")
                return result

        except Exception as e:
            logger.error(f"加载日交易数据失败: {e}")
            return None

    def load_market_data(self):
        """
        加载每日大盘金融数据
        Returns:
            DataFrame: 大盘数据
        """
        try:
            market_file = self.financial_data_path / "每日大盘金融数据-2025.xlsx"

            if not market_file.exists():
                logger.warning(f"大盘数据文件不存在: {market_file}")
                return None

            df = pd.read_excel(market_file)
            logger.info(f"加载大盘数据: {len(df)} 条记录")
            return df

        except Exception as e:
            logger.error(f"加载大盘数据失败: {e}")
            return None

    def get_latest_data_summary(self):
        """
        获取最新数据摘要
        Returns:
            dict: 数据摘要信息
        """
        summary = {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'stock_indicators': None,
            'market_data': None,
            'available_periods': []
        }

        try:
            # 检查股票指标
            indicators = self.load_stock_indicators()
            if indicators is not None:
                summary['stock_indicators'] = {
                    'count': len(indicators),
                    'columns': list(indicators.columns)
                }

            # 检查大盘数据
            market = self.load_market_data()
            if market is not None:
                summary['market_data'] = {
                    'count': len(market),
                    'latest_date': market.iloc[-1].get('日期', 'N/A') if len(market) > 0 else 'N/A'
                }

            # 检查可用的分时周期
            intraday_base = self.stock_data_path / "A股_分时数据_沪深"
            if intraday_base.exists():
                for period_dir in intraday_base.iterdir():
                    if period_dir.is_dir() and '按月归档' in period_dir.name:
                        period = period_dir.name.split('_')[0]
                        summary['available_periods'].append(period)

            logger.info(f"数据摘要: {summary}")
            return summary

        except Exception as e:
            logger.error(f"获取数据摘要失败: {e}")
            return summary


if __name__ == '__main__':
    # 测试数据加载器
    logging.basicConfig(level=logging.INFO)

    loader = ExternalDataLoader()

    print("\n=== 数据摘要 ===")
    summary = loader.get_latest_data_summary()
    print(f"时间: {summary['timestamp']}")
    print(f"股票指标: {summary['stock_indicators']}")
    print(f"大盘数据: {summary['market_data']}")
    print(f"可用周期: {summary['available_periods']}")

    print("\n=== 测试加载股票指标 ===")
    indicators = loader.load_stock_indicators()
    if indicators is not None:
        print(indicators.head())

    print("\n=== 测试加载大盘数据 ===")
    market = loader.load_market_data()
    if market is not None:
        print(market.head())
