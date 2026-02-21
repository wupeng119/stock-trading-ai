"""
文件: src/data_collectors/sentiment_data.py
目标: 采集市场情绪数据（新闻、社交媒体、研报、搜索热度）
要求: 支持情感分析，计算情绪指标
版本: v1.0
"""

import pandas as pd
import numpy as np
import tushare as ts
from typing import Dict, List, Optional
import logging
from datetime import datetime, timedelta
import requests
from bs4 import BeautifulSoup
import jieba
import re

logger = logging.getLogger(__name__)

class SentimentDataCollector:
    """市场情绪数据采集器"""

    def __init__(self, tushare_token: Optional[str] = None):
        """
        初始化情绪数据采集器

        参数:
            tushare_token: Tushare API token
        """
        # 初始化Tushare
        if tushare_token:
            ts.set_token(tushare_token)
        self.ts_pro = ts.pro_api()

        # 情感词典（简化版）
        self.positive_words = set([
            '上涨', '增长', '利好', '突破', '创新高', '强势', '看好', '买入',
            '推荐', '优秀', '领先', '超预期', '积极', '乐观', '增持'
        ])

        self.negative_words = set([
            '下跌', '下降', '利空', '跌破', '创新低', '弱势', '看空', '卖出',
            '减持', '风险', '亏损', '下调', '悲观', '谨慎', '回调'
        ])

        logger.info("=" * 80)
        logger.info("初始化市场情绪数据采集器")
        logger.info("=" * 80)

    def get_all_sentiment_data(self,
                               stock_code: str,
                               start_date: str,
                               end_date: str) -> pd.DataFrame:
        """
        获取所有情绪数据

        参数:
            stock_code: 股票代码
            start_date: 开始日期 (YYYY-MM-DD)
            end_date: 结束日期 (YYYY-MM-DD)

        返回:
            包含所有情绪指标的DataFrame
        """
        logger.info(f"获取情绪数据: {stock_code}, {start_date} - {end_date}")

        try:
            # 1. 新闻情感数据
            news_sentiment = self.get_news_sentiment(stock_code, start_date, end_date)

            # 2. 研报评级数据
            research_rating = self.get_research_rating(stock_code, start_date, end_date)

            # 3. 搜索热度数据
            search_trend = self.get_search_trend(stock_code, start_date, end_date)

            # 4. 社交媒体情绪（模拟数据）
            social_sentiment = self.get_social_sentiment(stock_code, start_date, end_date)

            # 合并所有数据
            sentiment_data = self._merge_sentiment_data([
                news_sentiment,
                research_rating,
                search_trend,
                social_sentiment
            ])

            # 计算情绪指标
            sentiment_data = self.calculate_sentiment_indicators(sentiment_data)

            logger.info(f"情绪数据获取完成，数据点: {len(sentiment_data)}, 指标数: {len(sentiment_data.columns)}")

            return sentiment_data

        except Exception as e:
            logger.error(f"获取情绪数据失败: {e}")
            import traceback
            traceback.print_exc()
            return pd.DataFrame()

    def get_news_sentiment(self,
                          stock_code: str,
                          start_date: str,
                          end_date: str) -> pd.DataFrame:
        """
        获取新闻情感数据

        参数:
            stock_code: 股票代码
            start_date: 开始日期
            end_date: 结束日期

        返回:
            新闻情感DataFrame
        """
        logger.info(f"获取新闻情感数据: {stock_code}")

        try:
            # 使用Tushare获取新闻数据
            df = self.ts_pro.news(
                src='sina',
                start_date=start_date.replace('-', ''),
                end_date=end_date.replace('-', ''),
                fields='datetime,content,title'
            )

            if df.empty:
                logger.warning("新闻数据为空，使用模拟数据")
                return self._generate_mock_news_sentiment(start_date, end_date)

            # 处理数据
            df['date'] = pd.to_datetime(df['datetime']).dt.date
            df['date'] = pd.to_datetime(df['date'])

            # 情感分析
            df['sentiment_score'] = df.apply(
                lambda row: self._analyze_sentiment(str(row['title']) + ' ' + str(row['content'])),
                axis=1
            )

            # 按日期聚合
            daily_sentiment = df.groupby('date').agg({
                'sentiment_score': ['mean', 'std', 'count']
            }).reset_index()

            daily_sentiment.columns = ['date', 'news_score', 'news_volatility', 'news_count']
            daily_sentiment = daily_sentiment.set_index('date')

            logger.info(f"新闻情感数据获取成功，数据点: {len(daily_sentiment)}")

            return daily_sentiment

        except Exception as e:
            logger.warning(f"新闻数据获取失败: {e}，使用模拟数据")
            return self._generate_mock_news_sentiment(start_date, end_date)

    def _analyze_sentiment(self, text: str) -> float:
        """
        简单的情感分析

        参数:
            text: 文本内容

        返回:
            情感得分 (-1到1)
        """
        if not text or text == 'nan':
            return 0.0

        # 分词
        words = jieba.lcut(text)

        # 计算正负面词数量
        positive_count = sum(1 for word in words if word in self.positive_words)
        negative_count = sum(1 for word in words if word in self.negative_words)

        total = positive_count + negative_count
        if total == 0:
            return 0.0

        # 计算情感得分
        score = (positive_count - negative_count) / total

        return score

    def _generate_mock_news_sentiment(self,
                                      start_date: str,
                                      end_date: str) -> pd.DataFrame:
        """生成模拟新闻情感数据"""

        dates = pd.date_range(start_date, end_date, freq='D')

        # 生成随机但有趋势的情感数据
        np.random.seed(42)
        trend = np.linspace(-0.2, 0.2, len(dates))
        noise = np.random.normal(0, 0.1, len(dates))
        sentiment_scores = np.clip(trend + noise, -1, 1)

        df = pd.DataFrame({
            'news_score': sentiment_scores,
            'news_volatility': np.abs(noise),
            'news_count': np.random.randint(5, 50, len(dates))
        }, index=dates)

        return df

    def get_research_rating(self,
                           stock_code: str,
                           start_date: str,
                           end_date: str) -> pd.DataFrame:
        """
        获取研报评级数据

        参数:
            stock_code: 股票代码
            start_date: 开始日期
            end_date: 结束日期

        返回:
            研报评级DataFrame
        """
        logger.info(f"获取研报评级数据: {stock_code}")

        try:
            # 使用Tushare获取研报数据
            df = self.ts_pro.stk_surv(
                ts_code=stock_code,
                start_date=start_date.replace('-', ''),
                end_date=end_date.replace('-', '')
            )

            if df.empty:
                logger.warning("研报数据为空，使用模拟数据")
                return self._generate_mock_research_rating(start_date, end_date)

            # 处理数据
            df['date'] = pd.to_datetime(df['date'])
            df = df.set_index('date')

            # 评级映射（买入=5, 增持=4, 中性=3, 减持=2, 卖出=1）
            rating_map = {
                '买入': 5, '强烈推荐': 5, '推荐': 4, '增持': 4,
                '中性': 3, '持有': 3,
                '减持': 2, '卖出': 1
            }

            if 'rating' in df.columns:
                df['rating_score'] = df['rating'].map(rating_map).fillna(3)
            else:
                df['rating_score'] = 3

            # 选择需要的列
            result = df[['rating_score']].copy()
            result = result.rename(columns={'rating_score': 'rating'})

            logger.info(f"研报评级数据获取成功，数据点: {len(result)}")

            return result

        except Exception as e:
            logger.warning(f"研报数据获取失败: {e}，使用模拟数据")
            return self._generate_mock_research_rating(start_date, end_date)

    def _generate_mock_research_rating(self,
                                       start_date: str,
                                       end_date: str) -> pd.DataFrame:
        """生成模拟研报评级数据"""

        # 研报通常是不定期发布，这里模拟每周1-2次
        dates = pd.date_range(start_date, end_date, freq='D')
        research_dates = dates[::7]  # 每周一次

        np.random.seed(42)
        ratings = np.random.choice([3, 4, 5], size=len(research_dates), p=[0.3, 0.5, 0.2])

        df = pd.DataFrame({
            'rating': ratings
        }, index=research_dates)

        return df

    def get_search_trend(self,
                        stock_code: str,
                        start_date: str,
                        end_date: str) -> pd.DataFrame:
        """
        获取搜索热度数据

        参数:
            stock_code: 股票代码
            start_date: 开始日期
            end_date: 结束日期

        返回:
            搜索热度DataFrame
        """
        logger.info(f"获取搜索热度数据: {stock_code}")

        try:
            # 注意：实际应用中可以使用百度指数API或其他搜索热度API
            # 这里使用模拟数据
            return self._generate_mock_search_trend(start_date, end_date)

        except Exception as e:
            logger.warning(f"搜索热度数据获取失败: {e}，使用模拟数据")
            return self._generate_mock_search_trend(start_date, end_date)

    def _generate_mock_search_trend(self,
                                    start_date: str,
                                    end_date: str) -> pd.DataFrame:
        """生成模拟搜索热度数据"""

        dates = pd.date_range(start_date, end_date, freq='D')

        # 生成有周期性的搜索热度
        np.random.seed(42)
        t = np.arange(len(dates))
        trend = 50 + 20 * np.sin(2 * np.pi * t / 30)  # 30天周期
        noise = np.random.normal(0, 5, len(dates))
        search_index = np.clip(trend + noise, 0, 100)

        df = pd.DataFrame({
            'search_index': search_index
        }, index=dates)

        return df

    def get_social_sentiment(self,
                            stock_code: str,
                            start_date: str,
                            end_date: str) -> pd.DataFrame:
        """
        获取社交媒体情绪数据

        参数:
            stock_code: 股票代码
            start_date: 开始日期
            end_date: 结束日期

        返回:
            社交媒体情绪DataFrame
        """
        logger.info(f"获取社交媒体情绪数据: {stock_code}")

        try:
            # 注意：实际应用中可以爬取雪球、东方财富等社交平台
            # 这里使用模拟数据
            return self._generate_mock_social_sentiment(start_date, end_date)

        except Exception as e:
            logger.warning(f"社交媒体数据获取失败: {e}，使用模拟数据")
            return self._generate_mock_social_sentiment(start_date, end_date)

    def _generate_mock_social_sentiment(self,
                                        start_date: str,
                                        end_date: str) -> pd.DataFrame:
        """生成模拟社交媒体情绪数据"""

        dates = pd.date_range(start_date, end_date, freq='D')

        np.random.seed(42)
        # 社交媒体情绪通常波动较大
        social_scores = np.random.normal(0, 0.3, len(dates))
        social_scores = np.clip(social_scores, -1, 1)

        df = pd.DataFrame({
            'social_score': social_scores,
            'social_volume': np.random.randint(100, 1000, len(dates))
        }, index=dates)

        return df

    def _merge_sentiment_data(self, data_list: List[pd.DataFrame]) -> pd.DataFrame:
        """
        合并多个情绪数据DataFrame

        参数:
            data_list: DataFrame列表

        返回:
            合并后的DataFrame
        """
        logger.info("合并情绪数据...")

        # 过滤空DataFrame
        valid_data = [df for df in data_list if not df.empty]

        if not valid_data:
            logger.warning("没有有效的情绪数据")
            return pd.DataFrame()

        # 合并所有数据
        result = valid_data[0]
        for df in valid_data[1:]:
            result = result.join(df, how='outer')

        # 前向填充缺失值
        result = result.ffill()

        # 后向填充剩余缺失值
        result = result.bfill()

        # 填充仍然缺失的值为0
        result = result.fillna(0)

        logger.info(f"情绪数据合并完成，总指标数: {len(result.columns)}")

        return result

    def calculate_sentiment_indicators(self,
                                      sentiment_data: pd.DataFrame) -> pd.DataFrame:
        """
        计算情绪指标

        参数:
            sentiment_data: 原始情绪数据

        返回:
            添加了计算指标的DataFrame
        """
        logger.info("计算情绪指标...")

        try:
            df = sentiment_data.copy()

            # 1. 综合情绪热度值（加权平均）
            if 'news_score' in df.columns and 'social_score' in df.columns:
                df['hotness'] = (
                    df['news_score'] * 0.4 +
                    df['social_score'] * 0.3 +
                    (df.get('rating', 3) - 3) / 2 * 0.3  # 评级标准化到-1到1
                )

            # 2. 情绪波动率（20日标准差）
            if 'hotness' in df.columns:
                df['sentiment_volatility'] = df['hotness'].rolling(window=20).std()

            # 3. 情绪趋势（5日移动平均）
            if 'hotness' in df.columns:
                df['sentiment_trend'] = df['hotness'].rolling(window=5).mean()

            # 4. 情绪动量（当前值 - 5日均值）
            if 'hotness' in df.columns and 'sentiment_trend' in df.columns:
                df['sentiment_momentum'] = df['hotness'] - df['sentiment_trend']

            # 5. 搜索热度变化率
            if 'search_index' in df.columns:
                df['search_change'] = df['search_index'].pct_change()

            # 6. 新闻活跃度（新闻数量的移动平均）
            if 'news_count' in df.columns:
                df['news_activity'] = df['news_count'].rolling(window=5).mean()

            # 7. 社交媒体活跃度
            if 'social_volume' in df.columns:
                df['social_activity'] = df['social_volume'].rolling(window=5).mean()

            logger.info(f"情绪指标计算完成，新增指标: {len(df.columns) - len(sentiment_data.columns)}个")

            return df

        except Exception as e:
            logger.error(f"情绪指标计算失败: {e}")
            import traceback
            traceback.print_exc()
            return sentiment_data

    def get_sentiment_summary(self, sentiment_data: pd.DataFrame) -> Dict:
        """
        获取情绪数据摘要

        参数:
            sentiment_data: 情绪数据DataFrame

        返回:
            摘要字典
        """
        if sentiment_data.empty:
            return {}

        summary = {
            'data_points': len(sentiment_data),
            'indicators': len(sentiment_data.columns),
            'date_range': f"{sentiment_data.index.min()} - {sentiment_data.index.max()}",
        }

        # 最新值
        latest = sentiment_data.iloc[-1]
        summary['latest_values'] = {
            '综合情绪': latest.get('hotness', None),
            '新闻情感': latest.get('news_score', None),
            '社交情绪': latest.get('social_score', None),
            '研报评级': latest.get('rating', None),
            '搜索热度': latest.get('search_index', None)
        }

        # 统计信息
        if 'hotness' in sentiment_data.columns:
            summary['statistics'] = {
                '平均情绪': sentiment_data['hotness'].mean(),
                '情绪波动': sentiment_data['hotness'].std(),
                '最高情绪': sentiment_data['hotness'].max(),
                '最低情绪': sentiment_data['hotness'].min()
            }

        return summary
