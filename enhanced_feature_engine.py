"""
增强特征工程模块
增加更多有效特征，提升模型预测能力
"""

import numpy as np
import pandas as pd
import logging
from typing import List, Tuple

logger = logging.getLogger(__name__)


class EnhancedFeatureEngine:
    """增强特征工程"""

    def __init__(self):
        self.feature_names = []

    def add_all_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """添加所有增强特征"""
        logger.info("添加增强特征...")

        df = self.add_price_features(df)
        df = self.add_volume_features(df)
        df = self.add_momentum_features(df)
        df = self.add_volatility_features(df)
        df = self.add_pattern_features(df)
        df = self.add_time_features(df)

        logger.info(f"特征工程完成，总特征数: {len(self.feature_names)}")
        return df

    def add_price_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """价格相关特征"""
        # 价格位置
        df['price_position'] = (df['收盘价'] - df['最低价']) / (df['最高价'] - df['最低价'] + 1e-8)

        # 开盘跳空
        df['gap'] = (df['开盘价'] / df.groupby('股票代码')['收盘价'].shift(1) - 1)

        # 上下影线
        df['upper_shadow'] = (df['最高价'] - df[['开盘价', '收盘价']].max(axis=1)) / (df['最高价'] - df['最低价'] + 1e-8)
        df['lower_shadow'] = (df[['开盘价', '收盘价']].min(axis=1) - df['最低价']) / (df['最高价'] - df['最低价'] + 1e-8)

        # 实体大小
        df['body_size'] = abs(df['收盘价'] - df['开盘价']) / (df['最高价'] - df['最低价'] + 1e-8)

        # 均线偏离度
        for ma in ['均线_5日', '均线_10日', '均线_20日', '均线_60日']:
            if ma in df.columns:
                df[f'{ma}_bias'] = (df['收盘价'] / df[ma] - 1) * 100

        self.feature_names.extend(['price_position', 'gap', 'upper_shadow', 'lower_shadow', 'body_size'])
        return df

    def add_volume_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """成交量相关特征"""
        # 成交量变化率
        df['vol_change'] = df.groupby('股票代码')['成交量(手)'].pct_change()

        # 成交量均线比
        for period in [5, 10, 20]:
            df[f'vol_ma{period}'] = df.groupby('股票代码')['成交量(手)'].transform(
                lambda x: x.rolling(period, min_periods=1).mean()
            )
            df[f'vol_ratio_{period}'] = df['成交量(手)'] / df[f'vol_ma{period}']

        # 量价背离
        df['price_vol_corr'] = df.groupby('股票代码').apply(
            lambda x: x['收盘价'].rolling(10, min_periods=5).corr(x['成交量(手)'])
        ).reset_index(level=0, drop=True)

        # OBV变化
        df['obv_change'] = df.groupby('股票代码')['成交额(元)'].pct_change()

        self.feature_names.extend(['vol_change', 'vol_ratio_5', 'vol_ratio_10', 'vol_ratio_20', 'price_vol_corr'])
        return df

    def add_momentum_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """动量特征"""
        # 多周期收益率
        for period in [1, 3, 5, 10, 20]:
            df[f'return_{period}d'] = df.groupby('股票代码')['收盘价'].pct_change(period)

        # 动量
        df['momentum_5'] = df['return_5d']
        df['momentum_10'] = df['return_10d']
        df['momentum_20'] = df['return_20d']

        # 加速度（动量变化）
        df['acceleration'] = df['momentum_5'] - df.groupby('股票代码')['momentum_5'].shift(5)

        # RSI变化
        if 'RSI_6日指标' in df.columns:
            df['rsi_change'] = df.groupby('股票代码')['RSI_6日指标'].diff()
            df['rsi_oversold'] = (df['RSI_6日指标'] < 30).astype(int)
            df['rsi_overbought'] = (df['RSI_6日指标'] > 70).astype(int)

        self.feature_names.extend(['return_1d', 'return_5d', 'return_10d', 'momentum_5', 'acceleration'])
        return df

    def add_volatility_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """波动率特征"""
        # 历史波动率
        for period in [5, 10, 20]:
            df[f'volatility_{period}'] = df.groupby('股票代码')['涨幅(%)'].transform(
                lambda x: x.rolling(period, min_periods=3).std()
            )

        # ATR（真实波动幅度）
        df['tr'] = np.maximum(
            df['最高价'] - df['最低价'],
            np.maximum(
                abs(df['最高价'] - df.groupby('股票代码')['收盘价'].shift(1)),
                abs(df['最低价'] - df.groupby('股票代码')['收盘价'].shift(1))
            )
        )
        df['atr_14'] = df.groupby('股票代码')['tr'].transform(lambda x: x.rolling(14, min_periods=5).mean())
        df['atr_ratio'] = df['tr'] / df['atr_14']

        # 布林带宽度
        if 'BOLL_上轨' in df.columns and 'BOLL_下轨' in df.columns:
            df['bb_width'] = (df['BOLL_上轨'] - df['BOLL_下轨']) / df['BOLL_中轨']
            df['bb_position'] = (df['收盘价'] - df['BOLL_下轨']) / (df['BOLL_上轨'] - df['BOLL_下轨'] + 1e-8)

        self.feature_names.extend(['volatility_5', 'volatility_10', 'atr_14', 'atr_ratio'])
        return df

    def add_pattern_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """形态特征"""
        # 连续涨跌天数
        df['up_day'] = (df['涨幅(%)'] > 0).astype(int)
        df['consecutive_up'] = df.groupby('股票代码')['up_day'].transform(
            lambda x: x.groupby((x != x.shift()).cumsum()).cumcount() + 1
        ) * df['up_day']

        df['down_day'] = (df['涨幅(%)'] < 0).astype(int)
        df['consecutive_down'] = df.groupby('股票代码')['down_day'].transform(
            lambda x: x.groupby((x != x.shift()).cumsum()).cumcount() + 1
        ) * df['down_day']

        # 均线多头/空头排列
        if all(col in df.columns for col in ['均线_5日', '均线_10日', '均线_20日']):
            df['ma_bullish'] = ((df['均线_5日'] > df['均线_10日']) & (df['均线_10日'] > df['均线_20日'])).astype(int)
            df['ma_bearish'] = ((df['均线_5日'] < df['均线_10日']) & (df['均线_10日'] < df['均线_20日'])).astype(int)

        # 金叉/死叉
        if '均线_5日' in df.columns and '均线_10日' in df.columns:
            ma5_prev = df.groupby('股票代码')['均线_5日'].shift(1)
            ma10_prev = df.groupby('股票代码')['均线_10日'].shift(1)
            df['golden_cross'] = ((df['均线_5日'] > df['均线_10日']) & (ma5_prev <= ma10_prev)).astype(int)
            df['death_cross'] = ((df['均线_5日'] < df['均线_10日']) & (ma5_prev >= ma10_prev)).astype(int)

        self.feature_names.extend(['consecutive_up', 'consecutive_down', 'ma_bullish', 'golden_cross'])
        return df

    def add_time_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """时间特征"""
        if '日期' in df.columns:
            df['日期'] = pd.to_datetime(df['日期'])
            df['day_of_week'] = df['日期'].dt.dayofweek
            df['month'] = df['日期'].dt.month
            df['quarter'] = df['日期'].dt.quarter

            # 周一效应
            df['is_monday'] = (df['day_of_week'] == 0).astype(int)
            # 周五效应
            df['is_friday'] = (df['day_of_week'] == 4).astype(int)

            # 月初/月末
            df['is_month_start'] = (df['日期'].dt.day <= 5).astype(int)
            df['is_month_end'] = (df['日期'].dt.day >= 25).astype(int)

        self.feature_names.extend(['day_of_week', 'month', 'is_monday', 'is_friday'])
        return df

    def create_labels(self, df: pd.DataFrame, threshold: float = 0.01) -> pd.DataFrame:
        """
        创建优化的标签

        参数:
            threshold: 涨幅阈值，默认1%
        """
        # 次日收益率
        df['next_return'] = df.groupby('股票代码')['收盘价'].shift(-1) / df['收盘价'] - 1

        # 二分类标签：涨幅>threshold为1
        df['label_binary'] = (df['next_return'] > threshold).astype(int)

        # 三分类标签：涨>1%, 跌<-1%, 其他
        df['label_ternary'] = 1  # 默认持平
        df.loc[df['next_return'] > threshold, 'label_ternary'] = 2  # 涨
        df.loc[df['next_return'] < -threshold, 'label_ternary'] = 0  # 跌

        # 回归标签：直接使用收益率
        df['label_regression'] = df['next_return']

        return df

    def get_feature_importance(self, X: np.ndarray, y: np.ndarray, feature_names: List[str]) -> pd.DataFrame:
        """计算特征重要性"""
        from sklearn.ensemble import RandomForestClassifier

        rf = RandomForestClassifier(n_estimators=50, max_depth=10, random_state=42, n_jobs=-1)
        rf.fit(X, y)

        importance_df = pd.DataFrame({
            'feature': feature_names,
            'importance': rf.feature_importances_
        }).sort_values('importance', ascending=False)

        return importance_df


def main():
    """测试特征工程"""
    print("=" * 60)
    print("增强特征工程测试")
    print("=" * 60)

    # 加载数据
    data_path = 'C:/Users/55155/quant_trading_pdf/data/cleaned/cleaned_stocks.parquet'
    df = pd.read_parquet(data_path)
    print(f"原始数据: {len(df)} 条, {df.shape[1]} 列")

    # 采样
    df = df.sample(n=50000, random_state=42)

    # 特征工程
    engine = EnhancedFeatureEngine()
    df = engine.add_all_features(df)
    df = engine.create_labels(df)

    print(f"增强后: {len(df)} 条, {df.shape[1]} 列")
    print(f"新增特征: {len(engine.feature_names)}")
    print(f"特征列表: {engine.feature_names[:10]}...")

    # 保存
    output_path = 'C:/Users/55155/quant_trading_pdf/data/cleaned/enhanced_features.parquet'
    df.to_parquet(output_path, index=False)
    print("增强特征已保存")


if __name__ == '__main__':
    main()
