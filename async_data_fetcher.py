"""
异步数据获取模块 - 使用aiohttp批量获取股票数据
功能：
1. 异步HTTP请求，减少阻塞
2. 并发获取多只股票数据
3. 自动重试机制
4. 连接池管理
"""

import asyncio
import aiohttp
import pandas as pd
from datetime import datetime, timedelta
import logging
from typing import List, Dict, Optional
import time

import config

# 配置日志
logger = logging.getLogger(__name__)


class AsyncTushareDataFetcher:
    """异步Tushare数据获取器"""

    def __init__(self, token=None, max_concurrent=10):
        """
        初始化

        参数:
            token: Tushare API Token
            max_concurrent: 最大并发请求数
        """
        self.token = token or config.TUSHARE_TOKEN
        self.api_url = 'http://api.tushare.pro'
        self.max_concurrent = max_concurrent
        self.semaphore = asyncio.Semaphore(max_concurrent)

        logger.info(f"异步Tushare数据获取器初始化 (最大并发: {max_concurrent})")

    async def _fetch_with_retry(self, session: aiohttp.ClientSession,
                                ts_code: str, start_date: str, end_date: str,
                                max_retries: int = 3) -> Optional[pd.DataFrame]:
        """
        带重试的异步数据获取

        参数:
            session: aiohttp会话
            ts_code: 股票代码
            start_date: 开始日期
            end_date: 结束日期
            max_retries: 最大重试次数

        返回:
            DataFrame或None
        """
        for attempt in range(max_retries):
            try:
                async with self.semaphore:  # 限制并发数
                    # 构建请求参数
                    params = {
                        'api_name': 'daily',
                        'token': self.token,
                        'params': {
                            'ts_code': ts_code,
                            'start_date': start_date,
                            'end_date': end_date
                        },
                        'fields': 'ts_code,trade_date,open,high,low,close,vol,amount,pct_chg'
                    }

                    # 发送异步请求
                    async with session.post(self.api_url, json=params, timeout=aiohttp.ClientTimeout(total=10)) as response:
                        if response.status == 200:
                            data = await response.json()

                            if data.get('code') == 0 and data.get('data'):
                                # 转换为DataFrame
                                df = pd.DataFrame(data['data']['items'],
                                                columns=data['data']['fields'])

                                if len(df) > 0:
                                    # 数据处理
                                    df['trade_date'] = pd.to_datetime(df['trade_date'])
                                    df.set_index('trade_date', inplace=True)
                                    df.sort_index(inplace=True)

                                    # 转换数据类型
                                    for col in ['open', 'high', 'low', 'close', 'vol', 'amount', 'pct_chg']:
                                        if col in df.columns:
                                            df[col] = pd.to_numeric(df[col], errors='coerce')

                                    logger.debug(f"✓ {ts_code}: 获取{len(df)}条数据")
                                    return df
                                else:
                                    logger.warning(f"⚠ {ts_code}: 数据为空")
                                    return None
                            else:
                                error_msg = data.get('msg', 'Unknown error')
                                logger.warning(f"⚠ {ts_code}: API错误 - {error_msg}")

                        else:
                            logger.warning(f"⚠ {ts_code}: HTTP {response.status}")

            except asyncio.TimeoutError:
                logger.warning(f"⚠ {ts_code}: 超时 (尝试 {attempt + 1}/{max_retries})")
            except Exception as e:
                logger.warning(f"⚠ {ts_code}: 错误 - {e} (尝试 {attempt + 1}/{max_retries})")

            # 重试前等待
            if attempt < max_retries - 1:
                await asyncio.sleep(1 * (attempt + 1))

        logger.error(f"✗ {ts_code}: 获取失败（已重试{max_retries}次）")
        return None

    async def fetch_multiple_stocks(self, ts_codes: List[str],
                                    start_date: str = None,
                                    end_date: str = None,
                                    days: int = 60) -> Dict[str, pd.DataFrame]:
        """
        批量异步获取多只股票数据

        参数:
            ts_codes: 股票代码列表
            start_date: 开始日期
            end_date: 结束日期
            days: 天数（如果未指定日期）

        返回:
            {股票代码: DataFrame} 字典
        """
        # 处理日期
        if end_date is None:
            end_date = datetime.now().strftime('%Y%m%d')
        if start_date is None:
            start_date = (datetime.now() - timedelta(days=days)).strftime('%Y%m%d')

        logger.info(f"开始批量获取 {len(ts_codes)} 只股票数据")
        logger.info(f"日期范围: {start_date} - {end_date}")
        logger.info(f"最大并发: {self.max_concurrent}")

        start_time = time.time()

        # 创建异步会话
        connector = aiohttp.TCPConnector(limit=self.max_concurrent, limit_per_host=self.max_concurrent)
        async with aiohttp.ClientSession(connector=connector) as session:
            # 创建所有任务
            tasks = [
                self._fetch_with_retry(session, ts_code, start_date, end_date)
                for ts_code in ts_codes
            ]

            # 并发执行所有任务
            results = await asyncio.gather(*tasks, return_exceptions=True)

        # 处理结果
        stock_data = {}
        success_count = 0
        failed_count = 0

        for ts_code, result in zip(ts_codes, results):
            if isinstance(result, Exception):
                logger.error(f"✗ {ts_code}: 异常 - {result}")
                failed_count += 1
            elif result is not None:
                stock_data[ts_code] = result
                success_count += 1
            else:
                failed_count += 1

        elapsed_time = time.time() - start_time

        # 统计信息
        logger.info("=" * 60)
        logger.info(f"批量获取完成")
        logger.info(f"总数: {len(ts_codes)} 只")
        logger.info(f"成功: {success_count} 只")
        logger.info(f"失败: {failed_count} 只")
        logger.info(f"耗时: {elapsed_time:.2f} 秒")
        logger.info(f"平均: {elapsed_time/len(ts_codes):.2f} 秒/只")
        logger.info("=" * 60)

        return stock_data

    async def fetch_stock_pool_data(self, pool_type: str = 'hs300',
                                   pool_size: int = 50,
                                   days: int = 60) -> Dict[str, pd.DataFrame]:
        """
        获取股票池数据

        参数:
            pool_type: 股票池类型
            pool_size: 股票数量
            days: 天数

        返回:
            {股票代码: DataFrame} 字典
        """
        # 获取股票池
        from tushare_data import TushareDataFetcher
        fetcher = TushareDataFetcher()
        stock_list = fetcher.get_stock_pool(pool_type=pool_type)

        if not stock_list:
            logger.error("获取股票池失败")
            return {}

        # 限制数量
        stock_list = stock_list[:pool_size]

        # 批量获取数据
        return await self.fetch_multiple_stocks(stock_list, days=days)


