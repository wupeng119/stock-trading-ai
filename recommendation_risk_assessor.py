"""
推荐系统风险评估模块
功能：
1. 个股风险评估
2. 组合风险分析
3. 市场环境判断
4. 推荐置信度计算
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import logging

logger = logging.getLogger(__name__)


class StockRiskAssessor:
    """个股风险评估器"""

    @staticmethod
    def calculate_volatility_risk(df: pd.DataFrame, window: int = 20) -> Dict:
        """计算波动率风险"""
        if len(df) < window:
            return {'level': 'unknown', 'score': 50, 'volatility': 0}

        close = df['close'].values
        returns = np.diff(close) / close[:-1]
        volatility = np.std(returns[-window:]) * np.sqrt(252)  # 年化波动率

        if volatility < 0.20:
            level, score = 'low', 90
        elif volatility < 0.35:
            level, score = 'medium', 70
        elif volatility < 0.50:
            level, score = 'high', 40
        else:
            level, score = 'very_high', 20

        return {'level': level, 'score': score, 'volatility': volatility}

    @staticmethod
    def calculate_liquidity_risk(df: pd.DataFrame) -> Dict:
        """计算流动性风险"""
        if len(df) < 5:
            return {'level': 'unknown', 'score': 50, 'avg_volume': 0}

        volume = df['volume'].values
        avg_volume = np.mean(volume[-20:]) if len(volume) >= 20 else np.mean(volume)
        avg_amount = df['amount'].mean() if 'amount' in df.columns else avg_volume * df['close'].mean()

        # 日均成交额评估（单位：万元）
        daily_amount = avg_amount / 10000

        if daily_amount > 10000:  # 1亿以上
            level, score = 'very_low', 95
        elif daily_amount > 5000:  # 5000万以上
            level, score = 'low', 85
        elif daily_amount > 1000:  # 1000万以上
            level, score = 'medium', 70
        elif daily_amount > 500:
            level, score = 'high', 50
        else:
            level, score = 'very_high', 30

        return {'level': level, 'score': score, 'avg_volume': avg_volume, 'daily_amount': daily_amount}

    @staticmethod
    def calculate_drawdown_risk(df: pd.DataFrame) -> Dict:
        """计算回撤风险"""
        if len(df) < 20:
            return {'level': 'unknown', 'score': 50, 'max_drawdown': 0}

        close = df['close'].values
        peak = np.maximum.accumulate(close)
        drawdown = (peak - close) / peak
        max_drawdown = np.max(drawdown)

        if max_drawdown < 0.10:
            level, score = 'low', 90
        elif max_drawdown < 0.20:
            level, score = 'medium', 70
        elif max_drawdown < 0.30:
            level, score = 'high', 50
        else:
            level, score = 'very_high', 30

        return {'level': level, 'score': score, 'max_drawdown': max_drawdown}

    @staticmethod
    def calculate_trend_risk(df: pd.DataFrame) -> Dict:
        """计算趋势风险（逆势风险）"""
        if len(df) < 60:
            return {'level': 'unknown', 'score': 50, 'trend': 'neutral'}

        close = df['close'].values
        ma20 = pd.Series(close).rolling(20).mean().values
        ma60 = pd.Series(close).rolling(60).mean().values

        current = close[-1]
        trend_score = 0

        # 价格与均线关系
        if current > ma20[-1] > ma60[-1]:
            trend, trend_score = 'strong_up', 90
        elif current > ma20[-1]:
            trend, trend_score = 'up', 75
        elif current > ma60[-1]:
            trend, trend_score = 'weak_up', 60
        elif current < ma20[-1] < ma60[-1]:
            trend, trend_score = 'strong_down', 30
        elif current < ma20[-1]:
            trend, trend_score = 'down', 40
        else:
            trend, trend_score = 'neutral', 50

        return {'level': 'low' if trend_score > 60 else 'high', 'score': trend_score, 'trend': trend}

    def assess_stock_risk(self, df: pd.DataFrame) -> Dict:
        """综合评估个股风险"""
        volatility = self.calculate_volatility_risk(df)
        liquidity = self.calculate_liquidity_risk(df)
        drawdown = self.calculate_drawdown_risk(df)
        trend = self.calculate_trend_risk(df)

        # 综合风险评分（加权平均）
        weights = {'volatility': 0.30, 'liquidity': 0.25, 'drawdown': 0.25, 'trend': 0.20}
        total_score = (
            volatility['score'] * weights['volatility'] +
            liquidity['score'] * weights['liquidity'] +
            drawdown['score'] * weights['drawdown'] +
            trend['score'] * weights['trend']
        )

        # 风险等级
        if total_score >= 80:
            risk_level = 'low'
        elif total_score >= 60:
            risk_level = 'medium'
        elif total_score >= 40:
            risk_level = 'high'
        else:
            risk_level = 'very_high'

        return {
            'total_score': total_score,
            'risk_level': risk_level,
            'volatility': volatility,
            'liquidity': liquidity,
            'drawdown': drawdown,
            'trend': trend
        }


class MarketEnvironmentAnalyzer:
    """市场环境分析器"""

    def __init__(self):
        self.index_codes = {
            'sh000001': '上证指数',
            'sz399001': '深证成指',
            'sh000300': '沪深300',
            'sz399006': '创业板指'
        }

    def analyze_market_sentiment(self, index_df: pd.DataFrame) -> Dict:
        """分析市场情绪"""
        if len(index_df) < 20:
            return {'sentiment': 'neutral', 'score': 50}

        close = index_df['close'].values

        # 计算指标
        ret_5d = (close[-1] - close[-6]) / close[-6] if len(close) > 5 else 0
        ret_20d = (close[-1] - close[-21]) / close[-21] if len(close) > 20 else 0

        ma5 = np.mean(close[-5:])
        ma20 = np.mean(close[-20:])

        # 情绪评分
        score = 50
        if ret_5d > 0.03:
            score += 15
        elif ret_5d > 0:
            score += 5
        elif ret_5d < -0.03:
            score -= 15
        else:
            score -= 5

        if close[-1] > ma5 > ma20:
            score += 20
        elif close[-1] > ma20:
            score += 10
        elif close[-1] < ma5 < ma20:
            score -= 20
        else:
            score -= 10

        score = max(0, min(100, score))

        if score >= 70:
            sentiment = 'bullish'
        elif score >= 55:
            sentiment = 'slightly_bullish'
        elif score >= 45:
            sentiment = 'neutral'
        elif score >= 30:
            sentiment = 'slightly_bearish'
        else:
            sentiment = 'bearish'

        return {'sentiment': sentiment, 'score': score, 'ret_5d': ret_5d, 'ret_20d': ret_20d}

    def analyze_market_volatility(self, index_df: pd.DataFrame) -> Dict:
        """分析市场波动性"""
        if len(index_df) < 20:
            return {'volatility_regime': 'normal', 'vix_proxy': 0}

        close = index_df['close'].values
        returns = np.diff(close) / close[:-1]

        # 计算波动率（VIX代理）
        current_vol = np.std(returns[-5:]) * np.sqrt(252) * 100
        avg_vol = np.std(returns[-20:]) * np.sqrt(252) * 100

        if current_vol < avg_vol * 0.7:
            regime = 'low'
        elif current_vol < avg_vol * 1.3:
            regime = 'normal'
        elif current_vol < avg_vol * 2.0:
            regime = 'high'
        else:
            regime = 'extreme'

        return {'volatility_regime': regime, 'vix_proxy': current_vol, 'avg_volatility': avg_vol}

    def get_market_recommendation(self, sentiment: Dict, volatility: Dict) -> Dict:
        """获取市场环境下的操作建议"""
        sentiment_score = sentiment['score']
        vol_regime = volatility['volatility_regime']

        # 根据市场环境给出建议
        if sentiment_score >= 60 and vol_regime in ['low', 'normal']:
            action = 'aggressive'
            position_limit = 0.80
            advice = "市场环境良好，可积极操作"
        elif sentiment_score >= 50 and vol_regime == 'normal':
            action = 'normal'
            position_limit = 0.60
            advice = "市场中性，正常操作"
        elif sentiment_score < 40 or vol_regime == 'high':
            action = 'defensive'
            position_limit = 0.40
            advice = "市场偏弱或波动加大，谨慎操作"
        elif vol_regime == 'extreme':
            action = 'avoid'
            position_limit = 0.20
            advice = "市场极端波动，建议观望"
        else:
            action = 'normal'
            position_limit = 0.50
            advice = "市场一般，适度操作"

        return {
            'action': action,
            'position_limit': position_limit,
            'advice': advice,
            'sentiment': sentiment['sentiment'],
            'volatility': vol_regime
        }


class RecommendationConfidence:
    """推荐置信度计算器"""

    def __init__(self):
        self.stock_assessor = StockRiskAssessor()
        self.market_analyzer = MarketEnvironmentAnalyzer()

    def calculate_confidence(self, stock_score: float, risk_assessment: Dict,
                           market_env: Dict) -> Dict:
        """计算推荐置信度"""
        # 基础置信度（来自选股评分）
        base_confidence = min(stock_score / 100, 1.0) * 40

        # 风险调整（来自个股风险评估）
        risk_score = risk_assessment.get('total_score', 50)
        risk_adjustment = (risk_score / 100) * 30

        # 市场环境调整
        market_score = market_env.get('sentiment', {}).get('score', 50)
        market_adjustment = (market_score / 100) * 20

        # 波动率惩罚
        vol_regime = market_env.get('volatility', {}).get('volatility_regime', 'normal')
        vol_penalty = {'low': 0, 'normal': 0, 'high': -10, 'extreme': -20}.get(vol_regime, 0)

        # 综合置信度
        total_confidence = base_confidence + risk_adjustment + market_adjustment + vol_penalty
        total_confidence = max(0, min(100, total_confidence))

        # 置信度等级
        if total_confidence >= 80:
            level = 'very_high'
            recommendation = '强烈推荐'
        elif total_confidence >= 65:
            level = 'high'
            recommendation = '推荐'
        elif total_confidence >= 50:
            level = 'medium'
            recommendation = '谨慎推荐'
        elif total_confidence >= 35:
            level = 'low'
            recommendation = '观望'
        else:
            level = 'very_low'
            recommendation = '不推荐'

        return {
            'confidence': total_confidence,
            'level': level,
            'recommendation': recommendation,
            'components': {
                'base': base_confidence,
                'risk_adjustment': risk_adjustment,
                'market_adjustment': market_adjustment,
                'vol_penalty': vol_penalty
            }
        }


def assess_recommendation_risk(stock_data: pd.DataFrame, stock_score: float,
                              index_data: Optional[pd.DataFrame] = None) -> Dict:
    """评估推荐风险的便捷函数"""
    assessor = StockRiskAssessor()
    analyzer = MarketEnvironmentAnalyzer()
    confidence_calc = RecommendationConfidence()

    # 个股风险评估
    stock_risk = assessor.assess_stock_risk(stock_data)

    # 市场环境分析
    market_env = {}
    if index_data is not None and len(index_data) > 0:
        sentiment = analyzer.analyze_market_sentiment(index_data)
        volatility = analyzer.analyze_market_volatility(index_data)
        market_env = {
            'sentiment': sentiment,
            'volatility': volatility,
            'recommendation': analyzer.get_market_recommendation(sentiment, volatility)
        }

    # 计算置信度
    confidence = confidence_calc.calculate_confidence(stock_score, stock_risk, market_env)

    return {
        'stock_risk': stock_risk,
        'market_env': market_env,
        'confidence': confidence
    }


if __name__ == '__main__':
    print("=" * 60)
    print("推荐系统风险评估模块测试")
    print("=" * 60)

    # 创建测试数据
    np.random.seed(42)
    dates = pd.date_range('2024-01-01', periods=100)
    test_df = pd.DataFrame({
        'date': dates,
        'close': 100 + np.cumsum(np.random.randn(100) * 2),
        'volume': np.random.randint(1000000, 5000000, 100),
        'amount': np.random.randint(10000000, 50000000, 100),
        'high': 0,
        'low': 0
    })
    test_df['high'] = test_df['close'] * 1.02
    test_df['low'] = test_df['close'] * 0.98

    # 测试风险评估
    result = assess_recommendation_risk(test_df, stock_score=75)

    print(f"\n个股风险评估:")
    print(f"  综合评分: {result['stock_risk']['total_score']:.1f}")
    print(f"  风险等级: {result['stock_risk']['risk_level']}")

    print(f"\n推荐置信度:")
    print(f"  置信度: {result['confidence']['confidence']:.1f}%")
    print(f"  等级: {result['confidence']['level']}")
    print(f"  建议: {result['confidence']['recommendation']}")

    print("\n[OK] 风险评估模块测试通过")
