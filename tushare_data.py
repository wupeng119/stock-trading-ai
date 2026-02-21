"""
量化交易系统 - Tushare数据获取模块
使用tushare作为数据源，替代akshare
"""

import tushare as ts
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging
import time
import pickle
from pathlib import Path

import config

# 配置日志
logger = logging.getLogger(__name__)


class TushareDataFetcher:
    """Tushare数据获取器（带缓存优化）"""

    def __init__(self, token=None):
        """
        初始化Tushare数据获取器

        参数:
            token: Tushare API token（从 https://tushare.pro/ 获取）
        """
        self.token = token or getattr(config, 'TUSHARE_TOKEN', '')

        # 初始化缓存
        self.cache_dir = Path('data/cache')
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.basic_info_cache = {}
        self.cache_file = self.cache_dir / 'stock_basic_info_cache.pkl'
        self._load_cache()

        if not self.token:
            logger.warning("Tushare token未配置，请在config.py中设置TUSHARE_TOKEN")
            self.pro = None
        else:
            try:
                ts.set_token(self.token)
                self.pro = ts.pro_api()
                logger.info("Tushare API初始化成功")
            except Exception as e:
                logger.error(f"Tushare API初始化失败: {e}")
                self.pro = None

    def _load_cache(self):
        """加载缓存"""
        try:
            if self.cache_file.exists():
                with open(self.cache_file, 'rb') as f:
                    cache_data = pickle.load(f)
                    # 检查缓存是否过期（1天）
                    if (datetime.now() - cache_data.get('timestamp', datetime.min)).days < 1:
                        self.basic_info_cache = cache_data.get('data', {})
                        logger.info(f"加载缓存: {len(self.basic_info_cache)} 条股票信息")
        except Exception as e:
            logger.warning(f"加载缓存失败: {e}")

    def _save_cache(self):
        """保存缓存"""
        try:
            cache_data = {
                'timestamp': datetime.now(),
                'data': self.basic_info_cache
            }
            with open(self.cache_file, 'wb') as f:
                pickle.dump(cache_data, f)
        except Exception as e:
            logger.warning(f"保存缓存失败: {e}")

    def get_stock_pool(self, pool_type='hs300'):
        """
        获取股票池

        参数:
            pool_type: 股票池类型 ('hs300', 'sz50', 'zz500')

        返回:
            list: 股票代码列表
        """
        if not self.pro:
            logger.error("Tushare API未初始化")
            return []

        try:
            # 获取指数成分股
            index_map = {
                'hs300': '000300.SH',  # 沪深300
                'sz50': '000016.SH',    # 上证50
                'zz500': '000905.SH'    # 中证500
            }

            index_code = index_map.get(pool_type, '000300.SH')

            # 获取成分股
            df = self.pro.index_weight(index_code=index_code)

            if df is None or len(df) == 0:
                logger.error(f"获取{pool_type}成分股失败")
                return []

            # 提取股票代码
            stock_list = df['con_code'].unique().tolist()

            logger.info(f"获取{pool_type}成分股: {len(stock_list)}只")

            return stock_list

        except Exception as e:
            logger.error(f"获取股票池失败: {e}")
            return []

    def fetch_stock_data(self, ts_code, days=60, max_retries=3):
        """
        获取单只股票数据（带重试机制）

        参数:
            ts_code: Tushare股票代码（如：600000.SH）
            days: 获取天数
            max_retries: 最大重试次数

        返回:
            DataFrame: 股票数据
        """
        if not self.pro:
            logger.error("Tushare API未初始化")
            return None

        for attempt in range(max_retries):
            try:
                # 添加延迟，避免频繁请求
                if attempt > 0:
                    time.sleep(1 * attempt)

                # 计算日期范围
                end_date = datetime.now().strftime('%Y%m%d')
                start_date = (datetime.now() - timedelta(days=days)).strftime('%Y%m%d')

                # 获取日线数据（前复权）
                df = self.pro.daily(ts_code=ts_code, start_date=start_date, end_date=end_date)

                if df is None or len(df) == 0:
                    if attempt < max_retries - 1:
                        logger.warning(f"{ts_code} 数据为空，重试 {attempt + 1}/{max_retries}")
                        continue
                    return None

                # 按日期排序
                df = df.sort_values('trade_date')

                # 重命名列以匹配原有格式
                df = df.rename(columns={
                    'trade_date': 'date',
                    'open': 'open',
                    'high': 'high',
                    'low': 'low',
                    'close': 'close',
                    'vol': 'volume',
                    'amount': 'amount'
                })

                # 计算涨跌幅
                df['change_pct'] = df['pct_chg']

                # 计算换手率（如果有）
                if 'turnover_rate' in df.columns:
                    df['turnover'] = df['turnover_rate']
                else:
                    df['turnover'] = 0

                # 转换日期格式
                df['date'] = pd.to_datetime(df['date'])
                df.set_index('date', inplace=True)

                # 选择需要的列
                columns = ['open', 'close', 'high', 'low', 'volume', 'amount', 'change_pct', 'turnover']
                df = df[[col for col in columns if col in df.columns]]

                # 添加延迟，避免请求过快
                time.sleep(0.3)

                return df

            except Exception as e:
                if attempt < max_retries - 1:
                    logger.warning(f"获取{ts_code}数据失败 (尝试 {attempt + 1}/{max_retries}): {e}")
                else:
                    logger.error(f"获取{ts_code}数据失败 (已重试{max_retries}次): {e}")

        return None

    def get_stock_basic_info(self, ts_code):
        """
        获取股票基本信息（带缓存）

        参数:
            ts_code: Tushare股票代码

        返回:
            dict: 基本信息字典
        """
        # 先检查缓存
        if ts_code in self.basic_info_cache:
            return self.basic_info_cache[ts_code]

        if not self.pro:
            return {}

        try:
            # 添加延迟，避免API限流
            time.sleep(0.5)

            # 获取股票基本信息
            df = self.pro.stock_basic(ts_code=ts_code, fields='ts_code,name,industry,market,list_date')

            if df is None or len(df) == 0:
                return {}

            info = df.iloc[0].to_dict()

            # 获取最新行情（包含PE、PB等）
            time.sleep(0.5)  # 再次延迟
            df_daily = self.pro.daily_basic(ts_code=ts_code, trade_date=datetime.now().strftime('%Y%m%d'))

            if df_daily is not None and len(df_daily) > 0:
                daily_info = df_daily.iloc[0]
                info['pe'] = daily_info.get('pe', 0)
                info['pb'] = daily_info.get('pb', 0)
                info['total_mv'] = daily_info.get('total_mv', 0)  # 总市值（万元）
                info['circ_mv'] = daily_info.get('circ_mv', 0)    # 流通市值（万元）

            # 保存到缓存
            self.basic_info_cache[ts_code] = info
            self._save_cache()

            return info

        except Exception as e:
            logger.error(f"获取{ts_code}基本信息失败: {e}")
            return {}

    def batch_get_stock_basic_info(self, ts_codes):
        """
        批量获取股票基本信息（优化版）

        参数:
            ts_codes: 股票代码列表

        返回:
            dict: {ts_code: info_dict}
        """
        if not self.pro:
            return {}

        result = {}
        uncached_codes = [code for code in ts_codes if code not in self.basic_info_cache]

        # 先返回缓存的数据
        for code in ts_codes:
            if code in self.basic_info_cache:
                result[code] = self.basic_info_cache[code]

        if not uncached_codes:
            logger.info(f"全部命中缓存: {len(ts_codes)} 只股票")
            return result

        logger.info(f"需要查询 {len(uncached_codes)} 只股票（缓存命中 {len(result)} 只）")

        try:
            # 批量获取基本信息
            df = self.pro.stock_basic(fields='ts_code,name,industry,market,list_date')

            if df is not None and len(df) > 0:
                df = df[df['ts_code'].isin(uncached_codes)]

                for _, row in df.iterrows():
                    code = row['ts_code']
                    info = row.to_dict()
                    result[code] = info
                    self.basic_info_cache[code] = info

                # 保存缓存
                self._save_cache()
                logger.info(f"批量查询完成: {len(result)} 只股票")

        except Exception as e:
            logger.error(f"批量获取基本信息失败: {e}")

        return result

    def convert_code_format(self, code):
        """
        转换股票代码格式

        参数:
            code: 6位股票代码（如：600000）

        返回:
            str: Tushare格式代码（如：600000.SH）
        """
        if '.' in code:
            return code

        # 根据代码前缀判断市场
        if code.startswith('6'):
            return f"{code}.SH"  # 上海
        elif code.startswith(('0', '3')):
            return f"{code}.SZ"  # 深圳
        elif code.startswith('688'):
            return f"{code}.SH"  # 科创板
        else:
            return f"{code}.SZ"  # 默认深圳


