"""
多因子+机器学习融合框架
目标：实现最准确的股票预测

核心思想：
1. 多因子模型：捕捉股票的基本面、技术面、市场面特征
2. 机器学习：学习因子之间的非线性关系
3. 集成学习：融合多个模型的预测结果
4. 持续优化：根据市场变化动态调整

参考：
- Renaissance Technologies: 数学模型+机器学习
- Two Sigma: 多因子+深度学习
- WorldQuant: 因子挖掘+集成学习
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler, RobustScaler
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score
import warnings
warnings.filterwarnings('ignore')

logger = logging.getLogger(__name__)


# ============================================================
# 第1层：多因子模型（Alpha因子）
# ============================================================

class MultiFactorModel:
    """
    多因子模型
    参考：WorldQuant 101 Alphas
    """

    def __init__(self):
        self.factors = {}

    def calculate_all_factors(self, df):
        """
        计算所有因子
        返回：DataFrame with all factors
        """
        df = df.copy()

        # 1. 价值因子（Value Factors）
        df = self._calculate_value_factors(df)

        # 2. 动量因子（Momentum Factors）
        df = self._calculate_momentum_factors(df)

        # 3. 质量因子（Quality Factors）
        df = self._calculate_quality_factors(df)

        # 4. 波动率因子（Volatility Factors）
        df = self._calculate_volatility_factors(df)

        # 5. 流动性因子（Liquidity Factors）
        df = self._calculate_liquidity_factors(df)

        # 6. 技术因子（Technical Factors）
        df = self._calculate_technical_factors(df)

        # 7. 市场微观结构因子（Market Microstructure）
        df = self._calculate_microstructure_factors(df)

        return df

    def _calculate_value_factors(self, df):
        """
        价值因子：寻找被低估的股票
        """
        # PE倒数（如果有财务数据）
        if 'pe_ratio' in df.columns:
            df['value_ep'] = 1 / (df['pe_ratio'] + 1e-6)  # 避免除零

        # PB倒数
        if 'pb_ratio' in df.columns:
            df['value_bp'] = 1 / (df['pb_ratio'] + 1e-6)

        # 价格相对历史均值
        df['value_price_to_ma20'] = df['close'] / df['close'].rolling(20).mean()
        df['value_price_to_ma60'] = df['close'] / df['close'].rolling(60).mean()

        # 价格相对历史高点
        df['value_price_to_high'] = df['close'] / df['high'].rolling(60).max()

        return df

    def _calculate_momentum_factors(self, df):
        """
        动量因子：趋势延续
        """
        # 短期动量（1-5天）
        df['momentum_1d'] = df['close'].pct_change(1)
        df['momentum_5d'] = df['close'].pct_change(5)

        # 中期动量（10-20天）
        df['momentum_10d'] = df['close'].pct_change(10)
        df['momentum_20d'] = df['close'].pct_change(20)

        # 长期动量（60-120天）
        df['momentum_60d'] = df['close'].pct_change(60)
        df['momentum_120d'] = df['close'].pct_change(120)

        # 加速度（动量的变化率）
        df['momentum_acceleration'] = df['momentum_5d'] - df['momentum_20d']

        # 相对强弱（与大盘对比）
        if 'market_return' in df.columns:
            df['momentum_relative'] = df['momentum_20d'] - df['market_return']

        # 动量反转（短期超买超卖）
        df['momentum_reversal'] = -df['momentum_1d']  # 反转因子

        return df

    def _calculate_quality_factors(self, df):
        """
        质量因子：公司基本面质量
        """
        # ROE（如果有财务数据）
        if 'roe' in df.columns:
            df['quality_roe'] = df['roe']

        # 盈利稳定性
        if 'net_profit' in df.columns:
            df['quality_profit_stability'] = df['net_profit'].rolling(4).std() / (df['net_profit'].rolling(4).mean() + 1e-6)

        # 价格稳定性（波动率的倒数）
        df['quality_price_stability'] = 1 / (df['close'].pct_change().rolling(20).std() + 1e-6)

        # 成交量稳定性
        df['quality_volume_stability'] = 1 / (df['volume'].pct_change().rolling(20).std() + 1e-6)

        return df

    def _calculate_volatility_factors(self, df):
        """
        波动率因子
        """
        # 历史波动率
        df['volatility_20d'] = df['close'].pct_change().rolling(20).std() * np.sqrt(252)
        df['volatility_60d'] = df['close'].pct_change().rolling(60).std() * np.sqrt(252)

        # 波动率变化
        df['volatility_change'] = df['volatility_20d'] / (df['volatility_60d'] + 1e-6)

        # ATR（平均真实波幅）
        high_low = df['high'] - df['low']
        high_close = np.abs(df['high'] - df['close'].shift())
        low_close = np.abs(df['low'] - df['close'].shift())
        true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        df['volatility_atr'] = true_range.rolling(14).mean()

        # 波动率偏度（Skewness）
        df['volatility_skew'] = df['close'].pct_change().rolling(20).skew()

        return df

    def _calculate_liquidity_factors(self, df):
        """
        流动性因子
        """
        # 成交量相对均值
        df['liquidity_volume_ratio'] = df['volume'] / df['volume'].rolling(20).mean()

        # 成交额
        df['liquidity_amount'] = df['close'] * df['volume']
        df['liquidity_amount_ratio'] = df['liquidity_amount'] / df['liquidity_amount'].rolling(20).mean()

        # 换手率（如果有流通股本数据）
        if 'float_shares' in df.columns:
            df['liquidity_turnover'] = df['volume'] / df['float_shares']

        # 流动性冲击（Amihud非流动性指标）
        df['liquidity_amihud'] = np.abs(df['close'].pct_change()) / (df['liquidity_amount'] + 1e-6)

        return df

    def _calculate_technical_factors(self, df):
        """
        技术因子
        """
        # 均线系统
        df['tech_ma5'] = df['close'].rolling(5).mean()
        df['tech_ma10'] = df['close'].rolling(10).mean()
        df['tech_ma20'] = df['close'].rolling(20).mean()
        df['tech_ma60'] = df['close'].rolling(60).mean()

        # 均线多头排列
        df['tech_ma_bullish'] = (
            (df['tech_ma5'] > df['tech_ma10']) &
            (df['tech_ma10'] > df['tech_ma20']) &
            (df['tech_ma20'] > df['tech_ma60'])
        ).astype(int)

        # MACD
        exp1 = df['close'].ewm(span=12, adjust=False).mean()
        exp2 = df['close'].ewm(span=26, adjust=False).mean()
        df['tech_macd'] = exp1 - exp2
        df['tech_macd_signal'] = df['tech_macd'].ewm(span=9, adjust=False).mean()
        df['tech_macd_hist'] = df['tech_macd'] - df['tech_macd_signal']

        # RSI
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs = gain / (loss + 1e-6)
        df['tech_rsi'] = 100 - (100 / (1 + rs))

        # 布林带
        df['tech_bb_middle'] = df['close'].rolling(20).mean()
        bb_std = df['close'].rolling(20).std()
        df['tech_bb_upper'] = df['tech_bb_middle'] + (bb_std * 2)
        df['tech_bb_lower'] = df['tech_bb_middle'] - (bb_std * 2)
        df['tech_bb_position'] = (df['close'] - df['tech_bb_lower']) / (df['tech_bb_upper'] - df['tech_bb_lower'] + 1e-6)

        # KDJ
        low_list = df['low'].rolling(9).min()
        high_list = df['high'].rolling(9).max()
        rsv = (df['close'] - low_list) / (high_list - low_list + 1e-6) * 100
        df['tech_k'] = rsv.ewm(com=2, adjust=False).mean()
        df['tech_d'] = df['tech_k'].ewm(com=2, adjust=False).mean()
        df['tech_j'] = 3 * df['tech_k'] - 2 * df['tech_d']

        return df

    def _calculate_microstructure_factors(self, df):
        """
        市场微观结构因子
        """
        # 价格跳空
        df['micro_gap'] = (df['open'] - df['close'].shift()) / df['close'].shift()

        # 日内振幅
        df['micro_intraday_range'] = (df['high'] - df['low']) / df['open']

        # 收盘价位置（在当日高低点的位置）
        df['micro_close_position'] = (df['close'] - df['low']) / (df['high'] - df['low'] + 1e-6)

        # 上影线和下影线
        df['micro_upper_shadow'] = (df['high'] - df[['open', 'close']].max(axis=1)) / (df['high'] - df['low'] + 1e-6)
        df['micro_lower_shadow'] = (df[['open', 'close']].min(axis=1) - df['low']) / (df['high'] - df['low'] + 1e-6)

        # 实体大小
        df['micro_body_size'] = np.abs(df['close'] - df['open']) / (df['high'] - df['low'] + 1e-6)

        return df


# ============================================================
# 第2层：机器学习模型（学习因子之间的关系）
# ============================================================

class MLPredictor:
    """
    机器学习预测器
    使用多个模型集成
    """

    def __init__(self):
        self.models = {}
        self.scalers = {}
        self.feature_importance = {}

    def build_models(self):
        """
        构建多个机器学习模型
        """
        # 模型1：随机森林（稳定，可解释）
        self.models['rf'] = RandomForestClassifier(
            n_estimators=200,
            max_depth=10,
            min_samples_split=20,
            min_samples_leaf=10,
            random_state=42,
            n_jobs=-1
        )

        # 模型2：梯度提升（高精度）
        self.models['gbdt'] = GradientBoostingClassifier(
            n_estimators=100,
            learning_rate=0.1,
            max_depth=5,
            random_state=42
        )

        # 模型3：逻辑回归（线性基准）
        self.models['lr'] = LogisticRegression(
            max_iter=1000,
            random_state=42
        )

        logger.info(f"构建了 {len(self.models)} 个机器学习模型")

    def prepare_features(self, df):
        """
        准备特征矩阵
        """
        # 选择所有因子列
        factor_cols = [col for col in df.columns if any(
            prefix in col for prefix in [
                'value_', 'momentum_', 'quality_', 'volatility_',
                'liquidity_', 'tech_', 'micro_'
            ]
        )]

        X = df[factor_cols].copy()

        # 处理缺失值
        X = X.fillna(X.mean())

        # 处理无穷大
        X = X.replace([np.inf, -np.inf], np.nan)
        X = X.fillna(X.mean())

        return X, factor_cols

    def create_labels(self, df, forward_days=5, threshold=0.02):
        """
        创建标签（未来N天收益率 > threshold）
        """
        # 计算未来收益率
        df['future_return'] = df['close'].shift(-forward_days) / df['close'] - 1

        # 二分类标签
        df['label'] = (df['future_return'] > threshold).astype(int)

        return df

    def train(self, df, forward_days=5, threshold=0.02):
        """
        训练所有模型
        """
        logger.info("开始训练机器学习模型...")

        # 创建标签
        df = self.create_labels(df, forward_days, threshold)

        # 准备特征
        X, feature_cols = self.prepare_features(df)
        y = df['label']

        # 删除标签为NaN的行
        valid_idx = ~y.isna()
        X = X[valid_idx]
        y = y[valid_idx]

        # 划分训练集和测试集
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )

        logger.info(f"训练集: {len(X_train)}, 测试集: {len(X_test)}")
        logger.info(f"特征数: {len(feature_cols)}")

        # 标准化
        scaler = RobustScaler()  # 对异常值更鲁棒
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        self.scalers['main'] = scaler

        # 训练每个模型
        results = {}
        for name, model in self.models.items():
            logger.info(f"训练模型: {name}")

            # 训练
            model.fit(X_train_scaled, y_train)

            # 预测
            y_pred = model.predict(X_test_scaled)
            y_pred_proba = model.predict_proba(X_test_scaled)[:, 1]

            # 评估
            acc = accuracy_score(y_test, y_pred)
            precision = precision_score(y_test, y_pred)
            recall = recall_score(y_test, y_pred)
            f1 = f1_score(y_test, y_pred)
            auc = roc_auc_score(y_test, y_pred_proba)

            results[name] = {
                'accuracy': acc,
                'precision': precision,
                'recall': recall,
                'f1': f1,
                'auc': auc
            }

            logger.info(f"  准确率: {acc:.4f}, 精确率: {precision:.4f}, 召回率: {recall:.4f}, F1: {f1:.4f}, AUC: {auc:.4f}")

            # 特征重要性（如果模型支持）
            if hasattr(model, 'feature_importances_'):
                importance = pd.DataFrame({
                    'feature': feature_cols,
                    'importance': model.feature_importances_
                }).sort_values('importance', ascending=False)
                self.feature_importance[name] = importance

        return results

    def predict(self, df):
        """
        预测（集成多个模型）
        """
        # 准备特征
        X, _ = self.prepare_features(df)

        # 标准化
        X_scaled = self.scalers['main'].transform(X)

        # 每个模型的预测
        predictions = {}
        for name, model in self.models.items():
            pred_proba = model.predict_proba(X_scaled)[:, 1]
            predictions[name] = pred_proba

        # 集成预测（加权平均）
        weights = {
            'rf': 0.4,    # 随机森林权重最高（稳定）
            'gbdt': 0.4,  # 梯度提升权重次之（精度高）
            'lr': 0.2     # 逻辑回归权重最低（基准）
        }

        ensemble_pred = sum(predictions[name] * weights[name] for name in predictions)

        return ensemble_pred


# ============================================================
# 第3层：集成框架（整合因子模型和机器学习）
# ============================================================

class IntegratedStockPredictor:
    """
    集成股票预测器
    融合多因子模型和机器学习
    """

    def __init__(self):
        self.factor_model = MultiFactorModel()
        self.ml_predictor = MLPredictor()
        self.ml_predictor.build_models()

    def train(self, df, forward_days=5, threshold=0.02):
        """
        训练整个系统
        """
        logger.info("=" * 80)
        logger.info("开始训练集成预测系统")
        logger.info("=" * 80)

        # 第1步：计算所有因子
        logger.info("第1步：计算多因子...")
        df = self.factor_model.calculate_all_factors(df)

        # 第2步：训练机器学习模型
        logger.info("第2步：训练机器学习模型...")
        results = self.ml_predictor.train(df, forward_days, threshold)

        logger.info("=" * 80)
        logger.info("训练完成！")
        logger.info("=" * 80)

        return results

    def predict(self, df):
        """
        预测股票未来表现
        """
        # 第1步：计算因子
        df = self.factor_model.calculate_all_factors(df)

        # 第2步：机器学习预测
        ml_score = self.ml_predictor.predict(df)

        # 第3步：因子评分（简单加权）
        factor_score = self._calculate_factor_score(df)

        # 第4步：综合评分
        final_score = 0.7 * ml_score + 0.3 * factor_score

        return final_score, ml_score, factor_score

    def _calculate_factor_score(self, df):
        """
        计算因子综合评分
        """
        score = 0

        # 动量因子（30%权重）
        if 'momentum_20d' in df.columns:
            score += 0.3 * (df['momentum_20d'] > 0).astype(float)

        # 技术因子（30%权重）
        if 'tech_ma_bullish' in df.columns:
            score += 0.3 * df['tech_ma_bullish']

        # 价值因子（20%权重）
        if 'value_price_to_ma20' in df.columns:
            score += 0.2 * (df['value_price_to_ma20'] < 1).astype(float)

        # 质量因子（20%权重）
        if 'quality_price_stability' in df.columns:
            # 归一化到0-1
            normalized = (df['quality_price_stability'] - df['quality_price_stability'].min()) / (
                df['quality_price_stability'].max() - df['quality_price_stability'].min() + 1e-6
            )
            score += 0.2 * normalized

        return score


# ============================================================
# 使用示例
# ============================================================

def example_usage():
    """
    使用示例
    """
    print("=" * 80)
    print("集成股票预测系统 - 使用示例".center(80))
    print("=" * 80)
    print()

    # 1. 准备数据（示例）
    np.random.seed(42)
    dates = pd.date_range('2023-01-01', '2024-12-31', freq='D')
    df = pd.DataFrame({
        'date': dates,
        'open': np.random.randn(len(dates)).cumsum() + 100,
        'high': np.random.randn(len(dates)).cumsum() + 102,
        'low': np.random.randn(len(dates)).cumsum() + 98,
        'close': np.random.randn(len(dates)).cumsum() + 100,
        'volume': np.random.randint(1000000, 10000000, len(dates))
    })

    # 2. 创建预测器
    predictor = IntegratedStockPredictor()

    # 3. 训练
    print("训练模型...")
    results = predictor.train(df, forward_days=5, threshold=0.02)

    # 4. 预测
    print("\n预测最新数据...")
    final_score, ml_score, factor_score = predictor.predict(df.tail(100))

    print(f"\n最新预测结果:")
    print(f"  综合评分: {final_score.iloc[-1]:.4f}")
    print(f"  机器学习评分: {ml_score.iloc[-1]:.4f}")
    print(f"  因子评分: {factor_score.iloc[-1]:.4f}")

    # 5. 选出Top股票
    df_latest = df.tail(100).copy()
    df_latest['final_score'] = final_score
    top_stocks = df_latest.nlargest(10, 'final_score')

    print(f"\nTop 10 推荐股票:")
    print(top_stocks[['date', 'close', 'final_score']])


if __name__ == '__main__':
    example_usage()
