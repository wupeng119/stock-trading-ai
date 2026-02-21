"""
文件: src/data_collectors/financial_data.py
目标: 整合原系统的483GB数据 + Tushare API + 新浪实时行情
要求: 支持异步批量获取，增加资金流向指标
版本: v2.0 - 集成FastDataLoader
"""

import asyncio
import pandas as pd
import numpy as np
import tushare as ts
from typing import List, Dict, Optional
import aiohttp
import logging
from pathlib import Path
import sys

# 添加项目根目录到路径
sys.path.append(str(Path(__file__).parent.parent.parent))

from fast_data_loader import FastDataLoader

logger = logging.getLogger(__name__)

class EnhancedFinancialDataCollector:
    def __init__(self,
                 local_data_root: str = r'D:\BaiduNetdiskDownload\A股分时数据\A股_分时数据_沪深',
                 use_cache: bool = True,
                 tushare_token: Optional[str] = None):
        """
        初始化增强金融数据采集器

        参数:
            local_data_root: 本地483GB数据根目录
            use_cache: 是否使用缓存
            tushare_token: Tushare API token
        """
        # 初始化FastDataLoader（使用阶段1的快速加载器）
        self.fast_loader = FastDataLoader(local_data_root)

        # 初始化Tushare
        if tushare_token:
            ts.set_token(tushare_token)
        self.ts_pro = ts.pro_api()

        self.cache_enabled = use_cache

        logger.info("=" * 80)
        logger.info("初始化增强金融数据采集器")
        logger.info(f"本地数据根目录: {local_data_root}")
        logger.info(f"缓存启用: {use_cache}")
        logger.info("=" * 80)

    async def get_multi_dimension_data(self,
                                      stock_code: str,
                                      start_date: str,
                                      end_date: str,
                                      use_local: bool = True) -> pd.DataFrame:
        """
        获取多维度金融数据

        参数:
            stock_code: 股票代码
            start_date: 开始日期
            end_date: 结束日期
            use_local: 是否优先使用本地数据

        返回:
            包含多维度特征的DataFrame
        """
        logger.info(f"获取多维度数据: {stock_code}, {start_date} - {end_date}")

        try:
            # 1. 基础交易数据
            if use_local:
                # 优先使用本地483GB数据（快速加载）
                basic_data = await self.get_local_price_data(stock_code, start_date, end_date)
            else:
                # 使用Tushare API
                basic_data = await self.get_basic_price_data(stock_code, start_date, end_date)

            if basic_data.empty:
                logger.warning(f"未获取到基础数据: {stock_code}")
                return pd.DataFrame()

            # 2. 资金流向数据
            money_flow = await self.get_money_flow_data(stock_code, start_date, end_date)

            # 3. 波动率指标
            volatility_features = await self.calculate_volatility_indicators(basic_data)

            # 4. 技术指标
            technical_features = await self.calculate_technical_indicators(basic_data)

            # 5. 合并所有特征
            combined_data = basic_data.copy()

            # 合并资金流向
            if not money_flow.empty:
                combined_data = combined_data.join(money_flow, how='left')

            # 合并波动率指标
            if not volatility_features.empty:
                combined_data = combined_data.join(volatility_features, how='left')

            # 合并技术指标
            if not technical_features.empty:
                combined_data = combined_data.join(technical_features, how='left')

            # 填充缺失值
            combined_data = combined_data.fillna(method='ffill').fillna(0)

            logger.info(f"数据获取完成，特征数: {len(combined_data.columns)}, 数据点: {len(combined_data)}")

            return combined_data

        except Exception as e:
            logger.error(f"获取多维度数据失败: {e}")
            import traceback
            traceback.print_exc()
            return pd.DataFrame()

    async def get_local_price_data(self,
                                   stock_code: str,
                                   start_date: str,
                                   end_date: str) -> pd.DataFrame:
        """
        从本地483GB数据加载价格数据（使用FastDataLoader）

        参数:
            stock_code: 股票代码
            start_date: 开始日期
            end_date: 结束日期

        返回:
            价格数据DataFrame
        """
        logger.info(f"从本地数据加载: {stock_code}")

        try:
            # 解析日期
            start_year = int(start_date[:4])
            end_year = int(end_date[:4])
            years = list(range(start_year, end_year + 1))

            # 使用FastDataLoader快速加载
            # 注意：这里加载60分钟数据，可以根据需要调整
            data = self.fast_loader.load_intraday_data_fast(
                timeframe='60分钟',
                years=years,
                max_stocks=500  # 加载更多股票以确保包含目标股票
            )

            if data.empty:
                logger.warning("本地数据为空")
                return pd.DataFrame()

            # 筛选目标股票
            # 处理股票代码格式（可能需要转换）
            stock_code_clean = stock_code.replace('sh', '').replace('sz', '')
            data_filtered = data[data['代码'].str.contains(stock_code_clean)]

            if data_filtered.empty:
                logger.warning(f"本地数据中未找到股票: {stock_code}")
                return pd.DataFrame()

            # 转换为标准格式
            df = data_filtered.copy()

            # 重命名列以匹配标准格式
            column_mapping = {
                '日期': 'trade_date',
                '开盘': 'open',
                '最高': 'high',
                '最低': 'low',
                '收盘': 'close',
                '成交量': 'volume',
                '成交额': 'amount'
            }

            for old_col, new_col in column_mapping.items():
                if old_col in df.columns:
                    df[new_col] = df[old_col]

            # 设置日期索引
            if 'trade_date' in df.columns:
                df['trade_date'] = pd.to_datetime(df['trade_date'])
                df = df.set_index('trade_date')

            # 确保索引是DatetimeIndex
            if not isinstance(df.index, pd.DatetimeIndex):
                df.index = pd.to_datetime(df.index)

            # 筛选日期范围
            start_dt = pd.to_datetime(start_date)
            end_dt = pd.to_datetime(end_date)
            df = df.loc[(df.index >= start_dt) & (df.index <= end_dt)]

            # 计算基础指标
            df = self._calculate_basic_indicators(df)

            logger.info(f"本地数据加载成功，数据点: {len(df)}")

            return df

        except Exception as e:
            logger.error(f"本地数据加载失败: {e}")
            import traceback
            traceback.print_exc()
            return pd.DataFrame()

    async def get_basic_price_data(self,
                                   stock_code: str,
                                   start_date: str,
                                   end_date: str) -> pd.DataFrame:
        """
        从Tushare API获取基础价格数据

        参数:
            stock_code: 股票代码
            start_date: 开始日期 (YYYYMMDD)
            end_date: 结束日期 (YYYYMMDD)

        返回:
            价格数据DataFrame
        """
        logger.info(f"从Tushare获取数据: {stock_code}")

        try:
            # 调用Tushare API
            df = self.ts_pro.daily(
                ts_code=stock_code,
                start_date=start_date.replace('-', ''),
                end_date=end_date.replace('-', '')
            )

            if df.empty:
                logger.warning(f"Tushare未返回数据: {stock_code}")
                return pd.DataFrame()

            # 设置日期索引
            df['trade_date'] = pd.to_datetime(df['trade_date'])
            df = df.set_index('trade_date')
            df = df.sort_index()

            # 计算基础指标
            df = self._calculate_basic_indicators(df)

            logger.info(f"Tushare数据获取成功，数据点: {len(df)}")

            return df

        except Exception as e:
            logger.error(f"Tushare数据获取失败: {e}")
            return pd.DataFrame()

    def _calculate_basic_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算基础指标"""

        # 涨跌幅
        if 'pct_chg' in df.columns:
            df['涨跌幅'] = df['pct_chg'] / 100
        else:
            df['涨跌幅'] = df['close'].pct_change()

        # 换手率归一化
        if 'turnover_rate' in df.columns:
            max_turnover = df['turnover_rate'].max()
            if max_turnover > 0:
                df['换手率_归一化'] = df['turnover_rate'] / max_turnover
            else:
                df['换手率_归一化'] = 0

        # 移动平均线
        df['MA5'] = df['close'].rolling(window=5).mean()
        df['MA10'] = df['close'].rolling(window=10).mean()
        df['MA20'] = df['close'].rolling(window=20).mean()
        df['MA60'] = df['close'].rolling(window=60).mean()

        return df

    async def get_money_flow_data(self,
                                  stock_code: str,
                                  start_date: str,
                                  end_date: str) -> pd.DataFrame:
        """
        获取资金流向数据

        参数:
            stock_code: 股票代码
            start_date: 开始日期
            end_date: 结束日期

        返回:
            资金流向DataFrame
        """
        logger.info(f"获取资金流向数据: {stock_code}")

        try:
            # 使用Tushare资金流向接口
            money_flow = self.ts_pro.moneyflow(
                ts_code=stock_code,
                start_date=start_date.replace('-', ''),
                end_date=end_date.replace('-', '')
            )

            if money_flow.empty:
                logger.warning(f"未获取到资金流向数据: {stock_code}")
                return pd.DataFrame()

            # 设置日期索引
            money_flow['trade_date'] = pd.to_datetime(money_flow['trade_date'])
            money_flow = money_flow.set_index('trade_date')

            # 计算主力资金占比
            if 'buy_lg_amount' in money_flow.columns and 'amount' in money_flow.columns:
                money_flow['主力资金占比'] = money_flow['buy_lg_amount'] / (money_flow['amount'] + 1e-10)

            # 计算净流入
            if 'buy_lg_amount' in money_flow.columns and 'sell_lg_amount' in money_flow.columns:
                money_flow['主力净流入'] = money_flow['buy_lg_amount'] - money_flow['sell_lg_amount']

            logger.info(f"资金流向数据获取成功，数据点: {len(money_flow)}")

            return money_flow[['主力资金占比', '主力净流入']]

        except Exception as e:
            logger.warning(f"资金流向数据获取失败: {e}")
            return pd.DataFrame()

    async def calculate_volatility_indicators(self,
                                             price_data: pd.DataFrame) -> pd.DataFrame:
        """
        计算波动率指标

        参数:
            price_data: 价格数据

        返回:
            波动率指标DataFrame
        """
        logger.info("计算波动率指标...")

        try:
            df = pd.DataFrame(index=price_data.index)

            # 1. 布林带 (BOLL)
            ma20 = price_data['close'].rolling(window=20).mean()
            std20 = price_data['close'].rolling(window=20).std()
            df['BOLL_upper'] = ma20 + 2 * std20
            df['BOLL_lower'] = ma20 - 2 * std20
            df['BOLL_width'] = (df['BOLL_upper'] - df['BOLL_lower']) / ma20

            # 2. ATR (平均真实波幅)
            high_low = price_data['high'] - price_data['low']
            high_close = abs(price_data['high'] - price_data['close'].shift())
            low_close = abs(price_data['low'] - price_data['close'].shift())

            tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
            df['ATR'] = tr.rolling(window=14).mean()
            df['ATR_ratio'] = df['ATR'] / price_data['close']

            # 3. 日收益率标准差
            daily_return = price_data['close'].pct_change()
            df['return_std_20'] = daily_return.rolling(window=20).std()
            df['return_std_60'] = daily_return.rolling(window=60).std()

            # 4. 历史波动率 (HV)
            df['HV_20'] = daily_return.rolling(window=20).std() * np.sqrt(252)
            df['HV_60'] = daily_return.rolling(window=60).std() * np.sqrt(252)

            logger.info("波动率指标计算完成")

            return df

        except Exception as e:
            logger.error(f"波动率指标计算失败: {e}")
            return pd.DataFrame()

    async def calculate_technical_indicators(self,
                                            price_data: pd.DataFrame) -> pd.DataFrame:
        """
        计算技术指标

        参数:
            price_data: 价格数据

        返回:
            技术指标DataFrame
        """
        logger.info("计算技术指标...")

        try:
            df = pd.DataFrame(index=price_data.index)

            # 1. MACD
            ema12 = price_data['close'].ewm(span=12, adjust=False).mean()
            ema26 = price_data['close'].ewm(span=26, adjust=False).mean()
            df['MACD'] = ema12 - ema26
            df['MACD_signal'] = df['MACD'].ewm(span=9, adjust=False).mean()
            df['MACD_hist'] = df['MACD'] - df['MACD_signal']

            # 2. RSI
            delta = price_data['close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / (loss + 1e-10)
            df['RSI'] = 100 - (100 / (1 + rs))

            # 3. KDJ
            low_min = price_data['low'].rolling(window=9).min()
            high_max = price_data['high'].rolling(window=9).max()
            rsv = (price_data['close'] - low_min) / (high_max - low_min + 1e-10) * 100
            df['K'] = rsv.ewm(com=2, adjust=False).mean()
            df['D'] = df['K'].ewm(com=2, adjust=False).mean()
            df['J'] = 3 * df['K'] - 2 * df['D']

            # 4. CCI
            tp = (price_data['high'] + price_data['low'] + price_data['close']) / 3
            ma_tp = tp.rolling(window=20).mean()
            md = tp.rolling(window=20).apply(lambda x: np.abs(x - x.mean()).mean())
            df['CCI'] = (tp - ma_tp) / (0.015 * md + 1e-10)

            # 5. OBV (能量潮)
            obv = (np.sign(price_data['close'].diff()) * price_data['volume']).fillna(0).cumsum()
            df['OBV'] = obv
            df['OBV_ma'] = obv.rolling(window=20).mean()

            logger.info("技术指标计算完成")

            return df

        except Exception as e:
            logger.error(f"技术指标计算失败: {e}")
            return pd.DataFrame()

    async def batch_get_data(self,
                            stock_codes: List[str],
                            start_date: str,
                            end_date: str,
                            use_local: bool = True,
                            max_concurrent: int = 10) -> Dict[str, pd.DataFrame]:
        """
        批量获取多只股票数据（异步并发）

        参数:
            stock_codes: 股票代码列表
            start_date: 开始日期
            end_date: 结束日期
            use_local: 是否使用本地数据
            max_concurrent: 最大并发数

        返回:
            股票代码到数据的字典
        """
        logger.info(f"批量获取数据，股票数: {len(stock_codes)}, 并发数: {max_concurrent}")

        results = {}

        # 创建信号量限制并发数
        semaphore = asyncio.Semaphore(max_concurrent)

        async def fetch_with_semaphore(code):
            async with semaphore:
                data = await self.get_multi_dimension_data(code, start_date, end_date, use_local)
                return code, data

        # 并发获取所有股票数据
        tasks = [fetch_with_semaphore(code) for code in stock_codes]
        completed = await asyncio.gather(*tasks, return_exceptions=True)

        # 整理结果
        for result in completed:
            if isinstance(result, tuple):
                code, data = result
                if not data.empty:
                    results[code] = data
            else:
                logger.error(f"获取数据异常: {result}")

        logger.info(f"批量获取完成，成功: {len(results)}/{len(stock_codes)}")

        return results
