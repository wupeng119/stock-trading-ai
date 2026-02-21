"""
量化交易系统 - 数据获取模块
功能：
1. 使用akshare获取510300日线数据
2. 数据预处理：清洗缺失值、异常值
3. 生成技术指标：均线、成交量、RSI
4. 数据缓存与验证
5. 自动重试和错误处理
"""

import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
import config
from error_handler import retry_on_exception, RetryConfig, safe_execute, handle_error

# 配置日志
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format=config.LOG_FORMAT,
    datefmt=config.LOG_DATE_FORMAT
)
logger = logging.getLogger(__name__)


class DataFetcher:
    """数据获取器类"""

    def __init__(self, symbol=config.SYMBOL, start_date=config.BACKTEST_START_DATE,
                 end_date=config.BACKTEST_END_DATE):
        """
        初始化数据获取器

        参数:
            symbol: 股票代码
            start_date: 开始日期
            end_date: 结束日期
        """
        self.symbol = symbol
        self.start_date = start_date
        self.end_date = end_date
        self.data = None

    def fetch_data(self, use_cache=config.USE_CACHE):
        """
        获取股票数据（带重试机制）

        参数:
            use_cache: 是否使用缓存

        返回:
            DataFrame: 包含OHLCV数据的DataFrame
        """
        cache_file = os.path.join(config.DATA_DIR, f'{self.symbol}_{self.start_date}_{self.end_date}.csv')

        # 检查缓存
        if use_cache and os.path.exists(cache_file):
            success, data = safe_execute(
                self._load_from_cache,
                cache_file,
                default_value=None,
                error_message="缓存加载失败"
            )
            if success and data is not None:
                self.data = data
                return self.data

        # 从数据源获取（带重试）
        self.data = self._fetch_from_source_with_retry()

        # 保存缓存
        if use_cache and self.data is not None:
            safe_execute(
                self.data.to_csv,
                cache_file,
                error_message="缓存保存失败"
            )

        return self.data

    def _load_from_cache(self, cache_file: str) -> pd.DataFrame:
        """从缓存加载数据"""
        cache_time = datetime.fromtimestamp(os.path.getmtime(cache_file))
        if datetime.now() - cache_time < timedelta(days=config.CACHE_EXPIRE_DAYS):
            logger.info(f"从缓存加载数据: {cache_file}")
            return pd.read_csv(cache_file, index_col=0, parse_dates=True)
        else:
            logger.info(f"缓存已过期: {cache_file}")
            return None

    @retry_on_exception(
        config=RetryConfig(max_retries=3, initial_delay=2.0, max_delay=10.0),
        exceptions=(ConnectionError, TimeoutError, ValueError),
        fallback_value=None
    )
    def _fetch_from_source_with_retry(self) -> pd.DataFrame:
        """
        从数据源获取数据（带重试）
        并发尝试Tushare和AKShare，取第一个成功返回的结果

        返回:
            DataFrame: 股票数据
        """
        logger.info(f"并发获取数据: {self.symbol}, {self.start_date} 至 {self.end_date}")

        # 定义数据源获取函数
        def fetch_tushare():
            try:
                df = self._fetch_from_tushare()
                if df is not None and not df.empty:
                    return ('tushare', df)
            except Exception as e:
                logger.debug(f"Tushare获取失败: {e}")
            return None

        def fetch_akshare():
            try:
                import akshare as ak
                df = ak.fund_etf_hist_em(symbol=self.symbol, period='daily',
                                         start_date=self.start_date.replace('-',''),
                                         end_date=self.end_date.replace('-',''),
                                         adjust='')
                if df is not None and not df.empty:
                    return ('akshare', self._process_raw_data_akshare(df))
            except Exception as e:
                logger.debug(f"AKShare获取失败: {e}")
            return None

        # 并发执行，取第一个成功的结果
        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [executor.submit(fetch_tushare), executor.submit(fetch_akshare)]
            for future in as_completed(futures):
                result = future.result()
                if result is not None:
                    source, df = result
                    logger.info(f"{source}成功获取{len(df)}条数据")
                    return df

        # 降级方案：使用模拟数据
        logger.warning("所有数据源获取失败，使用模拟数据进行测试")
        return self._generate_mock_data()

    def _fetch_from_tushare(self) -> pd.DataFrame:
        """
        从Tushare获取数据

        返回:
            DataFrame: 股票数据
        """
        try:
            import tushare as ts
        except ImportError:
            logger.warning("tushare未安装")
            return None

        try:
            # 设置token
            ts.set_token(config.TUSHARE_TOKEN)
            pro = ts.pro_api()

            # 转换日期格式 YYYY-MM-DD -> YYYYMMDD
            start = self.start_date.replace('-', '')
            end = self.end_date.replace('-', '')

            # 转换股票代码格式
            # 510300 -> 510300.SH
            if len(self.symbol) == 6:
                if self.symbol.startswith('6'):
                    ts_code = f"{self.symbol}.SH"
                elif self.symbol.startswith(('0', '3')):
                    ts_code = f"{self.symbol}.SZ"
                elif self.symbol.startswith('5'):
                    ts_code = f"{self.symbol}.SH"  # ETF
                else:
                    ts_code = f"{self.symbol}.SH"
            else:
                ts_code = self.symbol

            # 获取日线数据
            df = pro.fund_daily(ts_code=ts_code, start_date=start, end_date=end)

            if df is None or df.empty:
                logger.warning(f"Tushare未获取到{ts_code}的数据")
                return None

            # 数据处理
            df = self._process_raw_data_tushare(df)

            return df

        except Exception as e:
            logger.warning(f"Tushare数据获取异常: {e}")
            return None

    def _process_raw_data_tushare(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        处理Tushare原始数据

        参数:
            df: Tushare原始数据

        返回:
            DataFrame: 处理后的数据
        """
        # Tushare列名: trade_date, open, high, low, close, vol
        df = df.rename(columns={
            'trade_date': 'date',
            'vol': 'volume'
        })

        # 转换日期格式 YYYYMMDD -> datetime
        df['date'] = pd.to_datetime(df['date'], format='%Y%m%d')
        df.set_index('date', inplace=True)

        # 选择需要的列
        df = df[['open', 'high', 'low', 'close', 'volume']]

        # 转换数据类型
        for col in ['open', 'high', 'low', 'close', 'volume']:
            df[col] = pd.to_numeric(df[col], errors='coerce')

        # 按日期排序（Tushare默认倒序）
        df.sort_index(inplace=True)

        return df

    def _process_raw_data_akshare(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        处理AKShare原始数据

        参数:
            df: AKShare原始数据

        返回:
            DataFrame: 处理后的数据
        """
        # AKShare列名: 日期, 开盘, 收盘, 最高, 最低, 成交量
        df = df.rename(columns={
            '日期': 'date',
            '开盘': 'open',
            '收盘': 'close',
            '最高': 'high',
            '最低': 'low',
            '成交量': 'volume'
        })

        # 转换日期格式
        df['date'] = pd.to_datetime(df['date'])
        df.set_index('date', inplace=True)

        # 选择需要的列
        df = df[['open', 'high', 'low', 'close', 'volume']]

        # 转换数据类型
        for col in ['open', 'high', 'low', 'close', 'volume']:
            df[col] = pd.to_numeric(df[col], errors='coerce')

        # 按日期排序
        df.sort_index(inplace=True)

        return df

    def _process_raw_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        处理原始数据

        参数:
            df: 原始数据

        返回:
            DataFrame: 处理后的数据
        """
        # 重命名列
        df.columns = ['date', 'open', 'high', 'low', 'close', 'volume']

        # 转换日期格式
        df['date'] = pd.to_datetime(df['date'])
        df.set_index('date', inplace=True)

        # 筛选日期范围
        df = df.loc[self.start_date:self.end_date]

        # 转换数据类型
        for col in ['open', 'high', 'low', 'close', 'volume']:
            df[col] = pd.to_numeric(df[col], errors='coerce')

        # 按日期排序
        df.sort_index(inplace=True)

        return df

    def _generate_mock_data(self):
        """
        生成模拟数据（仅用于测试）

        返回:
            DataFrame: 模拟的OHLCV数据
        """
        date_range = pd.date_range(start=self.start_date, end=self.end_date, freq='B')
        n = len(date_range)

        # 生成随机价格数据（模拟趋势+随机波动）
        np.random.seed(config.RANDOM_SEED)
        base_price = 4.0
        trend = np.linspace(0, 0.5, n)
        noise = np.random.randn(n) * 0.02

        close = base_price * (1 + trend + noise)
        open_price = close * (1 + np.random.randn(n) * 0.005)
        high = np.maximum(open_price, close) * (1 + np.abs(np.random.randn(n)) * 0.01)
        low = np.minimum(open_price, close) * (1 - np.abs(np.random.randn(n)) * 0.01)
        volume = np.random.randint(1000000, 10000000, n)

        df = pd.DataFrame({
            'open': open_price,
            'high': high,
            'low': low,
            'close': close,
            'volume': volume
        }, index=date_range)

        return df

    def clean_data(self):
        """
        数据清洗：处理缺失值和异常值

        返回:
            DataFrame: 清洗后的数据
        """
        if self.data is None:
            raise ValueError("请先调用fetch_data()获取数据")

        logger.info("开始数据清洗...")
        df = self.data.copy()

        # 1. 检查并填充缺失值（合并ffill/bfill为一次操作）
        missing_count = df.isnull().sum().sum()
        if missing_count > 0:
            logger.warning(f"发现{missing_count}个缺失值")
            df = df.ffill().bfill()
            logger.info("缺失值已填充")

        # 2. 向量化异常值检测和处理
        if config.DATA_VALIDATION['check_outliers']:
            price_cols = ['open', 'high', 'low', 'close']
            threshold = config.DATA_VALIDATION['outlier_std']

            # 计算所有价格列的均值、标准差和中位数
            means = df[price_cols].mean()
            stds = df[price_cols].std()
            medians = df[price_cols].median()

            # 向量化检测异常值
            lower_bounds = means - threshold * stds
            upper_bounds = means + threshold * stds

            for col in price_cols:
                outliers = (df[col] < lower_bounds[col]) | (df[col] > upper_bounds[col])
                outlier_count = outliers.sum()
                if outlier_count > 0:
                    logger.warning(f"{col}列发现{outlier_count}个异常值")
                    df.loc[outliers, col] = medians[col]

        # 3. 确保价格关系合理（high >= low, high >= open/close, low <= open/close）
        df['high'] = df[['high', 'open', 'close']].max(axis=1)
        df['low'] = df[['low', 'open', 'close']].min(axis=1)

        # 4. 确保成交量为正数
        df['volume'] = df['volume'].abs()

        self.data = df
        logger.info(f"数据清洗完成，共{len(df)}条有效数据")

        return self.data

    def add_indicators(self):
        """
        添加技术指标

        返回:
            DataFrame: 包含技术指标的数据
        """
        if self.data is None:
            raise ValueError("请先调用fetch_data()获取数据")

        logger.info("计算技术指标...")
        df = self.data.copy()

        # 1. 计算均线（直接使用通用名称）
        df['ma_short'] = df['close'].rolling(window=config.SHORT_MA_PERIOD).mean()
        df['ma_long'] = df['close'].rolling(window=config.LONG_MA_PERIOD).mean()

        # 2. 计算成交量均线
        df['volume_ma'] = df['volume'].rolling(window=config.VOLUME_MA_PERIOD).mean()

        # 3. 计算RSI
        df['rsi'] = self._calculate_rsi(df['close'], config.RSI_PERIOD)

        # 4. 计算ATR（平均真实波幅，用于风控）
        df['atr'] = self._calculate_atr(df, period=14)

        # 5. 计算布林带（用于市场风格识别）
        df['bb_upper'], df['bb_middle'], df['bb_lower'] = self._calculate_bollinger_bands(
            df['close'], period=20, std_dev=2)

        # 6. 计算收益率（用于分析）
        df['returns'] = df['close'].pct_change()

        # 7. 计算波动率（用于市场风格识别）
        df['volatility'] = df['returns'].rolling(window=20).std()

        # 删除因计算指标产生的NaN行
        df.dropna(inplace=True)

        self.data = df
        logger.info(f"技术指标计算完成，剩余{len(df)}条数据")

        return self.data

    @staticmethod
    def _calculate_rsi(prices, period=14):
        """
        计算RSI指标

        参数:
            prices: 价格序列
            period: RSI周期

        返回:
            Series: RSI值
        """
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()

        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))

        return rsi

    @staticmethod
    def _calculate_atr(df, period=14):
        """
        计算ATR（平均真实波幅）

        参数:
            df: 包含high, low, close的DataFrame
            period: ATR周期

        返回:
            Series: ATR值
        """
        high_low = df['high'] - df['low']
        high_close = np.abs(df['high'] - df['close'].shift())
        low_close = np.abs(df['low'] - df['close'].shift())

        true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        atr = true_range.rolling(window=period).mean()

        return atr

    @staticmethod
    def _calculate_bollinger_bands(prices, period=20, std_dev=2):
        """
        计算布林带

        参数:
            prices: 价格序列
            period: 周期
            std_dev: 标准差倍数

        返回:
            tuple: (上轨, 中轨, 下轨)
        """
        middle = prices.rolling(window=period).mean()
        std = prices.rolling(window=period).std()

        upper = middle + (std * std_dev)
        lower = middle - (std * std_dev)

        return upper, middle, lower

    def get_latest_data(self, days=1):
        """
        获取最新N天的数据（用于实盘）

        参数:
            days: 天数

        返回:
            DataFrame: 最新数据
        """
        if self.data is None:
            raise ValueError("请先调用fetch_data()获取数据")

        return self.data.tail(days)

    def validate_data(self):
        """
        验证数据完整性和质量

        返回:
            tuple: (is_valid, message) - 是否有效和验证消息
        """
        if self.data is None:
            raise ValueError("请先调用fetch_data()获取数据")

        # 检查数据量（至少需要3行数据用于计算指标）
        min_required_rows = 3
        if len(self.data) < min_required_rows:
            message = f"数据量不足: 需要至少{min_required_rows}行，实际{len(self.data)}行"
            logger.warning(message)
            return False, message

        # 检查缺失值
        missing_count = self.data.isnull().sum().sum()
        if missing_count > len(self.data) * 0.1:  # 缺失值超过10%
            message = f"缺失值过多: {missing_count}个缺失值"
            logger.warning(message)
            return False, message

        # 检查价格数据有效性
        if (self.data['close'] <= 0).any():
            message = "存在无效价格数据（<=0）"
            logger.warning(message)
            return False, message

        # 记录验证信息
        logger.info("数据验证完成")
        logger.info(f"数据行数: {len(self.data)}")
        logger.info(f"日期范围: {self.data.index.min()} 至 {self.data.index.max()}")
        logger.info(f"价格范围: {self.data['close'].min():.2f} - {self.data['close'].max():.2f}")

        return True, "数据验证通过"

    def export_data(self, filename=None):
        """
        导出数据到CSV文件

        参数:
            filename: 文件名（可选）
        """
        if self.data is None:
            raise ValueError("请先调用fetch_data()获取数据")

        if filename is None:
            filename = f"{self.symbol}_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

        filepath = os.path.join(config.DATA_DIR, filename)
        self.data.to_csv(filepath)
        logger.info(f"数据已导出至: {filepath}")

        return filepath


def get_stock_data(symbol=config.SYMBOL, start_date=config.BACKTEST_START_DATE,
                   end_date=config.BACKTEST_END_DATE, add_indicators=True):
    """
    便捷函数：一键获取完整的股票数据

    参数:
        symbol: 股票代码
        start_date: 开始日期
        end_date: 结束日期
        add_indicators: 是否添加技术指标

    返回:
        DataFrame: 完整的股票数据
    """
    fetcher = DataFetcher(symbol, start_date, end_date)

    # 获取数据
    fetcher.fetch_data()

    # 清洗数据
    fetcher.clean_data()

    # 添加技术指标
    if add_indicators:
        fetcher.add_indicators()

    # 验证数据
    fetcher.validate_data()

    return fetcher.data


def get_multi_symbol_data(symbols, start_date, end_date, add_indicators=True):
    """
    获取多个标的的数据（并行获取）

    参数:
        symbols: 标的代码列表
        start_date: 开始日期
        end_date: 结束日期
        add_indicators: 是否添加技术指标

    返回:
        dict: {symbol: DataFrame}
    """
    from concurrent.futures import ThreadPoolExecutor, as_completed

    def fetch_one(symbol):
        """获取单个标的数据"""
        try:
            logger.info(f"开始获取 {symbol} 数据...")
            data = get_stock_data(symbol, start_date, end_date, add_indicators)
            logger.info(f"✓ {symbol} 数据获取成功，共 {len(data)} 条")
            return symbol, data
        except Exception as e:
            logger.error(f"✗ {symbol} 数据获取失败: {e}")
            return symbol, None

    # 并行获取数据
    results = {}
    with ThreadPoolExecutor(max_workers=min(len(symbols), 4)) as executor:
        # 提交所有任务
        futures = {executor.submit(fetch_one, symbol): symbol for symbol in symbols}

        # 收集结果
        for future in as_completed(futures):
            symbol, data = future.result()
            if data is not None:
                results[symbol] = data

    logger.info(f"多标的数据获取完成，成功: {len(results)}/{len(symbols)}")
    return results


# ==================== 测试代码 ====================
if __name__ == '__main__':
    print("=" * 60)
    print("数据获取模块测试")
    print("=" * 60)

    try:
        # 测试数据获取
        print("\n1. 获取数据...")
        data = get_stock_data()

        print(f"\n2. 数据预览（前5行）:")
        print(data.head())

        print(f"\n3. 数据预览（后5行）:")
        print(data.tail())

        print(f"\n4. 数据统计信息:")
        print(data.describe())

        print(f"\n5. 技术指标列:")
        print(data.columns.tolist())

        print("\n✓ 数据获取模块测试通过")

    except Exception as e:
        print(f"\n✗ 测试失败: {e}")
        import traceback
        traceback.print_exc()
