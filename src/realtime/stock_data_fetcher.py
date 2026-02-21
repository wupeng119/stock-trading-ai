"""
实时股票数据获取模块
支持多种数据源：AKShare（A股）、yfinance（美股/港股）
"""

import sys
sys.path.append('C:/Users/55155/quant_trading_pdf')

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging
from typing import Optional, Dict

logger = logging.getLogger(__name__)


class RealTimeStockData:
    """实时股票数据获取"""

    def __init__(self, source: str = 'akshare'):
        """
        初始化数据源

        参数:
            source: 数据源类型
                - 'akshare': A股数据（免费，无需API key）
                - 'yfinance': 美股/港股数据（免费）
        """
        self.source = source
        logger.info(f"实时数据源初始化: {source}")

    def get_stock_realtime(self, symbol: str) -> Optional[Dict]:
        """
        获取股票实时数据

        参数:
            symbol: 股票代码
                - A股: '000001' (平安银行), '600000' (浦发银行)
                - 美股: 'AAPL', 'TSLA'
                - 港股: '0700.HK' (腾讯)

        返回:
            包含实时数据的字典
        """
        try:
            if self.source == 'akshare':
                return self._get_akshare_realtime(symbol)
            elif self.source == 'yfinance':
                return self._get_yfinance_realtime(symbol)
            else:
                logger.error(f"不支持的数据源: {self.source}")
                return None

        except Exception as e:
            logger.error(f"获取实时数据失败: {e}")
            return None

    def _get_akshare_realtime(self, symbol: str) -> Optional[Dict]:
        """获取A股实时数据（AKShare）"""
        try:
            import akshare as ak

            # 获取实时行情
            df = ak.stock_zh_a_spot_em()

            # 查找股票
            stock_data = df[df['代码'] == symbol]

            if stock_data.empty:
                logger.warning(f"未找到股票: {symbol}")
                return None

            row = stock_data.iloc[0]

            # 构建返回数据
            data = {
                'symbol': symbol,
                'name': row['名称'],
                'date': datetime.now(),
                'open': float(row['今开']),
                'close': float(row['最新价']),
                'high': float(row['最高']),
                'low': float(row['最低']),
                'volume': float(row['成交量']),
                'amount': float(row['成交额']),
                'amplitude': float(row['振幅']),
                'change_pct': float(row['涨跌幅']),
                'source': 'akshare'
            }

            logger.info(f"获取实时数据成功: {symbol} - {data['name']} - ¥{data['close']}")
            return data

        except Exception as e:
            logger.error(f"AKShare获取数据失败: {e}")
            return None

    def _get_yfinance_realtime(self, symbol: str) -> Optional[Dict]:
        """获取美股/港股实时数据（yfinance）"""
        try:
            import yfinance as yf

            # 获取股票对象
            stock = yf.Ticker(symbol)

            # 获取实时数据
            info = stock.info
            hist = stock.history(period='1d', interval='1m')

            if hist.empty:
                logger.warning(f"未找到股票数据: {symbol}")
                return None

            latest = hist.iloc[-1]

            # 构建返回数据
            data = {
                'symbol': symbol,
                'name': info.get('longName', symbol),
                'date': datetime.now(),
                'open': float(latest['Open']),
                'close': float(latest['Close']),
                'high': float(latest['High']),
                'low': float(latest['Low']),
                'volume': float(latest['Volume']),
                'amount': float(latest['Close'] * latest['Volume']),
                'amplitude': float((latest['High'] - latest['Low']) / latest['Open'] * 100),
                'change_pct': float((latest['Close'] - latest['Open']) / latest['Open'] * 100),
                'source': 'yfinance'
            }

            logger.info(f"获取实时数据成功: {symbol} - {data['name']} - ${data['close']:.2f}")
            return data

        except Exception as e:
            logger.error(f"yfinance获取数据失败: {e}")
            return None

    def get_stock_history(self, symbol: str, days: int = 60) -> Optional[pd.DataFrame]:
        """
        获取历史数据

        参数:
            symbol: 股票代码
            days: 获取天数

        返回:
            历史数据DataFrame
        """
        try:
            if self.source == 'akshare':
                return self._get_akshare_history(symbol, days)
            elif self.source == 'yfinance':
                return self._get_yfinance_history(symbol, days)

        except Exception as e:
            logger.error(f"获取历史数据失败: {e}")
            return None

    def _get_akshare_history(self, symbol: str, days: int) -> Optional[pd.DataFrame]:
        """获取A股历史数据"""
        try:
            import akshare as ak

            # 计算日期范围
            end_date = datetime.now().strftime('%Y%m%d')
            start_date = (datetime.now() - timedelta(days=days*2)).strftime('%Y%m%d')

            # 获取日线数据
            df = ak.stock_zh_a_hist(symbol=symbol, start_date=start_date, end_date=end_date, adjust="qfq")

            if df.empty:
                return None

            # 重命名列
            df = df.rename(columns={
                '日期': 'date',
                '开盘': 'open',
                '收盘': 'close',
                '最高': 'high',
                '最低': 'low',
                '成交量': 'volume',
                '成交额': 'amount',
                '振幅': 'amplitude'
            })

            # 选择需要的列
            df = df[['date', 'open', 'close', 'high', 'low', 'volume', 'amount', 'amplitude']]

            # 转换日期
            df['date'] = pd.to_datetime(df['date'])

            logger.info(f"获取历史数据成功: {symbol}, {len(df)}条记录")
            return df

        except Exception as e:
            logger.error(f"AKShare获取历史数据失败: {e}")
            return None

    def _get_yfinance_history(self, symbol: str, days: int) -> Optional[pd.DataFrame]:
        """获取美股/港股历史数据"""
        try:
            import yfinance as yf

            # 获取历史数据
            stock = yf.Ticker(symbol)
            df = stock.history(period=f'{days}d')

            if df.empty:
                return None

            # 重置索引
            df = df.reset_index()

            # 重命名列
            df = df.rename(columns={
                'Date': 'date',
                'Open': 'open',
                'Close': 'close',
                'High': 'high',
                'Low': 'low',
                'Volume': 'volume'
            })

            # 计算成交额和振幅
            df['amount'] = df['close'] * df['volume']
            df['amplitude'] = (df['high'] - df['low']) / df['open'] * 100

            # 选择需要的列
            df = df[['date', 'open', 'close', 'high', 'low', 'volume', 'amount', 'amplitude']]

            logger.info(f"获取历史数据成功: {symbol}, {len(df)}条记录")
            return df

        except Exception as e:
            logger.error(f"yfinance获取历史数据失败: {e}")
            return None


