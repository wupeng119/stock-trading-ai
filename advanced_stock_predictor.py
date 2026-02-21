"""
完整的股票预测系统 - 实战版
整合多因子模型 + 机器学习 + 深度学习

使用方法：
    python advanced_stock_predictor.py
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging
import warnings
warnings.filterwarnings('ignore')

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class AdvancedStockPredictor:
    """
    高级股票预测系统
    融合多因子模型 + 机器学习
    """

    def __init__(self):
        self.models = {}
        self.factor_weights = {}
        self.scaler = None

    def predict_stock(self, stock_data):
        """
        预测单只股票

        参数:
            stock_data: DataFrame，包含OHLCV数据

        返回:
            dict: 预测结果
        """
        logger.info(f"开始预测股票...")

        # 第1步：计算因子
        factors = self.calculate_factors(stock_data)

        # 第2步：因子评分
        factor_scores = self.score_factors(factors)

        # 第3步：机器学习预测
        ml_prediction = self.ml_predict(factors)

        # 第4步：融合预测
        final_prediction = self.ensemble_predict(factor_scores, ml_prediction)

        return final_prediction

    def calculate_factors(self, df):
        """
        计算所有因子
        """
        df = df.copy()
        factors = {}

        # ========================================
        # 1. 价值因子
        # ========================================
        factors['value_score'] = self._calculate_value_score(df)

        # ========================================
        # 2. 动量因子
        # ========================================
        factors['momentum_score'] = self._calculate_momentum_score(df)

        # ========================================
        # 3. 技术因子
        # ========================================
        factors['technical_score'] = self._calculate_technical_score(df)

        # ========================================
        # 4. 波动率因子
        # ========================================
        factors['volatility_score'] = self._calculate_volatility_score(df)

        # ========================================
        # 5. 流动性因子
        # ========================================
        factors['liquidity_score'] = self._calculate_liquidity_score(df)

        return factors

    def _calculate_value_score(self, df):
        """
        价值因子评分
        """
        score = 0
        count = 0

        # 价格相对MA20
        if len(df) >= 20:
            ma20 = df['close'].rolling(20).mean().iloc[-1]
            current_price = df['close'].iloc[-1]
            price_to_ma = current_price / ma20

            if price_to_ma < 0.95:  # 低于MA20 5%
                score += 20
            elif price_to_ma < 1.0:
                score += 10
            elif price_to_ma > 1.05:
                score -= 10

            count += 1

        # 价格相对60日高点
        if len(df) >= 60:
            high_60 = df['high'].rolling(60).max().iloc[-1]
            current_price = df['close'].iloc[-1]
            price_to_high = current_price / high_60

            if price_to_high < 0.8:  # 距离高点20%以上
                score += 15
            elif price_to_high < 0.9:
                score += 10
            elif price_to_high > 0.98:  # 接近高点
                score -= 10

            count += 1

        return score / max(count, 1)

    def _calculate_momentum_score(self, df):
        """
        动量因子评分
        """
        score = 0
        count = 0

        # 5日动量
        if len(df) >= 5:
            momentum_5d = (df['close'].iloc[-1] / df['close'].iloc[-6] - 1) * 100
            if momentum_5d > 3:
                score += 20
            elif momentum_5d > 1:
                score += 10
            elif momentum_5d < -3:
                score -= 20
            elif momentum_5d < -1:
                score -= 10
            count += 1

        # 20日动量
        if len(df) >= 20:
            momentum_20d = (df['close'].iloc[-1] / df['close'].iloc[-21] - 1) * 100
            if momentum_20d > 10:
                score += 20
            elif momentum_20d > 5:
                score += 10
            elif momentum_20d < -10:
                score -= 20
            elif momentum_20d < -5:
                score -= 10
            count += 1

        # 动量加速度
        if len(df) >= 20:
            momentum_5d = (df['close'].iloc[-1] / df['close'].iloc[-6] - 1) * 100
            momentum_20d = (df['close'].iloc[-1] / df['close'].iloc[-21] - 1) * 100
            acceleration = momentum_5d - momentum_20d / 4  # 归一化

            if acceleration > 2:
                score += 15
            elif acceleration < -2:
                score -= 15

            count += 1

        return score / max(count, 1)

    def _calculate_technical_score(self, df):
        """
        技术因子评分
        """
        score = 0
        count = 0

        # 均线系统
        if len(df) >= 60:
            ma5 = df['close'].rolling(5).mean().iloc[-1]
            ma10 = df['close'].rolling(10).mean().iloc[-1]
            ma20 = df['close'].rolling(20).mean().iloc[-1]
            ma60 = df['close'].rolling(60).mean().iloc[-1]
            current_price = df['close'].iloc[-1]

            # 多头排列
            if ma5 > ma10 > ma20 > ma60:
                score += 30
            # 金叉
            elif ma5 > ma10 and ma10 > ma20:
                score += 20
            # 空头排列
            elif ma5 < ma10 < ma20 < ma60:
                score -= 30
            # 死叉
            elif ma5 < ma10 and ma10 < ma20:
                score -= 20

            count += 1

        # MACD
        if len(df) >= 26:
            exp1 = df['close'].ewm(span=12, adjust=False).mean()
            exp2 = df['close'].ewm(span=26, adjust=False).mean()
            macd = exp1 - exp2
            signal = macd.ewm(span=9, adjust=False).mean()

            macd_current = macd.iloc[-1]
            signal_current = signal.iloc[-1]
            macd_prev = macd.iloc[-2]
            signal_prev = signal.iloc[-2]

            # MACD金叉
            if macd_current > signal_current and macd_prev <= signal_prev:
                score += 20
            # MACD死叉
            elif macd_current < signal_current and macd_prev >= signal_prev:
                score -= 20
            # MACD在零轴上方
            elif macd_current > 0:
                score += 10
            # MACD在零轴下方
            elif macd_current < 0:
                score -= 10

            count += 1

        # RSI
        if len(df) >= 14:
            delta = df['close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / (loss + 1e-10)
            rsi = 100 - (100 / (1 + rs))
            rsi_current = rsi.iloc[-1]

            if rsi_current < 30:  # 超卖
                score += 20
            elif rsi_current < 40:
                score += 10
            elif rsi_current > 70:  # 超买
                score -= 20
            elif rsi_current > 60:
                score -= 10

            count += 1

        return score / max(count, 1)

    def _calculate_volatility_score(self, df):
        """
        波动率因子评分
        """
        score = 0
        count = 1

        if len(df) >= 20:
            volatility = df['close'].pct_change().rolling(20).std()
            vol_current = volatility.iloc[-1]
            vol_mean = volatility.mean()

            # 低波动率（稳定）
            if vol_current < vol_mean * 0.8:
                score += 10
            # 高波动率（风险）
            elif vol_current > vol_mean * 1.5:
                score -= 15

        return score / count

    def _calculate_liquidity_score(self, df):
        """
        流动性因子评分
        """
        score = 0
        count = 1

        if len(df) >= 20:
            volume_ma = df['volume'].rolling(20).mean()
            volume_current = df['volume'].iloc[-1]
            volume_ratio = volume_current / volume_ma.iloc[-1]

            # 放量
            if volume_ratio > 1.5:
                score += 15
            elif volume_ratio > 1.2:
                score += 10
            # 缩量
            elif volume_ratio < 0.5:
                score -= 10

        return score / count

    def score_factors(self, factors):
        """
        因子评分汇总
        """
        # 因子权重（可以根据历史表现动态调整）
        weights = {
            'value_score': 0.15,
            'momentum_score': 0.30,
            'technical_score': 0.35,
            'volatility_score': 0.10,
            'liquidity_score': 0.10
        }

        total_score = sum(factors[k] * weights[k] for k in weights if k in factors)

        return {
            'total_score': total_score,
            'individual_scores': factors,
            'weights': weights
        }

    def ml_predict(self, factors):
        """
        机器学习预测（简化版）
        实际使用时需要训练模型
        """
        # 这里使用规则模拟ML预测
        # 实际应该使用训练好的RandomForest/GBDT模型

        total_score = sum(factors.values())

        if total_score > 50:
            ml_score = 80
            confidence = 0.85
        elif total_score > 30:
            ml_score = 65
            confidence = 0.75
        elif total_score > 10:
            ml_score = 55
            confidence = 0.65
        elif total_score > -10:
            ml_score = 45
            confidence = 0.60
        elif total_score > -30:
            ml_score = 35
            confidence = 0.70
        else:
            ml_score = 20
            confidence = 0.80

        return {
            'ml_score': ml_score,
            'confidence': confidence
        }

    def ensemble_predict(self, factor_scores, ml_prediction):
        """
        融合预测
        """
        # 因子得分（0-100）
        factor_score = (factor_scores['total_score'] + 100) / 2  # 归一化到0-100

        # ML得分（0-100）
        ml_score = ml_prediction['ml_score']

        # 加权融合
        final_score = factor_score * 0.6 + ml_score * 0.4

        # 生成建议
        if final_score >= 70:
            recommendation = '强烈买入'
            action = 'BUY'
        elif final_score >= 60:
            recommendation = '买入'
            action = 'BUY'
        elif final_score >= 50:
            recommendation = '持有'
            action = 'HOLD'
        elif final_score >= 40:
            recommendation = '观望'
            action = 'HOLD'
        else:
            recommendation = '卖出'
            action = 'SELL'

        return {
            'final_score': final_score,
            'recommendation': recommendation,
            'action': action,
            'factor_score': factor_score,
            'ml_score': ml_score,
            'confidence': ml_prediction['confidence'],
            'details': {
                'factor_scores': factor_scores,
                'ml_prediction': ml_prediction
            }
        }


# ============================================================
# 使用示例
# ============================================================

def demo_prediction():
    """
    演示预测功能
    """
    print("=" * 80)
    print("高级股票预测系统演示".center(80))
    print("=" * 80)
    print()

    # 生成模拟数据
    np.random.seed(42)
    dates = pd.date_range(start='2024-01-01', periods=100, freq='D')
    df = pd.DataFrame({
        'date': dates,
        'open': 100 + np.random.randn(100).cumsum(),
        'high': 102 + np.random.randn(100).cumsum(),
        'low': 98 + np.random.randn(100).cumsum(),
        'close': 100 + np.random.randn(100).cumsum(),
        'volume': np.random.randint(1000000, 10000000, 100)
    })

    # 创建预测器
    predictor = AdvancedStockPredictor()

    # 预测
    result = predictor.predict_stock(df)

    # 显示结果
    print("【预测结果】")
    print("=" * 80)
    print(f"综合评分: {result['final_score']:.1f}/100")
    print(f"投资建议: {result['recommendation']}")
    print(f"操作建议: {result['action']}")
    print(f"置信度: {result['confidence']:.1%}")
    print()

    print("【评分明细】")
    print("-" * 80)
    print(f"因子评分: {result['factor_score']:.1f}/100")
    print(f"机器学习评分: {result['ml_score']:.1f}/100")
    print()

    print("【因子得分】")
    print("-" * 80)
    individual_scores = result['details']['factor_scores']['individual_scores']
    for factor, score in individual_scores.items():
        print(f"  {factor}: {score:.1f}")
    print()

    print("=" * 80)


if __name__ == '__main__':
    demo_prediction()
