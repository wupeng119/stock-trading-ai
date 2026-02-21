"""
新浪财经数据获取模块
提供实时行情数据获取功能

特点:
- 免费无限制
- 实时性强
- 简单易用
- 可作为Tushare的补充数据源
"""

import requests
import logging
from typing import Dict, List, Optional
from datetime import datetime
import time

# 配置日志
logger = logging.getLogger(__name__)


class SinaDataFetcher:
    """新浪财经数据获取器"""

    def __init__(self, timeout=10, retry_times=3):
        """
        初始化

        参数:
            timeout: 请求超时时间（秒）
            retry_times: 失败重试次数
        """
        self.timeout = timeout
        self.retry_times = retry_times
        self.base_url = "http://hq.sinajs.cn/list="

        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Referer': 'http://finance.sina.com.cn'
        }

        logger.info(f"新浪财经数据获取器初始化 (超时: {timeout}秒, 重试: {retry_times}次)")

    def convert_symbol(self, symbol: str) -> str:
        """
        转换股票代码格式
        Tushare格式 -> 新浪格式

        参数:
            symbol: Tushare格式代码 (如 600000.SH, 000001.SZ)

        返回:
            新浪格式代码 (如 sh600000, sz000001)
        """
        if '.' in symbol:
            code, market = symbol.split('.')
            if market == 'SH':
                return f'sh{code}'
            elif market == 'SZ':
                return f'sz{code}'
        return symbol

    def get_realtime_quote(self, symbol: str) -> Optional[Dict]:
        """
        获取单只股票实时行情

        参数:
            symbol: 股票代码 (支持 sh600000 或 600000.SH 格式)

        返回:
            行情数据字典，失败返回None
        """
        # 转换代码格式
        sina_symbol = self.convert_symbol(symbol)

        url = f"{self.base_url}{sina_symbol}"

        for attempt in range(self.retry_times):
            try:
                response = requests.get(url, headers=self.headers, timeout=self.timeout)
                response.encoding = 'gbk'

                if response.status_code == 200:
                    content = response.text

                    if 'var hq_str_' in content:
                        data_str = content.split('"')[1]
                        data_list = data_str.split(',')

                        if len(data_list) >= 32:
                            # 解析数据
                            result = {
                                'symbol': symbol,
                                'name': data_list[0],
                                'open': float(data_list[1]) if data_list[1] else 0,
                                'pre_close': float(data_list[2]) if data_list[2] else 0,
                                'price': float(data_list[3]) if data_list[3] else 0,
                                'high': float(data_list[4]) if data_list[4] else 0,
                                'low': float(data_list[5]) if data_list[5] else 0,
                                'bid': float(data_list[6]) if data_list[6] else 0,
                                'ask': float(data_list[7]) if data_list[7] else 0,
                                'volume': int(data_list[8]) if data_list[8] else 0,
                                'amount': float(data_list[9]) if data_list[9] else 0,
                                'date': data_list[30],
                                'time': data_list[31],
                            }

                            # 计算涨跌幅
                            if result['pre_close'] > 0:
                                result['change'] = result['price'] - result['pre_close']
                                result['change_pct'] = (result['change'] / result['pre_close']) * 100
                            else:
                                result['change'] = 0
                                result['change_pct'] = 0

                            # 添加时间戳
                            result['timestamp'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

                            logger.debug(f"获取 {symbol} 行情成功: {result['price']}")
                            return result

                logger.warning(f"获取 {symbol} 行情失败: 响应异常")

            except Exception as e:
                logger.warning(f"获取 {symbol} 行情失败 (尝试 {attempt + 1}/{self.retry_times}): {e}")
                if attempt < self.retry_times - 1:
                    time.sleep(1)  # 重试前等待1秒

        logger.error(f"获取 {symbol} 行情失败: 已达最大重试次数")
        return None

    def get_multiple_quotes(self, symbols: List[str]) -> Dict[str, Dict]:
        """
        批量获取多只股票实时行情

        参数:
            symbols: 股票代码列表

        返回:
            {symbol: quote_data} 字典
        """
        logger.info(f"批量获取 {len(symbols)} 只股票行情")

        # 转换代码格式
        sina_symbols = [self.convert_symbol(s) for s in symbols]

        # 新浪API支持一次请求多只股票
        symbol_str = ','.join(sina_symbols)
        url = f"{self.base_url}{symbol_str}"

        results = {}

        for attempt in range(self.retry_times):
            try:
                response = requests.get(url, headers=self.headers, timeout=self.timeout)
                response.encoding = 'gbk'

                if response.status_code == 200:
                    # 解析每一行数据
                    for line in response.text.split('\n'):
                        if 'var hq_str_' in line and '""' not in line:
                            # 提取股票代码
                            sina_symbol = line.split('_')[2].split('=')[0]

                            # 找到原始symbol
                            original_symbol = None
                            for i, s in enumerate(sina_symbols):
                                if s == sina_symbol:
                                    original_symbol = symbols[i]
                                    break

                            if original_symbol:
                                # 解析数据
                                data_str = line.split('"')[1]
                                data_list = data_str.split(',')

                                if len(data_list) >= 32:
                                    result = {
                                        'symbol': original_symbol,
                                        'name': data_list[0],
                                        'price': float(data_list[3]) if data_list[3] else 0,
                                        'pre_close': float(data_list[2]) if data_list[2] else 0,
                                        'open': float(data_list[1]) if data_list[1] else 0,
                                        'high': float(data_list[4]) if data_list[4] else 0,
                                        'low': float(data_list[5]) if data_list[5] else 0,
                                        'volume': int(data_list[8]) if data_list[8] else 0,
                                        'amount': float(data_list[9]) if data_list[9] else 0,
                                        'date': data_list[30],
                                        'time': data_list[31],
                                    }

                                    # 计算涨跌幅
                                    if result['pre_close'] > 0:
                                        result['change_pct'] = ((result['price'] - result['pre_close']) / result['pre_close']) * 100
                                    else:
                                        result['change_pct'] = 0

                                    results[original_symbol] = result

                    logger.info(f"批量获取成功: {len(results)}/{len(symbols)} 只股票")
                    return results

            except Exception as e:
                logger.warning(f"批量获取失败 (尝试 {attempt + 1}/{self.retry_times}): {e}")
                if attempt < self.retry_times - 1:
                    time.sleep(1)

        logger.error(f"批量获取失败: 已达最大重试次数")
        return results

    def get_current_price(self, symbol: str) -> Optional[float]:
        """
        快速获取当前价格

        参数:
            symbol: 股票代码

        返回:
            当前价格，失败返回None
        """
        quote = self.get_realtime_quote(symbol)
        if quote:
            return quote['price']
        return None


# 便捷函数
def get_realtime_quote(symbol: str) -> Optional[Dict]:
    """
    获取实时行情（便捷函数）

    参数:
        symbol: 股票代码

    返回:
        行情数据字典
    """
    fetcher = SinaDataFetcher()
    return fetcher.get_realtime_quote(symbol)


def get_current_price(symbol: str) -> Optional[float]:
    """
    获取当前价格（便捷函数）

    参数:
        symbol: 股票代码

    返回:
        当前价格
    """
    fetcher = SinaDataFetcher()
    return fetcher.get_current_price(symbol)


def get_multiple_quotes(symbols: List[str]) -> Dict[str, Dict]:
    """
    批量获取行情（便捷函数）

    参数:
        symbols: 股票代码列表

    返回:
        {symbol: quote_data} 字典
    """
    fetcher = SinaDataFetcher()
    return fetcher.get_multiple_quotes(symbols)


# 测试代码
if __name__ == '__main__':
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    print("=" * 70)
    print("新浪财经数据获取模块测试")
    print("=" * 70)

    # 测试1: 获取单只股票
    print("\n[测试1] 获取单只股票行情")
    print("-" * 70)

    quote = get_realtime_quote('600000.SH')
    if quote:
        print(f"股票: {quote['name']} ({quote['symbol']})")
        print(f"当前价格: {quote['price']:.2f}")
        print(f"涨跌幅: {quote['change_pct']:.2f}%")
        print(f"成交量: {quote['volume']:,}")
        print(f"更新时间: {quote['date']} {quote['time']}")

    # 测试2: 批量获取
    print("\n[测试2] 批量获取多只股票")
    print("-" * 70)

    symbols = ['600000.SH', '600036.SH', '000001.SZ', '510300.SH']
    quotes = get_multiple_quotes(symbols)

    for symbol, quote in quotes.items():
        print(f"{quote['name']:10s} {quote['price']:8.2f} {quote['change_pct']:+6.2f}%")

    # 测试3: 快速获取价格
    print("\n[测试3] 快速获取价格")
    print("-" * 70)

    price = get_current_price('510300.SH')
    if price:
        print(f"沪深300ETF当前价格: {price:.3f}")

    print("\n" + "=" * 70)
    print("测试完成")
    print("=" * 70)
