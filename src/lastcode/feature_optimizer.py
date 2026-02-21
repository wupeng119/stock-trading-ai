"""
量化交易系统 - 特征工程优化模块
通过高级特征工程提升模型准确率

功能:
1. 高级技术指标
2. 特征选择与降维
3. 特征交互
4. 时序特征
"""

import numpy as np
import pandas as pd
from sklearn.feature_selection import SelectKBest, f_classif, mutual_info_classif
from sklearn.decomposition import PCA
from sklearn.preprocessing import PolynomialFeatures
import warnings

from utils import logger

warnings.filterwarnings('ignore')


class AdvancedFeatureEngineer:
    """高级特征工程"""

    def __init__(self):
        self.selected_features = None
        self.pca = None
        self.poly = None
        logger.info("高级特征工程初始化")

    def add_advanced_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """添加高级技术指标"""
        d = df.copy()
        c = d['close']
        h = d['high']
        l = d['low']
        v = d['volume']

        logger.info("添加高级技术指标...")

        # 1. 价格动量指标
        for period in [3, 7, 14, 21]:
            d[f'momentum_{period}'] = c.pct_change(period)
            d[f'roc_{period}'] = (c - c.shift(period)) / c.shift(period) * 100

        # 2. 波动率指标
        for period in [5, 10, 20]:
            d[f'volatility_{period}'] = c.pct_change().rolling(period).std()
            d[f'atr_{period}'] = self._calculate_atr(h, l, c, period)

        # 3. 成交量指标
        d['volume_ma_5'] = v.rolling(5).mean()
        d['volume_ma_20'] = v.rolling(20).mean()
        d['volume_ratio'] = v / v.rolling(20).mean()
        d['obv'] = (np.sign(c.diff()) * v).cumsum()  # On-Balance Volume

        # 4. 价格位置指标
        for period in [14, 20]:
            d[f'williams_r_{period}'] = self._williams_r(h, l, c, period)
            d[f'cci_{period}'] = self._cci(h, l, c, period)

        # 5. 趋势强度指标
        d['adx_14'] = self._adx(h, l, c, 14)
        d['aroon_up'], d['aroon_down'] = self._aroon(h, l, 25)

        # 6. 支撑阻力指标
        d['pivot'] = (h + l + c) / 3
        d['r1'] = 2 * d['pivot'] - l
        d['s1'] = 2 * d['pivot'] - h

        # 7. 价格形态指标
        d['doji'] = ((c - d['open']).abs() / (h - l)).fillna(0)
        d['upper_shadow'] = (h - c.where(c > d['open'], d['open'])) / (h - l)
        d['lower_shadow'] = (c.where(c < d['open'], d['open']) - l) / (h - l)

        # 8. 市场情绪指标
        d['bull_power'] = h - c.ewm(span=13).mean()
        d['bear_power'] = l - c.ewm(span=13).mean()

        logger.info(f"添加了 {len(d.columns) - len(df.columns)} 个高级指标")
        return d

    def _calculate_atr(self, high, low, close, period):
        """计算平均真实波幅 ATR"""
        tr1 = high - low
        tr2 = (high - close.shift()).abs()
        tr3 = (low - close.shift()).abs()
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        return tr.rolling(period).mean()

    def _williams_r(self, high, low, close, period):
        """威廉指标 %R"""
        highest_high = high.rolling(period).max()
        lowest_low = low.rolling(period).min()
        return -100 * (highest_high - close) / (highest_high - lowest_low)

    def _cci(self, high, low, close, period):
        """商品通道指标 CCI"""
        tp = (high + low + close) / 3
        ma = tp.rolling(period).mean()
        md = tp.rolling(period).apply(lambda x: np.abs(x - x.mean()).mean())
        return (tp - ma) / (0.015 * md)

    def _adx(self, high, low, close, period):
        """平均趋向指标 ADX"""
        # 简化版本
        plus_dm = high.diff()
        minus_dm = -low.diff()
        plus_dm[plus_dm < 0] = 0
        minus_dm[minus_dm < 0] = 0

        tr = self._calculate_atr(high, low, close, 1)
        plus_di = 100 * (plus_dm.rolling(period).mean() / tr.rolling(period).mean())
        minus_di = 100 * (minus_dm.rolling(period).mean() / tr.rolling(period).mean())

        dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di)
        adx = dx.rolling(period).mean()
        return adx

    def _aroon(self, high, low, period):
        """阿隆指标"""
        aroon_up = high.rolling(period + 1).apply(
            lambda x: float(np.argmax(x)) / period * 100
        )
        aroon_down = low.rolling(period + 1).apply(
            lambda x: float(np.argmin(x)) / period * 100
        )
        return aroon_up, aroon_down

    def add_time_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """添加时序特征"""
        d = df.copy()

        if 'date' in d.columns or isinstance(d.index, pd.DatetimeIndex):
            logger.info("添加时序特征...")

            if 'date' in d.columns:
                date_col = pd.to_datetime(d['date'])
            else:
                date_col = d.index

            # 日期特征
            d['day_of_week'] = date_col.dayofweek
            d['day_of_month'] = date_col.day
            d['month'] = date_col.month
            d['quarter'] = date_col.quarter
            d['is_month_start'] = date_col.is_month_start.astype(int)
            d['is_month_end'] = date_col.is_month_end.astype(int)
            d['is_quarter_start'] = date_col.is_quarter_start.astype(int)
            d['is_quarter_end'] = date_col.is_quarter_end.astype(int)

            # 周期性编码（正弦余弦）
            d['day_sin'] = np.sin(2 * np.pi * date_col.dayofweek / 7)
            d['day_cos'] = np.cos(2 * np.pi * date_col.dayofweek / 7)
            d['month_sin'] = np.sin(2 * np.pi * date_col.month / 12)
            d['month_cos'] = np.cos(2 * np.pi * date_col.month / 12)

            logger.info(f"添加了 {len(d.columns) - len(df.columns)} 个时序特征")

        return d

    def add_interaction_features(self, df: pd.DataFrame,
                                 key_features: list = None,
                                 degree: int = 2) -> pd.DataFrame:
        """添加特征交互"""
        if key_features is None:
            # 默认选择一些关键特征进行交互
            key_features = ['returns', 'volume_ratio', 'rsi_14', 'macd']
            key_features = [f for f in key_features if f in df.columns]

        if not key_features:
            logger.warning("没有找到关键特征，跳过特征交互")
            return df

        logger.info(f"生成特征交互 (degree={degree})...")

        d = df.copy()
        X_key = d[key_features].fillna(0)

        # 生成多项式特征
        poly = PolynomialFeatures(degree=degree, include_bias=False,
                                  interaction_only=True)
        X_poly = poly.fit_transform(X_key)

        # 获取特征名
        feature_names = poly.get_feature_names_out(key_features)

        # 只保留交互项（不包括原始特征）
        interaction_indices = [i for i, name in enumerate(feature_names)
                              if ' ' in name]  # 交互项包含空格

        X_interactions = X_poly[:, interaction_indices]
        interaction_names = [feature_names[i] for i in interaction_indices]

        # 添加到DataFrame
        for i, name in enumerate(interaction_names):
            d[f'interact_{name.replace(" ", "_")}'] = X_interactions[:, i]

        logger.info(f"添加了 {len(interaction_names)} 个交互特征")
        return d

    def select_features(self, X: np.ndarray, y: np.ndarray,
                       k: int = 50, method: str = 'f_classif') -> np.ndarray:
        """特征选择"""
        logger.info(f"特征选择: 从 {X.shape[1]} 个特征中选择 {k} 个...")

        if method == 'f_classif':
            selector = SelectKBest(f_classif, k=k)
        elif method == 'mutual_info':
            selector = SelectKBest(mutual_info_classif, k=k)
        else:
            raise ValueError(f"未知的特征选择方法: {method}")

        X_selected = selector.fit_transform(X, y)
        self.selected_features = selector.get_support(indices=True)

        logger.info(f"选择了 {X_selected.shape[1]} 个特征")
        return X_selected

    def apply_pca(self, X: np.ndarray, n_components: int = 30) -> np.ndarray:
        """主成分分析降维"""
        logger.info(f"PCA降维: {X.shape[1]} -> {n_components}...")

        self.pca = PCA(n_components=n_components)
        X_pca = self.pca.fit_transform(X)

        explained_var = self.pca.explained_variance_ratio_.sum()
        logger.info(f"保留了 {explained_var:.2%} 的方差")

        return X_pca

    def create_lag_features(self, df: pd.DataFrame,
                           columns: list = None,
                           lags: list = [1, 2, 3, 5, 10]) -> pd.DataFrame:
        """创建滞后特征"""
        if columns is None:
            columns = ['close', 'volume', 'returns']
            columns = [c for c in columns if c in df.columns]

        logger.info(f"创建滞后特征: {len(columns)} 列 x {len(lags)} 滞后期...")

        d = df.copy()
        for col in columns:
            for lag in lags:
                d[f'{col}_lag_{lag}'] = d[col].shift(lag)

        logger.info(f"添加了 {len(columns) * len(lags)} 个滞后特征")
        return d

    def create_rolling_features(self, df: pd.DataFrame,
                               columns: list = None,
                               windows: list = [5, 10, 20]) -> pd.DataFrame:
        """创建滚动窗口特征"""
        if columns is None:
            columns = ['close', 'volume']
            columns = [c for c in columns if c in df.columns]

        logger.info(f"创建滚动特征: {len(columns)} 列 x {len(windows)} 窗口...")

        d = df.copy()
        for col in columns:
            for window in windows:
                d[f'{col}_roll_mean_{window}'] = d[col].rolling(window).mean()
                d[f'{col}_roll_std_{window}'] = d[col].rolling(window).std()
                d[f'{col}_roll_min_{window}'] = d[col].rolling(window).min()
                d[f'{col}_roll_max_{window}'] = d[col].rolling(window).max()

        logger.info(f"添加了 {len(columns) * len(windows) * 4} 个滚动特征")
        return d

    def optimize_features(self, df: pd.DataFrame,
                         add_advanced: bool = True,
                         add_time: bool = True,
                         add_interactions: bool = True,
                         add_lags: bool = True,
                         add_rolling: bool = True) -> pd.DataFrame:
        """完整的特征优化流程"""
        logger.info("开始特征优化...")
        logger.info(f"原始特征数: {len(df.columns)}")

        result = df.copy()

        if add_advanced:
            result = self.add_advanced_indicators(result)

        if add_time:
            result = self.add_time_features(result)

        if add_lags:
            result = self.create_lag_features(result)

        if add_rolling:
            result = self.create_rolling_features(result)

        if add_interactions:
            result = self.add_interaction_features(result)

        # 删除无穷大和NaN
        result = result.replace([np.inf, -np.inf], np.nan)

        logger.info(f"优化后特征数: {len(result.columns)}")
        logger.info(f"新增特征数: {len(result.columns) - len(df.columns)}")

        return result


if __name__ == '__main__':
    # 测试代码
    print("特征工程优化模块")
    print("=" * 60)

    # 创建示例数据
    dates = pd.date_range('2020-01-01', periods=100, freq='D')
    df = pd.DataFrame({
        'date': dates,
        'open': np.random.randn(100).cumsum() + 100,
        'high': np.random.randn(100).cumsum() + 102,
        'low': np.random.randn(100).cumsum() + 98,
        'close': np.random.randn(100).cumsum() + 100,
        'volume': np.random.randint(1000, 10000, 100)
    })

    # 测试特征工程
    engineer = AdvancedFeatureEngineer()
    df_optimized = engineer.optimize_features(df)

    print(f"\n原始特征数: {5}")
    print(f"优化后特征数: {len(df_optimized.columns)}")
    print(f"新增特征数: {len(df_optimized.columns) - 5}")
    print("\n特征优化完成!")
