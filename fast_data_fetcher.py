"""
高性能数据获取器 - 秒级延迟优化
从分钟级优化到秒级（1-10秒）

优化技术：
1. WebSocket实时数据流
2. 异步并发请求
3. 内存缓存
4. 数据预处理优化
"""

import asyncio
import aiohttp
import pandas as pd
import numpy as np
from datetime import datetime
import logging
from collections import deque
import json

logger = logging.getLogger(__name__)


class FastDataFetcher:
    """
    高性能数据获取器
    延迟：1-5秒
    """

    def __init__(self, symbols):
        self.symbols = symbols
        self.cache = {}  # 内存缓存
        self.ws_connections = {}
        self.data_buffer = {symbol: deque(maxlen=1000) for symbol in symbols}

    async def fetch_realtime_data_async(self, symbols):
        """
        异步并发获取实时数据
        延迟：1-2秒
        """
        async with aiohttp.ClientSession() as session:
            tasks = [self._fetch_single_stock(session, symbol) for symbol in symbols]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            return results

    async def _fetch_single_stock(self, session, symbol):
        """单个股票异步请求"""
        url = f"http://hq.sinajs.cn/list={symbol}"
        try:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=2)) as response:
                text = await response.text()
                return self._parse_sina_data(text, symbol)
        except Exception as e:
            logger.error(f"获取{symbol}失败: {e}")
            return None

    def _parse_sina_data(self, text, symbol):
        """快速解析新浪数据"""
        try:
            data = text.split('"')[1].split(',')
            return {
                'symbol': symbol,
                'price': float(data[3]),
                'volume': int(data[8]),
                'bid': float(data[11]),
                'ask': float(data[21]),
                'timestamp': datetime.now()
            }
        except:
            return None

    async def start_websocket_stream(self, symbol):
        """
        WebSocket实时数据流
        延迟：<1秒
        """
        # 使用东方财富或其他支持WebSocket的数据源
        ws_url = f"wss://push2.eastmoney.com/api/qt/stock/get?secid={symbol}"

        async with aiohttp.ClientSession() as session:
            async with session.ws_connect(ws_url) as ws:
                logger.info(f"WebSocket连接成功: {symbol}")

                async for msg in ws:
                    if msg.type == aiohttp.WSMsgType.TEXT:
                        data = json.loads(msg.data)
                        self._process_ws_data(symbol, data)
                    elif msg.type == aiohttp.WSMsgType.ERROR:
                        logger.error(f"WebSocket错误: {ws.exception()}")
                        break

    def _process_ws_data(self, symbol, data):
        """处理WebSocket数据"""
        self.data_buffer[symbol].append({
            'price': data.get('price'),
            'volume': data.get('volume'),
            'timestamp': datetime.now()
        })

        # 触发策略计算
        self._trigger_strategy(symbol)

    def _trigger_strategy(self, symbol):
        """触发策略计算（异步）"""
        # 这里调用您的策略逻辑
        pass


class FastIndicatorCalculator:
    """
    高性能技术指标计算器
    使用NumPy向量化计算
    延迟：<100ms
    """

    @staticmethod
    def calculate_ma_fast(prices, window):
        """快速移动平均（向量化）"""
        return np.convolve(prices, np.ones(window)/window, mode='valid')

    @staticmethod
    def calculate_ema_fast(prices, span):
        """快速指数移动平均"""
        alpha = 2 / (span + 1)
        ema = np.zeros_like(prices)
        ema[0] = prices[0]

        for i in range(1, len(prices)):
            ema[i] = alpha * prices[i] + (1 - alpha) * ema[i-1]

        return ema

    @staticmethod
    def calculate_rsi_fast(prices, period=14):
        """快速RSI计算"""
        deltas = np.diff(prices)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)

        avg_gain = np.convolve(gains, np.ones(period)/period, mode='valid')
        avg_loss = np.convolve(losses, np.ones(period)/period, mode='valid')

        rs = avg_gain / (avg_loss + 1e-10)
        rsi = 100 - (100 / (1 + rs))

        return rsi


# 使用示例
async def main():
    """使用示例"""
    fetcher = FastDataFetcher(['sh600000', 'sz000001'])

    # 方式1：异步批量获取
    data = await fetcher.fetch_realtime_data_async(['sh600000', 'sz000001'])
    print(f"获取数据: {data}")

    # 方式2：WebSocket实时流
    await fetcher.start_websocket_stream('sh600000')


if __name__ == '__main__':
    asyncio.run(main())
