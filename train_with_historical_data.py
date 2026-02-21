# -*- coding: utf-8 -*-
"""
使用本地历史数据训练ML模型
"""
import pandas as pd
import numpy as np
from pathlib import Path
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
import pickle
import logging
import warnings
warnings.filterwarnings('ignore')

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def load_stock_data(data_dir: Path, max_stocks: int = 500):
    """加载股票数据"""
    all_data = []

    # 获取所有CSV文件
    files = list(data_dir.glob('sz*.csv')) + list(data_dir.glob('sh*.csv'))
    logger.info(f"Found {len(files)} stock files")

    for i, f in enumerate(files[:max_stocks]):
        try:
            df = pd.read_csv(f)

            # 列名映射
            col_map = {
                '开盘': 'open', '最高': 'high', '最低': 'low', '收盘': 'close',
                '成交量': 'volume', '成交额': 'amount', '换手率': 'turnover',
                '日期': 'date', '股票代码': 'code', '涨跌幅': 'change_pct'
            }
            df = df.rename(columns=col_map)

            if 'close' not in df.columns or len(df) < 30:
                continue

            df['symbol'] = f.stem
            all_data.append(df)

        except Exception as e:
            continue

        if (i + 1) % 100 == 0:
            logger.info(f"Loaded {i+1}/{min(len(files), max_stocks)} stocks")

    if not all_data:
        return None

    combined = pd.concat(all_data, ignore_index=True)
    logger.info(f"Total records: {len(combined)}")
    return combined

def extract_features(df: pd.DataFrame) -> pd.DataFrame:
    """提取特征"""
    features = pd.DataFrame()

    close = df['close'].values
    high = df['high'].values
    low = df['low'].values
    volume = df['volume'].values if 'volume' in df.columns else np.ones(len(df))

    # 价格特征
    features['price_position'] = (close - low) / (high - low + 1e-10)
    features['price_change'] = np.concatenate([[0], np.diff(close) / close[:-1]])

    # 成交量特征
    vol_mean = pd.Series(volume).rolling(5, min_periods=1).mean().values
    features['volume_ratio'] = volume / (vol_mean + 1)

    # 振幅
    features['amplitude'] = (high - low) / (close + 1e-10)

    # 移动平均
    ma5 = pd.Series(close).rolling(5, min_periods=1).mean().values
    ma10 = pd.Series(close).rolling(10, min_periods=1).mean().values
    ma20 = pd.Series(close).rolling(20, min_periods=1).mean().values

    features['ma5_ratio'] = close / (ma5 + 1e-10)
    features['ma10_ratio'] = close / (ma10 + 1e-10)
    features['ma20_ratio'] = close / (ma20 + 1e-10)

    # RSI
    delta = pd.Series(close).diff()
    gain = delta.where(delta > 0, 0).rolling(14, min_periods=1).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(14, min_periods=1).mean()
    rs = gain / (loss + 1e-10)
    features['rsi'] = 100 - (100 / (1 + rs))

    return features.fillna(0)

def create_labels(df: pd.DataFrame, forward_days: int = 5, threshold: float = 0.03) -> np.ndarray:
    """创建标签：未来N天涨幅超过阈值为1，否则为0"""
    close = df['close'].values
    labels = np.zeros(len(close))

    for i in range(len(close) - forward_days):
        future_return = (close[i + forward_days] - close[i]) / close[i]
        labels[i] = 1 if future_return > threshold else 0

    return labels

def train_models(X: np.ndarray, y: np.ndarray, output_dir: Path):
    """训练模型"""
    # 分割数据
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    # 标准化
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    # 保存scaler
    with open(output_dir / 'scaler_main_local_data.pkl', 'wb') as f:
        pickle.dump(scaler, f)
    logger.info("Saved scaler")

    # 训练RandomForest
    logger.info("Training RandomForest...")
    rf = RandomForestClassifier(n_estimators=100, max_depth=10, random_state=42, n_jobs=-1)
    rf.fit(X_train_scaled, y_train)
    rf_score = rf.score(X_test_scaled, y_test)
    logger.info(f"RandomForest accuracy: {rf_score:.4f}")

    with open(output_dir / 'RandomForest_local_data.pkl', 'wb') as f:
        pickle.dump(rf, f)

    # 训练GradientBoosting
    logger.info("Training GradientBoosting...")
    gb = GradientBoostingClassifier(n_estimators=100, max_depth=5, random_state=42)
    gb.fit(X_train_scaled, y_train)
    gb_score = gb.score(X_test_scaled, y_test)
    logger.info(f"GradientBoosting accuracy: {gb_score:.4f}")

    with open(output_dir / 'GradientBoosting_local_data.pkl', 'wb') as f:
        pickle.dump(gb, f)

    return {'RandomForest': rf_score, 'GradientBoosting': gb_score}

def main():
    logger.info("=" * 60)
    logger.info("ML Model Training with Historical Data")
    logger.info("=" * 60)

    data_dir = Path('data/historical_data')
    output_dir = Path('data/ml_models')
    output_dir.mkdir(parents=True, exist_ok=True)

    # 加载数据
    logger.info("Loading stock data...")
    df = load_stock_data(data_dir, max_stocks=500)

    if df is None or len(df) < 1000:
        logger.error("Not enough data!")
        return

    logger.info(f"Loaded {len(df)} records")

    # 按股票分组处理
    all_features = []
    all_labels = []

    for symbol, group in df.groupby('symbol'):
        if len(group) < 30:
            continue

        group = group.sort_values('date').reset_index(drop=True)
        features = extract_features(group)
        labels = create_labels(group)

        # 去掉最后几天（没有标签）
        valid_idx = labels != 0
        if valid_idx.sum() > 10:
            all_features.append(features.values[:-5])
            all_labels.append(labels[:-5])

    if not all_features:
        logger.error("No valid features!")
        return

    X = np.vstack(all_features)
    y = np.concatenate(all_labels)

    logger.info(f"Training data shape: {X.shape}")
    logger.info(f"Positive samples: {y.sum():.0f} ({y.mean()*100:.1f}%)")

    # 训练模型
    scores = train_models(X, y, output_dir)

    logger.info("=" * 60)
    logger.info("Training Complete!")
    logger.info(f"RandomForest: {scores['RandomForest']:.4f}")
    logger.info(f"GradientBoosting: {scores['GradientBoosting']:.4f}")
    logger.info("=" * 60)

if __name__ == '__main__':
    main()
