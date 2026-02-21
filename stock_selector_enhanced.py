"""
量化交易系统 - 智能选股增强模块
功能：行业轮动分析、股票池筛选、多维度评分
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

import config

# 配置日志
logger = logging.getLogger(__name__)


class IndustryRotation:
    """行业轮动分析器"""

    # 申万一级行业分类
    INDUSTRIES = {
        '银行': ['601398', '601939', '601288', '600036', '601166'],
        '非银金融': ['601318', '600030', '601688', '601211', '600837'],
        '房地产': ['000002', '600048', '001979', '600383', '000069'],
        '医药生物': ['600276', '000538', '600196', '002007', '300015'],
        '食品饮料': ['600519', '000858', '002304', '603288', '000568'],
        '电子': ['002475', '000725', '603986', '002371', '300661'],
        '计算机': ['002415', '000977', '002230', '300033', '002410'],
        '通信': ['000063', '600050', '002281', '300628', '603236'],
        '传媒': ['300413', '002027', '300251', '002555', '300133'],
        '电力设备': ['300750', '002129', '601012', '300274', '002074'],
        '汽车': ['600104', '000625', '601238', '002594', '600741'],
        '机械设备': ['002008', '300124', '601100', '000157', '002466'],
        '化工': ['600309', '000830', '002601', '600426', '000792'],
        '有色金属': ['601899', '000630', '002460', '600362', '601600'],
        '钢铁': ['600019', '000898', '600010', '000709', '600808'],
        '煤炭': ['601088', '600188', '601898', '000983', '601225'],
        '石油石化': ['600028', '601857', '600346', '002493', '000059'],
        '公用事业': ['600900', '600886', '000027', '600795', '600023'],
        '交通运输': ['601006', '600029', '601111', '600115', '000089'],
        '建筑装饰': ['601668', '601186', '601800', '002051', '600170'],
    }

    def __init__(self):
        """初始化行业轮动分析器"""
        self.industry_data =
        self.rotation_scores = {}
        logger.info("行业轮动分析器初始化完成")

    def calculate_industry_momentum(self, industry_returns, lookback_periods=[5, 10, 20]):
        """
        计算行业动量得分

        参数:
            industry_returns: 行业收益率数据
            lookback_periods: 回看周期列表

        返回:
            dict: 行业动量得分
        """
        momentum_scores = {}

        for industry, returns in industry_returns.items():
            if len(returns) < max(lookback_periods):
                continue

            scores = []
            for period in lookback_periods:
                # 计算期间收益率
                period_return = (returns[-1] / returns[-period] - 1) * 100
                scores.append(period_return)

            # 综合动量得分（加权平均）
            weights = [0.5, 0.3, 0.2]  # 短期权重更高
            momentum_scores[industry] = sum(s * w for s, w in zip(scores, weights))

        return momentum_scores

    def calculate_industry_strength(self, industry_data):
        """
        计算行业强度指标

        参数:
            industry_data: 行业数据字典

        返回:
            dict: 行业强度得分
        """
        strength_scores = {}

        for industry, data in industry_data.items():
            if data is None or len(data) < 20:
                continue

            try:
                # 计算相对强度
                close = data['close'].values
                ma5 = np.mean(close[-5:])
                ma20 = np.mean(close[-20:])

                # 价格位置得分
                price_position = (close[-1] - np.min(close[-20:])) / (np.max(close[-20:]) - np.min(close[-20:]) + 0.001)

                # 趋势得分
                trend_score = (ma5 / ma20 - 1) * 100

                # 成交量变化
                if 'volume' in data.columns:
                    volume = data['volume'].values
                    vol_ratio = np.mean(volume[-5:]) / (np.mean(volume[-20:]) + 1)
                else:
                    vol_ratio = 1

                # 综合强度得分
                strength_scores[industry] = (
                    price_position * 30 +
                    trend_score * 50 +
                    (vol_ratio - 1) * 20
                )

            except Exception as e:
                logger.warning(f"计算行业 {industry} 强度失败: {e}")

        return strength_scores

    def get_rotation_recommendation(self, top_n=5):
        """
        获取行业轮动推荐

        参数:
            top_n: 推荐行业数量

        返回:
            list: 推荐行业列表
        """
        if not self.rotation_scores:
            logger.warning("行业轮动得分为空，请先计算")
            return []

        # 按得分排序
        sorted_industries = sorted(
            self.rotation_scores.items(),
            key=lambda x: x[1],
            reverse=True
        )

        recommendations = []
        for industry, score in sorted_industries[:top_n]:
            recommendations.append({
                'industry': industry,
                'score': score,
                'stocks': self.INDUSTRIES.get(industry, [])[:3]  # 每个行业推荐3只股票
            })

        return recommendations


class StockPoolFilter:
    """股票池筛选器"""

    def __init__(self):
        """初始化股票池筛选器"""
        self.filters = []
        logger.info("股票池筛选器初始化完成")

    def add_filter(self, filter_func, name="自定义筛选"):
        """
        添加筛选条件

        参数:
            filter_func: 筛选函数，接收DataFrame返回布尔Series
            name: 筛选条件名称
        """
        self.filters.append({'func': filter_func, 'name': name})
        logger.info(f"添加筛选条件: {name}")

    def filter_by_market_cap(self, min_cap=None, max_cap=None):
        """
        按市值筛选

        参数:
            min_cap: 最小市值（亿元）
            max_cap: 最大市值（亿元）
        """
        def filter_func(df):
            mask = pd.Series([True] * len(df), index=df.index)
            if 'market_cap' in df.columns:
                if min_cap:
                    mask &= df['market_cap'] >= min_cap
                if max_cap:
                    mask &= df['market_cap'] <= max_cap
            return mask

        self.add_filter(filter_func, f"市值筛选({min_cap}-{max_cap}亿)")

    def filter_by_pe(self, min_pe=0, max_pe=100):
        """
        按市盈率筛选

        参数:
            min_pe: 最小市盈率
            max_pe: 最大市盈率
        """
        def filter_func(df):
            if 'pe' in df.columns:
                return (df['pe'] >= min_pe) & (df['pe'] <= max_pe) & (df['pe'] > 0)
            return pd.Series([True] * len(df), index=df.index)

        self.add_filter(filter_func, f"PE筛选({min_pe}-{max_pe})")

    def filter_by_pb(self, min_pb=0, max_pb=10):
        """
        按市净率筛选

        参数:
            min_pb: 最小市净率
            max_pb: 最大市净率
        """
        def filter_func(df):
            if 'pb' in df.columns:
                return (df['pb'] >= min_pb) & (df['pb'] <= max_pb) & (df['pb'] > 0)
            return pd.Series([True] * len(df), index=df.index)

        self.add_filter(filter_func, f"PB筛选({min_pb}-{max_pb})")

    def filter_by_turnover(self, min_turnover=0.5):
        """
        按换手率筛选（剔除流动性差的股票）

        参数:
            min_turnover: 最小换手率(%)
        """
        def filter_func(df):
            if 'turnover' in df.columns:
                return df['turnover'] >= min_turnover
            return pd.Series([True] * len(df), index=df.index)

        self.add_filter(filter_func, f"换手率筛选(>={min_turnover}%)")

    def filter_st_stocks(self):
        """剔除ST股票"""
        def filter_func(df):
            if 'name' in df.columns:
                return ~df['name'].str.contains('ST|\\*ST', case=False, na=False)
            return pd.Series([True] * len(df), index=df.index)

        self.add_filter(filter_func, "剔除ST股票")

    def filter_new_stocks(self, min_days=60):
        """
        剔除次新股

        参数:
            min_days: 最小上市天数
        """
        def filter_func(df):
            if 'list_date' in df.columns:
                today = datetime.now()
                df['list_date'] = pd.to_datetime(df['list_date'])
                return (today - df['list_date']).dt.days >= min_days
            return pd.Series([True] * len(df), index=df.index)

        self.add_filter(filter_func, f"剔除次新股(<{min_days}天)")

    def apply_filters(self, df):
        """
        应用所有筛选条件

        参数:
            df: 股票数据DataFrame

        返回:
            DataFrame: 筛选后的数据
        """
        if df is None or df.empty:
            return df

        mask = pd.Series([True] * len(df), index=df.index)

        for filter_item in self.filters:
            try:
                filter_mask = filter_item['func'](df)
                before_count = mask.sum()
                mask &= filter_mask
                after_count = mask.sum()
                logger.info(f"{filter_item['name']}: {before_count} -> {after_count}")
            except Exception as e:
                logger.warning(f"筛选条件 {filter_item['name']} 执行失败: {e}")

        return df[mask]


class EnhancedStockScorer:
    """增强版股票评分器"""

    def __init__(self):
        """初始化评分器"""
        self.weights = {
            'technical': 0.3,    # 技术面权重
            'fundamental': 0.25, # 基本面权重
            'momentum': 0.25,    # 动量权重
            'sentiment': 0.2     # 情绪权重
        }
        logger.info("增强版股票评分器初始化完成")

    def calculate_technical_score(self, data):
        """
        计算技术面得分

        参数:
            data: 股票数据DataFrame

        返回:
            float: 技术面得分(0-100)
        """
        if data is None or len(data) < 20:
            return 50

        try:
            close = data['close'].values
            high = data['high'].values
            low = data['low'].values

            # 1. 均线得分
            ma5 = np.mean(close[-5:])
            ma10 = np.mean(close[-10:])
            ma20 = np.mean(close[-20:])

            ma_score = 0
            if close[-1] > ma5:
                ma_score += 15
            if close[-1] > ma10:
                ma_score += 15
            if close[-1] > ma20:
                ma_score += 10
            if ma5 > ma10:
                ma_score += 10

            # 2. RSI得分
            delta = np.diff(close[-15:])
            gain = np.mean(delta[delta > 0]) if len(delta[delta > 0]) > 0 else 0
            loss = -np.mean(delta[delta < 0]) if len(delta[delta < 0]) > 0 else 0.001
            rs = gain / loss
            rsi = 100 - (100 / (1 + rs))

            if 30 <= rsi <= 70:
                rsi_score = 25
            elif 20 <= rsi < 30 or 70 < rsi <= 80:
                rsi_score = 15
            else:
                rsi_score = 5

            # 3. 价格位置得分
            price_range = np.max(high[-20:]) - np.min(low[-20:])
            if price_range > 0:
                position = (close[-1] - np.min(low[-20:])) / price_range
                position_score = position * 25
            else:
                position_score = 12.5

            return ma_score + rsi_score + position_score

        except Exception as e:
            logger.warning(f"计算技术面得分失败: {e}")
            return 50

    def calculate_fundamental_score(self, stock_info):
        """
        计算基本面得分

        参数:
            stock_info: 股票基本信息字典

        返回:
            float: 基本面得分(0-100)
        """
        score = 50  # 基础分

        try:
            # PE评分
            pe = stock_info.get('pe', 0)
            if 0 < pe <= 15:
                score += 15
            elif 15 < pe <= 30:
                score += 10
            elif 30 < pe <= 50:
                score += 5

            # PB评分
            pb = stock_info.get('pb', 0)
            if 0 < pb <= 1:
                score += 15
            elif 1 < pb <= 3:
                score += 10
            elif 3 < pb <= 5:
                score += 5

            # ROE评分
            roe = stock_info.get('roe', 0)
            if roe >= 20:
                score += 20
            elif roe >= 15:
                score += 15
            elif roe >= 10:
                score += 10
            elif roe >= 5:
                score += 5

        except Exception as e:
            logger.warning(f"计算基本面得分失败: {e}")

        return min(100, score)

    def calculate_momentum_score(self, data):
        """
        计算动量得分

        参数:
            data: 股票数据DataFrame

        返回:
            float: 动量得分(0-100)
        """
        if data is None or len(data) < 20:
            return 50

        try:
            close = data['close'].values

            # 5日动量
            mom5 = (close[-1] / close[-5] - 1) * 100
            # 10日动量
            mom10 = (close[-1] / close[-10] - 1) * 100
            # 20日动量
            mom20 = (close[-1] / close[-20] - 1) * 100

            # 动量得分计算
            score = 50

            # 短期动量
            if mom5 > 5:
                score += 20
            elif mom5 > 2:
                score += 15
            elif mom5 > 0:
                score += 10
            elif mom5 > -2:
                score += 5

            # 中期动量
            if mom10 > 10:
                score += 15
            elif mom10 > 5:
                score += 10
            elif mom10 > 0:
                score += 5

            # 长期动量
            if mom20 > 15:
                score += 15
            elif mom20 > 10:
                score += 10
            elif mom20 > 5:
                score += 5

            return min(100, score)

        except Exception as e:
            logger.warning(f"计算动量得分失败: {e}")
            return 50

    def calculate_sentiment_score(self, data):
        """
        计算情绪得分（基于成交量）

        参数:
            data: 股票数据DataFrame

        返回:
            float: 情绪得分(0-100)
        """
        if data is None or len(data) < 20 or 'volume' not in data.columns:
            return 50

        try:
            volume = data['volume'].values
            close = data['close'].values

            # 成交量比率
            vol_ma5 = np.mean(volume[-5:])
            vol_ma20 = np.mean(volume[-20:])
            vol_ratio = vol_ma5 / (vol_ma20 + 1)

            # 价量配合
            price_up = close[-1] > close[-5]
            vol_up = vol_ma5 > vol_ma20

            score = 50

            # 量价配合得分
            if price_up and vol_up:
                score += 25  # 价涨量增，健康上涨
            elif price_up and not vol_up:
                score += 10  # 价涨量缩，可能见顶
            elif not price_up and vol_up:
                score += 5   # 价跌量增，可能恐慌
            else:
                score += 15  # 价跌量缩，可能企稳

            # 成交量活跃度
            if vol_ratio > 2:
                score += 15
            elif vol_ratio > 1.5:
                score += 10
            elif vol_ratio > 1:
                score += 5

            return min(100, score)

        except Exception as e:
            logger.warning(f"计算情绪得分失败: {e}")
            return 50

    def calculate_total_score(self, data, stock_info=None):
        """
        计算综合得分

        参数:
            data: 股票数据DataFrame
            stock_info: 股票基本信息字典

        返回:
            dict: 各维度得分和综合得分
        """
        technical = self.calculate_technical_score(data)
        fundamental = self.calculate_fundamental_score(stock_info or {})
        momentum = self.calculate_momentum_score(data)
        sentiment = self.calculate_sentiment_score(data)

        total = (
            technical * self.weights['technical'] +
            fundamental * self.weights['fundamental'] +
            momentum * self.weights['momentum'] +
            sentiment * self.weights['sentiment']
        )

        return {
            'technical': round(technical, 2),
            'fundamental': round(fundamental, 2),
            'momentum': round(momentum, 2),
            'sentiment': round(sentiment, 2),
            'total': round(total, 2)
        }


# ==================== 测试代码 ====================
if __name__ == '__main__':
    print("=" * 60)
    print("智能选股增强模块测试")
    print("=" * 60)

    # 测试行业轮动
    print("\n1. 行业轮动分析器")
    rotation = IndustryRotation()
    print(f"   支持行业数量: {len(rotation.INDUSTRIES)}")

    # 测试股票池筛选
    print("\n2. 股票池筛选器")
    pool_filter = StockPoolFilter()
    pool_filter.filter_st_stocks()
    pool_filter.filter_by_pe(0, 50)
    pool_filter.filter_by_market_cap(50, 5000)
    print(f"   筛选条件数量: {len(pool_filter.filters)}")

    # 测试评分器
    print("\n3. 增强版股票评分器")
    scorer = EnhancedStockScorer()
    print(f"   评分维度: {list(scorer.weights.keys())}")

    print("\n✓ 智能选股增强模块加载成功")