class AsyncStockSelector:
    """异步选股器 - 使用异步数据获取"""

    def __init__(self, max_concurrent: int = 10):
        """
        初始化

        参数:
            max_concurrent: 最大并发数
        """
        self.fetcher = AsyncTushareDataFetcher(max_concurrent=max_concurrent)
        logger.info("异步选股器初始化")

    async def select_stocks_async(self, pool_size: int = 50,
                                  min_score: int = 30) -> List[Dict]:
        """
        异步选股

        参数:
            pool_size: 股票池大小
            min_score: 最低得分

        返回:
            符合条件的股票列表
        """
        logger.info("=" * 60)
        logger.info("开始异步选股")
        logger.info(f"股票池: {pool_size} 只")
        logger.info(f"最低得分: {min_score}")
        logger.info("=" * 60)

        # 批量获取数据
        stock_data = await self.fetcher.fetch_stock_pool_data(
            pool_type='hs300',
            pool_size=pool_size,
            days=60
        )

        if not stock_data:
            logger.error("未获取到股票数据")
            return []

        # 分析股票
        results = []
        for ts_code, df in stock_data.items():
            try:
                # 计算指标
                indicators = self._calculate_indicators(df)
                score = self._calculate_score(indicators)

                if score >= min_score:
                    result = {
                        'code': ts_code,
                        'name': ts_code.split('.')[0],
                        'close': float(df['close'].iloc[-1]),
                        'pct_chg': float(df['pct_chg'].iloc[-1]) if 'pct_chg' in df.columns else 0,
                        'total_score': score,
                        'indicators': indicators
                    }
                    results.append(result)
                    logger.info(f"✓ {ts_code}: 得分 {score}")

            except Exception as e:
                logger.error(f"✗ {ts_code}: 分析失败 - {e}")

        # 排序
        results.sort(key=lambda x: x['total_score'], reverse=True)

        logger.info("=" * 60)
        logger.info(f"选股完成: {len(results)} 只符合条件")
        logger.info("=" * 60)

        return results

    def _calculate_indicators(self, df: pd.DataFrame) -> Dict:
        """计算技术指标"""
        indicators = {}

        try:
            # 均线
            df['ma5'] = df['close'].rolling(window=5).mean()
            df['ma10'] = df['close'].rolling(window=10).mean()
            df['ma20'] = df['close'].rolling(window=20).mean()

            # MACD
            ema12 = df['close'].ewm(span=12, adjust=False).mean()
            ema26 = df['close'].ewm(span=26, adjust=False).mean()
            df['macd'] = ema12 - ema26
            df['signal'] = df['macd'].ewm(span=9, adjust=False).mean()

            # RSI
            delta = df['close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / loss
            df['rsi'] = 100 - (100 / (1 + rs))

            latest = df.iloc[-1]
            prev = df.iloc[-2]

            # 信号
            indicators['ma_golden_cross'] = bool(latest['ma5'] > latest['ma10'] > latest['ma20'])
            indicators['macd_golden_cross'] = bool(latest['macd'] > latest['signal'] and prev['macd'] <= prev['signal'])
            indicators['rsi_oversold'] = bool(latest['rsi'] < 30)

        except Exception as e:
            logger.error(f"计算指标失败: {e}")

        return indicators

    def _calculate_score(self, indicators: Dict) -> int:
        """计算得分"""
        score = 0

        if indicators.get('ma_golden_cross'):
            score += 20
        if indicators.get('macd_golden_cross'):
            score += 20
        if indicators.get('rsi_oversold'):
            score += 15

        return score


# 同步包装函数
def fetch_multiple_stocks_sync(ts_codes: List[str], **kwargs) -> Dict[str, pd.DataFrame]:
    """
    同步版本的批量获取（包装异步函数）

    参数:
        ts_codes: 股票代码列表
        **kwargs: 其他参数

    返回:
        {股票代码: DataFrame} 字典
    """
    fetcher = AsyncTushareDataFetcher()
    return asyncio.run(fetcher.fetch_multiple_stocks(ts_codes, **kwargs))


def select_stocks_async_sync(pool_size: int = 50, min_score: int = 30) -> List[Dict]:
    """
    同步版本的异步选股（包装异步函数）

    参数:
        pool_size: 股票池大小
        min_score: 最低得分

    返回:
        符合条件的股票列表
    """
    selector = AsyncStockSelector()
    return asyncio.run(selector.select_stocks_async(pool_size, min_score))


# 性能对比测试
async def performance_test(stock_count: int = 20):
    """
    性能对比测试

    参数:
        stock_count: 测试股票数量
    """
    from tushare_data import TushareDataFetcher

    # 获取测试股票列表
    fetcher = TushareDataFetcher()
    stock_list = fetcher.get_stock_pool(pool_type='hs300')[:stock_count]

    print("=" * 60)
    print(f"性能对比测试 - {stock_count}只股票")
    print("=" * 60)

    # 测试1: 同步方式
    print("\n测试1: 同步方式")
    start_time = time.time()
    sync_results = {}
    for ts_code in stock_list:
        try:
            df = fetcher.fetch_stock_data(ts_code, days=60)
            if df is not None:
                sync_results[ts_code] = df
        except Exception as e:
            pass
    sync_time = time.time() - start_time
    print(f"耗时: {sync_time:.2f} 秒")
    print(f"成功: {len(sync_results)} 只")

    # 测试2: 异步方式
    print("\n测试2: 异步方式")
    start_time = time.time()
    async_fetcher = AsyncTushareDataFetcher(max_concurrent=10)
    async_results = await async_fetcher.fetch_multiple_stocks(stock_list, days=60)
    async_time = time.time() - start_time
    print(f"耗时: {async_time:.2f} 秒")
    print(f"成功: {len(async_results)} 只")

    # 对比
    print("\n" + "=" * 60)
    print("性能对比")
    print("=" * 60)
    print(f"同步方式: {sync_time:.2f} 秒")
    print(f"异步方式: {async_time:.2f} 秒")
    if sync_time > 0:
        speedup = sync_time / async_time
        print(f"加速比: {speedup:.2f}x")
        print(f"时间节省: {(sync_time - async_time):.2f} 秒 ({(1 - async_time/sync_time)*100:.1f}%)")


if __name__ == '__main__':
    # 测试异步获取
    print("测试异步数据获取\n")

    # 示例1: 批量获取
    async def test_batch():
        fetcher = AsyncTushareDataFetcher(max_concurrent=10)
        stock_codes = ['600000.SH', '600036.SH', '601318.SH', '000001.SZ', '000002.SZ']
        results = await fetcher.fetch_multiple_stocks(stock_codes, days=30)
        print(f"\n获取到 {len(results)} 只股票数据")
        for code, df in results.items():
            print(f"{code}: {len(df)} 条记录")

    # 示例2: 异步选股
    async def test_selection():
        selector = AsyncStockSelector(max_concurrent=10)
        results = await selector.select_stocks_async(pool_size=20, min_score=20)
        print(f"\n选出 {len(results)} 只股票")
        for i, stock in enumerate(results[:5], 1):
            print(f"{i}. {stock['code']}: {stock['total_score']}分")

    # 运行测试
    print("\n1. 批量获取测试")
    asyncio.run(test_batch())

    print("\n2. 异步选股测试")
    asyncio.run(test_selection())

    print("\n3. 性能对比测试")
    asyncio.run(performance_test(stock_count=10))