def test_realtime_data():
    """测试实时数据获取"""
    print("=" * 80)
    print("Real-time Stock Data Test")
    print("=" * 80)
    print()

    # 测试A股数据
    print("Testing A-share data (AKShare)...")
    print("-" * 80)
    akshare_data = RealTimeStockData(source='akshare')

    # 测试几只A股
    a_stocks = ['000001', '600000', '000002']  # 平安银行、浦发银行、万科A

    for symbol in a_stocks:
        print(f"\nStock: {symbol}")
        data = akshare_data.get_stock_realtime(symbol)
        if data:
            print(f"  Name: {data['name']}")
            print(f"  Price: ¥{data['close']:.2f}")
            print(f"  Change: {data['change_pct']:.2f}%")
            print(f"  Volume: {data['volume']:,.0f}")
        else:
            print("  Failed to get data")

    print()
    print("=" * 80)
    print()

    # 测试美股数据
    print("Testing US stock data (yfinance)...")
    print("-" * 80)
    yfinance_data = RealTimeStockData(source='yfinance')

    # 测试几只美股
    us_stocks = ['AAPL', 'TSLA', 'MSFT']

    for symbol in us_stocks:
        print(f"\nStock: {symbol}")
        data = yfinance_data.get_stock_realtime(symbol)
        if data:
            print(f"  Name: {data['name']}")
            print(f"  Price: ${data['close']:.2f}")
            print(f"  Change: {data['change_pct']:.2f}%")
            print(f"  Volume: {data['volume']:,.0f}")
        else:
            print("  Failed to get data")

    print()
    print("=" * 80)


if __name__ == '__main__':
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )

    test_realtime_data()
