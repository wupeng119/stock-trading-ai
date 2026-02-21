"""
量化交易系统 - 数据获取模块
提供 DataFetcher 类，支持历史数据和实时数据获取
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from config import Config
from utils import logger

try:
    import akshare as ak
    HAS_AKSHARE = True
except ImportError:
    HAS_AKSHARE = False

try:
    import tushare as ts
    HAS_TUSHARE = True
except ImportError:
    HAS_TUSHARE = False


class DataFetcher:
    """数据获取器"""

    def __init__(self):
        self.symbol = Config.SYMBOL
        self.market = Config.MARKET
        self.data = pd.DataFrame()
        logger.info(f"DataFetcher 初始化: {self.symbol}.{self.market}")

    def get_historical_data(self, start_date: str, end_date: str) -> pd.DataFrame:
        """获取历史K线数据"""
        logger.info(f"获取历史数据: {start_date} ~ {end_date}")
        try:
            if HAS_AKSHARE:
                return self._fetch_akshare(start_date, end_date)
            elif HAS_TUSHARE:
                return self._fetch_tushare(start_date, end_date)
            else:
                logger.warning("无可用数据源，生成模拟数据")
                return self._generate_mock_data(start_date, end_date)
        except Exception as e:
            logger.error(f"获取历史数据失败: {e}")
            return self._generate_mock_data(start_date, end_date)

    def update_data(self) -> pd.DataFrame:
        """更新数据到最新"""
        end = datetime.now().strftime('%Y-%m-%d')
        start = (datetime.now() - timedelta(days=365)).strftime('%Y-%m-%d')
        return self.get_historical_data(start, end)

    def get_realtime_data(self) -> dict:
        """获取实时行情数据"""
        try:
            if HAS_AKSHARE:
                df = ak.stock_zh_index_spot_em()
                for _, row in df.iterrows():
                    if self.symbol in str(row.get('代码', '')):
                        return {
                            'symbol': Config.FULL_SYMBOL,
                            'latest_price': float(row.get('最新价', 0)),
                            'change_pct': float(row.get('涨跌幅', 0)),
                            'volume': float(row.get('成交量', 0)),
                            'amount': float(row.get('成交额', 0)),
                        }
        except Exception as e:
            logger.warning(f"获取实时数据失败: {e}")
        return {
            'symbol': Config.FULL_SYMBOL,
            'latest_price': 3.5,
            'change_pct': 0.0,
            'volume': 1000000,
            'amount': 3500000,
        }

    def validate_data(self) -> tuple:
        """验证数据质量"""
        if self.data.empty:
            return False, "数据为空"
        if len(self.data) < 30:
            return False, f"数据量不足: {len(self.data)} < 30"
        missing = self.data.isnull().sum().sum()
        if missing > 0:
            return False, f"存在 {missing} 个缺失值"
        return True, "数据验证通过"

    # ==================== 私有方法 ====================
    def _fetch_akshare(self, start_date, end_date):
        df = ak.fund_etf_hist_em(
            symbol=self.symbol, period="daily",
            start_date=start_date.replace('-', ''),
            end_date=end_date.replace('-', ''), adjust="qfq")
        df.rename(columns={'日期': 'date', '开盘': 'open', '收盘': 'close',
                           '最高': 'high', '最低': 'low', '成交量': 'volume'},
                  inplace=True)
        df['date'] = pd.to_datetime(df['date'])
        df.set_index('date', inplace=True)
        df = df[['open', 'high', 'low', 'close', 'volume']].astype(float)
        self.data = df
        return df

    def _fetch_tushare(self, start_date, end_date):
        pro = ts.pro_api()
        ts_code = f"{self.symbol}.{self.market.upper()}"
        df = pro.fund_daily(ts_code=ts_code,
                            start_date=start_date.replace('-', ''),
                            end_date=end_date.replace('-', ''))
        df.rename(columns={'trade_date': 'date'}, inplace=True)
        df['date'] = pd.to_datetime(df['date'])
        df.set_index('date', inplace=True)
        df.sort_index(inplace=True)
        df = df[['open', 'high', 'low', 'close', 'vol']].rename(columns={'vol': 'volume'})
        df = df.astype(float)
        self.data = df
        return df

    def _generate_mock_data(self, start_date, end_date):
        """生成模拟数据（无数据源时的降级方案）"""
        dates = pd.bdate_range(start=start_date, end=end_date)
        np.random.seed(42)
        n = len(dates)
        price = 3.5
        prices = []
        for _ in range(n):
            price *= (1 + np.random.randn() * 0.015)
            prices.append(price)
        prices = np.array(prices)
        df = pd.DataFrame({
            'open': prices * (1 + np.random.randn(n) * 0.005),
            'high': prices * (1 + abs(np.random.randn(n) * 0.01)),
            'low': prices * (1 - abs(np.random.randn(n) * 0.01)),
            'close': prices,
            'volume': np.random.randint(500000, 5000000, n).astype(float),
        }, index=dates)
        df.index.name = 'date'
        self.data = df
        logger.info(f"已生成 {n} 条模拟数据")
        return df
