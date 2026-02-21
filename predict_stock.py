"""
股票预测脚本
"""
import pandas as pd
import numpy as np
import joblib
from pathlib import Path


def add_kdj(df, n=9):
    low_n = df['low'].rolling(window=n).min()
    high_n = df['high'].rolling(window=n).max()
    rsv = (df['close'] - low_n) / (high_n - low_n + 1e-10) * 100
    df['kdj_k'] = rsv.ewm(com=2, adjust=False).mean()
    df['kdj_d'] = df['kdj_k'].ewm(com=2, adjust=False).mean()
    df['kdj_j'] = 3 * df['kdj_k'] - 2 * df['kdj_d']
    return df


def add_obv(df):
    obv = [0]
    for i in range(1, len(df)):
        if df['close'].iloc[i] > df['close'].iloc[i-1]:
            obv.append(obv[-1] + df['volume'].iloc[i])
        elif df['close'].iloc[i] < df['close'].iloc[i-1]:
            obv.append(obv[-1] - df['volume'].iloc[i])
        else:
            obv.append(obv[-1])
    df['obv'] = obv
    df['obv_ma'] = df['obv'].rolling(window=20).mean()
    df['obv_signal'] = (df['obv'] > df['obv_ma']).astype(int)
    return df


def add_williams_r(df, n=14):
    high_n = df['high'].rolling(window=n).max()
    low_n = df['low'].rolling(window=n).min()
    df['williams_r'] = (high_n - df['close']) / (high_n - low_n + 1e-10) * -100
    return df


def add_cci(df, n=20):
    tp = (df['high'] + df['low'] + df['close']) / 3
    ma_tp = tp.rolling(window=n).mean()
    md = tp.rolling(window=n).apply(lambda x: np.abs(x - x.mean()).mean())
    df['cci'] = (tp - ma_tp) / (0.015 * md + 1e-10)
    return df


def prepare_features(df):
    """准备特征"""
    df = df.copy()

    # 基础收益率
    df['return_1d'] = df['close'].pct_change()
    df['return_5d'] = df['close'].pct_change(5)
    df['return_10d'] = df['close'].pct_change(10)
    df['return_20d'] = df['close'].pct_change(20)

    # 均线比率
    for period in [5, 10, 20, 60]:
        df[f'ma_{period}'] = df['close'].rolling(window=period).mean()
        df[f'ma_ratio_{period}'] = df['close'] / (df[f'ma_{period}'] + 1e-10)

    # MACD
    exp12 = df['close'].ewm(span=12, adjust=False).mean()
    exp26 = df['close'].ewm(span=26, adjust=False).mean()
    df['macd'] = exp12 - exp26
    df['macd_signal'] = df['macd'].ewm(span=9, adjust=False).mean()
    df['macd_hist'] = df['macd'] - df['macd_signal']

    # RSI
    delta = df['close'].diff()
    gain = delta.where(delta > 0, 0).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    df['rsi'] = 100 - (100 / (1 + gain / (loss + 1e-10)))

    # 布林带
    df['bb_mid'] = df['close'].rolling(window=20).mean()
    df['bb_std'] = df['close'].rolling(window=20).std()
    df['bb_upper'] = df['bb_mid'] + 2 * df['bb_std']
    df['bb_lower'] = df['bb_mid'] - 2 * df['bb_std']
    df['bb_width'] = (df['bb_upper'] - df['bb_lower']) / (df['bb_mid'] + 1e-10)
    df['bb_position'] = (df['close'] - df['bb_lower']) / (df['bb_upper'] - df['bb_lower'] + 1e-10)

    # ATR
    high_low = df['high'] - df['low']
    high_close = np.abs(df['high'] - df['close'].shift())
    low_close = np.abs(df['low'] - df['close'].shift())
    tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    df['atr'] = tr.rolling(window=14).mean()
    df['atr_ratio'] = df['atr'] / (df['close'] + 1e-10)

    # KDJ, OBV, Williams, CCI
    df = add_kdj(df)
    df = add_obv(df)
    df = add_williams_r(df)
    df = add_cci(df)

    # 市场特征
    if 'change_pct' in df.columns:
        df['return_rank'] = df['change_pct'].rolling(window=20).apply(
            lambda x: (x.iloc[-1] > x).sum() / len(x) if len(x) > 0 else 0.5
        )
        df['volatility_20'] = df['change_pct'].rolling(window=20).std()
    else:
        df['return_rank'] = 0.5
        df['volatility_20'] = df['return_1d'].rolling(window=20).std() * 100

    df['volatility_ratio'] = df['volatility_20'] / (df['volatility_20'].rolling(window=60).mean() + 1e-10)
    df['volume_zscore'] = (df['volume'] - df['volume'].rolling(window=20).mean()) / (
        df['volume'].rolling(window=20).std() + 1e-10
    )

    # 时间特征
    if 'date' in df.columns:
        df['date'] = pd.to_datetime(df['date'])
        df['day_of_week'] = df['date'].dt.dayofweek
        df['month'] = df['date'].dt.month
        df['quarter'] = df['date'].dt.quarter
        df['is_month_start'] = df['date'].dt.is_month_start.astype(int)
        df['is_month_end'] = df['date'].dt.is_month_end.astype(int)

    return df


def predict_stock(stock_file, target_date=None):
    """预测股票走势"""
    # 加载模型
    model = joblib.load('data/dl_models/stacking_model.pkl')
    feature_cols = joblib.load('data/dl_models/feature_cols.pkl')

    # 读取数据
    df = pd.read_csv(stock_file)

    # 标准化列名
    col_map = {
        '日期': 'date', '开盘': 'open', '收盘': 'close',
        '最高': 'high', '最低': 'low', '成交量': 'volume',
        '成交额': 'amount', '涨跌幅': 'change_pct'
    }
    df = df.rename(columns=col_map)
    df.columns = df.columns.str.lower()

    # 准备特征
    df = prepare_features(df)

    # 获取最新一行
    if target_date:
        df['date'] = pd.to_datetime(df['date'])
        row = df[df['date'] == target_date]
        if len(row) == 0:
            print(f"未找到日期 {target_date} 的数据")
            row = df.iloc[[-1]]
    else:
        row = df.iloc[[-1]]

    # 提取特征
    X = row[feature_cols].values

    # 预测
    pred = model.predict(X)[0]
    prob = model.predict_proba(X)[0]

    return {
        'date': row['date'].values[0],
        'close': row['close'].values[0],
        'prediction': '上涨' if pred == 1 else '下跌',
        'prob_up': prob[1],
        'prob_down': prob[0]
    }


if __name__ == '__main__':
    # 预测光宏科技 (688065)
    result = predict_stock('data/historical_data/sh688065.csv', '2026-02-12')
    print("\n" + "=" * 50)
    print("光宏科技 (688065.SH) 预测结果")
    print("=" * 50)
    print(f"日期: {result['date']}")
    print(f"收盘价: {result['close']}")
    print(f"预测: {result['prediction']}")
    print(f"上涨概率: {result['prob_up']*100:.2f}%")
    print(f"下跌概率: {result['prob_down']*100:.2f}%")