# ==================== 便捷函数 ====================
def get_tushare_stock_data(symbol, days=60, token=None):
    """
    便捷函数：获取股票数据

    参数:
        symbol: 股票代码（6位或Tushare格式）
        days: 获取天数
        token: Tushare token

    返回:
        DataFrame: 股票数据
    """
    fetcher = TushareDataFetcher(token=token)

    # 转换代码格式
    ts_code = fetcher.convert_code_format(symbol)

    # 获取数据
    data = fetcher.fetch_stock_data(ts_code, days=days)

    return data


# ==================== 测试代码 ====================
if __name__ == '__main__':
    print("=" * 60)
    print("Tushare数据获取模块测试")
    print("=" * 60)

    # 检查token配置
    token = getattr(config, 'TUSHARE_TOKEN', '')

    if not token:
        print("\n⚠️ 请先配置Tushare token:")
        print("1. 访问 https://tushare.pro/register 注册账号")
        print("2. 在个人中心获取token")
        print("3. 在 config.py 中添加: TUSHARE_TOKEN = 'your_token_here'")
    else:
        print(f"\n✓ Token已配置: {token[:10]}...")

        # 创建数据获取器
        fetcher = TushareDataFetcher(token=token)

        # 测试获取股票池
        print("\n1. 测试获取沪深300成分股...")
        stock_list = fetcher.get_stock_pool('hs300')
        if stock_list:
            print(f"✓ 成功获取 {len(stock_list)} 只股票")
            print(f"示例: {stock_list[:5]}")
        else:
            print("✗ 获取失败")

        # 测试获取股票数据
        print("\n2. 测试获取股票数据...")
        test_code = '600000.SH'  # 浦发银行
        data = fetcher.fetch_stock_data(test_code, days=30)

        if data is not None and len(data) > 0:
            print(f"✓ 成功获取 {test_code} 数据")
            print(f"数据行数: {len(data)}")
            print("\n最近5天数据:")
            print(data.tail())
        else:
            print("✗ 获取失败")

        # 测试获取基本信息
        print("\n3. 测试获取基本信息...")
        info = fetcher.get_stock_basic_info(test_code)
        if info:
            print(f"✓ 成功获取基本信息")
            print(f"股票名称: {info.get('name', 'N/A')}")
            print(f"所属行业: {info.get('industry', 'N/A')}")
            print(f"PE: {info.get('pe', 'N/A')}")
            print(f"PB: {info.get('pb', 'N/A')}")
        else:
            print("✗ 获取失败")

    print("\n" + "=" * 60)
