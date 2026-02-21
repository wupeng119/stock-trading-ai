"""
使用本地大数据源训练模型
Train models with local large dataset
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import os
import numpy as np
import pandas as pd
from pathlib import Path
import logging
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

from local_data_source import LocalDataSource

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_training_data(ds: LocalDataSource, num_stocks: int = 200, years: list = [2023, 2024]):
    """加载训练数据"""
    logger.info("=" * 80)
    logger.info("Loading training data from local source")
    logger.info("=" * 80)

    # 获取股票列表
    all_stocks = ds.get_stock_list_from_data('60分钟', 2024)
    logger.info(f"Total stocks available: {len(all_stocks)}")

    # 选择股票
    selected_stocks = all_stocks[:num_stocks]
    logger.info(f"Selected {len(selected_stocks)} stocks for training")

    # 批量加载数据
    logger.info(f"Loading data for years: {years}")
    df = ds.load_minute_data_batch(selected_stocks, '60分钟', years)

    if df.empty:
        logger.error("No data loaded!")
        return None

    logger.info(f"Data loaded: {len(df)} records")
    logger.info(f"Columns: {list(df.columns)}")

    return df


def prepare_features(df: pd.DataFrame):
    """准备特征"""
    logger.info("=" * 80)
    logger.info("Preparing features")
    logger.info("=" * 80)

    features_list = []
    labels_list = []

    stocks = df['code'].unique()
    logger.info(f"Processing {len(stocks)} stocks...")

    processed = 0
    for i, code in enumerate(stocks):
        try:
            stock_df = df[df['code'] == code].copy()
            stock_df = stock_df.sort_values('datetime')

            if len(stock_df) < 100:
                continue

            # 计算技术指标
            stock_df['returns'] = stock_df['close'].pct_change()
            stock_df['ma5'] = stock_df['close'].rolling(5).mean()
            stock_df['ma10'] = stock_df['close'].rolling(10).mean()
            stock_df['ma20'] = stock_df['close'].rolling(20).mean()
            stock_df['volatility'] = stock_df['returns'].rolling(20).std()

            # RSI
            delta = stock_df['close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
            rs = gain / loss
            stock_df['rsi'] = 100 - (100 / (1 + rs))

            # MACD
            exp1 = stock_df['close'].ewm(span=12, adjust=False).mean()
            exp2 = stock_df['close'].ewm(span=26, adjust=False).mean()
            stock_df['macd'] = exp1 - exp2
            stock_df['signal'] = stock_df['macd'].ewm(span=9, adjust=False).mean()

            # 价格比率
            stock_df['price_ma5_ratio'] = stock_df['close'] / stock_df['ma5']
            stock_df['price_ma20_ratio'] = stock_df['close'] / stock_df['ma20']
            stock_df['high_low_ratio'] = (stock_df['high'] - stock_df['low']) / stock_df['close']

            # 成交量
            vol_ma5 = stock_df['volume'].rolling(5).mean()
            stock_df['volume_ratio'] = stock_df['volume'] / vol_ma5

            # 标签: 未来4个周期涨跌 (60分钟 * 4 = 1天)
            stock_df['future_return'] = stock_df['close'].shift(-4) / stock_df['close'] - 1
            stock_df['label'] = (stock_df['future_return'] > 0).astype(int)

            # 删除NaN
            stock_df = stock_df.dropna()

            if len(stock_df) < 50:
                continue

            # 选择特征列
            feature_cols = ['returns', 'volatility', 'rsi', 'macd', 'signal',
                           'price_ma5_ratio', 'price_ma20_ratio', 'high_low_ratio',
                           'volume_ratio', 'change_pct']

            available_cols = [c for c in feature_cols if c in stock_df.columns]

            if len(available_cols) < 5:
                continue

            features_list.append(stock_df[available_cols].values)
            labels_list.append(stock_df['label'].values)
            processed += 1

        except Exception as e:
            continue

        if (i + 1) % 50 == 0:
            logger.info(f"  Progress: {i+1}/{len(stocks)}, processed: {processed}")

    if not features_list:
        logger.error("No features extracted!")
        return None, None

    X = np.vstack(features_list)
    y = np.hstack(labels_list)

    logger.info(f"Features ready: {X.shape[0]} samples, {X.shape[1]} features")
    logger.info(f"Positive ratio: {y.mean():.2%}")

    return X, y


def train_models(X, y, epochs=30):
    """训练模型"""
    logger.info("=" * 80)
    logger.info("Training models")
    logger.info("=" * 80)

    import tensorflow as tf
    from tensorflow import keras
    from tensorflow.keras.models import Sequential
    from tensorflow.keras.layers import Dense, Dropout, LSTM, BatchNormalization
    from tensorflow.keras.callbacks import EarlyStopping, ReduceLROnPlateau, ModelCheckpoint
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import StandardScaler
    import pickle

    # 数据标准化
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    X_scaled = np.nan_to_num(X_scaled, nan=0, posinf=0, neginf=0)

    # 分割数据
    X_train, X_test, y_train, y_test = train_test_split(
        X_scaled, y, test_size=0.2, random_state=42, stratify=y
    )

    logger.info(f"Train set: {len(X_train)} samples")
    logger.info(f"Test set: {len(X_test)} samples")

    # 保存scaler
    Path('data/dl_models').mkdir(parents=True, exist_ok=True)
    with open('data/dl_models/scaler.pkl', 'wb') as f:
        pickle.dump(scaler, f)

    # 回调
    callbacks_list = [
        EarlyStopping(monitor='val_accuracy', patience=10, restore_best_weights=True, verbose=1),
        ReduceLROnPlateau(monitor='val_loss', factor=0.5, patience=5, min_lr=1e-6, verbose=1),
        ModelCheckpoint('data/dl_models/dnn_best.h5', monitor='val_accuracy', save_best_only=True, verbose=1)
    ]

    # DNN模型
    logger.info("\nTraining DNN model...")
    dnn_model = Sequential([
        Dense(256, activation='relu', input_shape=(X_train.shape[1],)),
        BatchNormalization(),
        Dropout(0.3),
        Dense(128, activation='relu'),
        BatchNormalization(),
        Dropout(0.3),
        Dense(64, activation='relu'),
        BatchNormalization(),
        Dropout(0.2),
        Dense(32, activation='relu'),
        Dropout(0.2),
        Dense(1, activation='sigmoid')
    ])

    dnn_model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=0.001),
        loss='binary_crossentropy',
        metrics=['accuracy', 'AUC']
    )

    logger.info(f"DNN parameters: {dnn_model.count_params():,}")

    history_dnn = dnn_model.fit(
        X_train, y_train,
        validation_split=0.2,
        epochs=epochs,
        batch_size=128,
        callbacks=callbacks_list,
        verbose=1
    )

    # 评估
    dnn_results = dnn_model.evaluate(X_test, y_test, verbose=0)
    logger.info(f"\nDNN Test Results:")
    logger.info(f"  Loss: {dnn_results[0]:.4f}")
    logger.info(f"  Accuracy: {dnn_results[1]:.4f} ({dnn_results[1]*100:.2f}%)")
    logger.info(f"  AUC: {dnn_results[2]:.4f}")

    dnn_model.save('data/dl_models/dnn_model.h5')

    return {
        'dnn': {'accuracy': dnn_results[1], 'auc': dnn_results[2], 'loss': dnn_results[0]}
    }


def main():
    """主函数"""
    logger.info("=" * 80)
    logger.info("Training with Local Large Dataset")
    logger.info(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 80)

    # 初始化数据源
    ds = LocalDataSource()

    # 加载数据
    df = load_training_data(ds, num_stocks=300, years=[2023, 2024])
    if df is None:
        return

    # 准备特征
    X, y = prepare_features(df)
    if X is None:
        logger.error("Feature preparation failed!")
        return

    # 训练模型
    results = train_models(X, y, epochs=30)

    # 输出结果
    logger.info("\n" + "=" * 80)
    logger.info("Training completed!")
    logger.info("=" * 80)

    for model_name, metrics in results.items():
        acc = metrics['accuracy']
        auc = metrics['auc']
        logger.info(f"{model_name.upper()}: Accuracy {acc*100:.2f}%, AUC {auc:.4f}")

    logger.info("\nModels saved to: data/dl_models/")
    logger.info("=" * 80)


if __name__ == '__main__':
    main()
