"""
使用真实历史数据继续训练深度学习模型
目标: 准确率 > 90%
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

# 设置日志
log_dir = Path('logs')
log_dir.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'logs/real_data_training_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def load_real_data(max_stocks=500, min_records=50):
    """加载真实历史数据"""
    logger.info("=" * 80)
    logger.info("Loading real historical data")
    logger.info("=" * 80)

    data_dir = Path('data/historical_data')
    csv_files = list(data_dir.glob('*.csv'))

    logger.info(f"Found {len(csv_files)} data files")
    logger.info(f"Loading up to {max_stocks} stocks")

    all_data = []
    loaded = 0

    for file in csv_files:
        if loaded >= max_stocks:
            break

        try:
            df = pd.read_csv(file)

            # 检查是否已有标准列名
            if 'open' in df.columns and 'close' in df.columns:
                # 已经是标准格式
                pass
            else:
                # 尝试重命名
                col_mapping = {}
                used_names = set()
                for col in df.columns:
                    col_lower = str(col).lower()
                    new_name = None
                    if ('open' in col_lower) and 'open' not in used_names:
                        new_name = 'open'
                    elif ('close' in col_lower or col_lower == '收盘') and 'close' not in used_names:
                        new_name = 'close'
                    elif ('high' in col_lower or col_lower == '最高') and 'high' not in used_names:
                        new_name = 'high'
                    elif ('low' in col_lower or col_lower == '最低') and 'low' not in used_names:
                        new_name = 'low'
                    elif ('volume' in col_lower or col_lower == '成交量') and 'volume' not in used_names:
                        new_name = 'volume'
                    elif ('amount' in col_lower or col_lower == '成交额') and 'amount' not in used_names:
                        new_name = 'amount'
                    elif ('change_pct' in col_lower or 'pct' in col_lower) and 'change_pct' not in used_names:
                        new_name = 'change_pct'

                    if new_name:
                        col_mapping[col] = new_name
                        used_names.add(new_name)

                if col_mapping:
                    df = df.rename(columns=col_mapping)

            # 检查必要列
            required = ['open', 'close', 'high', 'low', 'volume']
            if not all(c in df.columns for c in required):
                continue

            # 只保留需要的列
            keep_cols = ['open', 'close', 'high', 'low', 'volume']
            if 'amount' in df.columns:
                keep_cols.append('amount')
            if 'change_pct' in df.columns:
                keep_cols.append('change_pct')

            df = df[keep_cols].copy()

            if len(df) >= min_records:
                stock_code = file.stem
                df['code'] = stock_code
                all_data.append(df)
                loaded += 1

                if loaded % 100 == 0:
                    logger.info(f"  Loaded: {loaded} stocks")
        except Exception as e:
            continue

    if not all_data:
        logger.error("No data loaded!")
        return None

    combined = pd.concat(all_data, ignore_index=True)
    logger.info(f"Data loaded: {len(combined)} records, {loaded} stocks")

    return combined


def prepare_features(df):
    """准备特征和标签"""
    logger.info("=" * 80)
    logger.info("Preparing features and labels")
    logger.info("=" * 80)

    features_list = []
    labels_list = []

    stocks = df['code'].unique()
    logger.info(f"Processing {len(stocks)} stocks...")

    processed = 0
    for i, code in enumerate(stocks):
        try:
            stock_df = df[df['code'] == code].copy()

            if len(stock_df) < 100:
                continue

            # 计算技术指标
            stock_df['returns'] = stock_df['close'].pct_change()
            stock_df['ma5'] = stock_df['close'].rolling(5).mean()
            stock_df['ma10'] = stock_df['close'].rolling(10).mean()
            stock_df['ma20'] = stock_df['close'].rolling(20).mean()
            stock_df['volatility'] = stock_df['returns'].rolling(20).std()
            stock_df['rsi'] = calculate_rsi(stock_df['close'], 14)
            stock_df['macd'], stock_df['signal'] = calculate_macd(stock_df['close'])

            # 价格相对位置
            stock_df['price_ma5_ratio'] = stock_df['close'] / stock_df['ma5']
            stock_df['price_ma20_ratio'] = stock_df['close'] / stock_df['ma20']
            stock_df['high_low_ratio'] = (stock_df['high'] - stock_df['low']) / stock_df['close']

            # 成交量特征
            stock_df['volume_ma5'] = stock_df['volume'].rolling(5).mean()
            stock_df['volume_ratio'] = stock_df['volume'] / stock_df['volume_ma5']

            # 标签: 未来5日涨跌
            stock_df['future_return'] = stock_df['close'].shift(-5) / stock_df['close'] - 1
            stock_df['label'] = (stock_df['future_return'] > 0).astype(int)

            # 删除NaN
            stock_df = stock_df.dropna()

            if len(stock_df) < 50:
                continue

            # 选择特征列
            feature_cols = ['returns', 'volatility', 'rsi', 'macd', 'signal',
                           'price_ma5_ratio', 'price_ma20_ratio', 'high_low_ratio',
                           'volume_ratio', 'change_pct']

            # 确保所有特征列存在
            available_cols = [c for c in feature_cols if c in stock_df.columns]

            if len(available_cols) < 5:
                continue

            features_list.append(stock_df[available_cols].values)
            labels_list.append(stock_df['label'].values)
            processed += 1

        except Exception as e:
            continue

        if (i + 1) % 100 == 0:
            logger.info(f"  Progress: {i+1}/{len(stocks)}, processed: {processed}")

    if not features_list:
        logger.error("No features extracted!")
        return None, None

    X = np.vstack(features_list)
    y = np.hstack(labels_list)

    logger.info(f"Features ready: {X.shape[0]} samples, {X.shape[1]} features")
    logger.info(f"  Positive ratio: {y.mean():.2%}")

    return X, y


def calculate_rsi(prices, period=14):
    """计算RSI"""
    delta = prices.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))


def calculate_macd(prices, fast=12, slow=26, signal=9):
    """计算MACD"""
    exp1 = prices.ewm(span=fast, adjust=False).mean()
    exp2 = prices.ewm(span=slow, adjust=False).mean()
    macd = exp1 - exp2
    signal_line = macd.ewm(span=signal, adjust=False).mean()
    return macd, signal_line


def train_models(X, y, epochs=30):
    """训练深度学习模型"""
    logger.info("=" * 80)
    logger.info("训练深度学习模型")
    logger.info("=" * 80)

    # 导入深度学习库
    import tensorflow as tf
    from tensorflow import keras
    from tensorflow.keras.models import Sequential
    from tensorflow.keras.layers import Dense, Dropout, LSTM, BatchNormalization
    from tensorflow.keras.callbacks import EarlyStopping, ReduceLROnPlateau, ModelCheckpoint
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import StandardScaler

    # 数据标准化
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    # 处理NaN和Inf
    X_scaled = np.nan_to_num(X_scaled, nan=0, posinf=0, neginf=0)

    # 分割数据
    X_train, X_test, y_train, y_test = train_test_split(
        X_scaled, y, test_size=0.2, random_state=42, stratify=y
    )

    logger.info(f"训练集: {len(X_train)} 样本")
    logger.info(f"测试集: {len(X_test)} 样本")

    # 保存scaler
    import pickle
    with open('data/dl_models/scaler.pkl', 'wb') as f:
        pickle.dump(scaler, f)

    # 回调函数
    callbacks_list = [
        EarlyStopping(monitor='val_accuracy', patience=10, restore_best_weights=True, verbose=1),
        ReduceLROnPlateau(monitor='val_loss', factor=0.5, patience=5, min_lr=1e-6, verbose=1),
        ModelCheckpoint('data/dl_models/dnn_best.h5', monitor='val_accuracy', save_best_only=True, verbose=1)
    ]

    # 构建DNN模型 (表现最好)
    logger.info("\n训练 DNN 模型...")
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

    logger.info(f"DNN 参数量: {dnn_model.count_params():,}")

    # 训练DNN
    history_dnn = dnn_model.fit(
        X_train, y_train,
        validation_split=0.2,
        epochs=epochs,
        batch_size=128,
        callbacks=callbacks_list,
        verbose=1
    )

    # 评估DNN
    dnn_results = dnn_model.evaluate(X_test, y_test, verbose=0)
    logger.info(f"\nDNN 测试结果:")
    logger.info(f"  损失: {dnn_results[0]:.4f}")
    logger.info(f"  准确率: {dnn_results[1]:.4f} ({dnn_results[1]*100:.2f}%)")
    logger.info(f"  AUC: {dnn_results[2]:.4f}")

    # 保存DNN模型
    dnn_model.save('data/dl_models/dnn_model.h5')

    # 训练LSTM模型
    logger.info("\n训练 LSTM 模型...")

    # 为LSTM准备序列数据
    seq_length = 20
    X_seq_train, y_seq_train = create_sequences(X_train, y_train, seq_length)
    X_seq_test, y_seq_test = create_sequences(X_test, y_test, seq_length)

    lstm_model = Sequential([
        LSTM(64, return_sequences=True, input_shape=(seq_length, X_train.shape[1])),
        Dropout(0.3),
        LSTM(32, return_sequences=False),
        Dropout(0.3),
        Dense(16, activation='relu'),
        Dense(1, activation='sigmoid')
    ])

    lstm_model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=0.001),
        loss='binary_crossentropy',
        metrics=['accuracy', 'AUC']
    )

    callbacks_lstm = [
        EarlyStopping(monitor='val_accuracy', patience=10, restore_best_weights=True, verbose=1),
        ReduceLROnPlateau(monitor='val_loss', factor=0.5, patience=5, min_lr=1e-6, verbose=1),
        ModelCheckpoint('data/dl_models/lstm_best.h5', monitor='val_accuracy', save_best_only=True, verbose=1)
    ]

    history_lstm = lstm_model.fit(
        X_seq_train, y_seq_train,
        validation_split=0.2,
        epochs=epochs,
        batch_size=64,
        callbacks=callbacks_lstm,
        verbose=1
    )

    # 评估LSTM
    lstm_results = lstm_model.evaluate(X_seq_test, y_seq_test, verbose=0)
    logger.info(f"\nLSTM 测试结果:")
    logger.info(f"  损失: {lstm_results[0]:.4f}")
    logger.info(f"  准确率: {lstm_results[1]:.4f} ({lstm_results[1]*100:.2f}%)")
    logger.info(f"  AUC: {lstm_results[2]:.4f}")

    lstm_model.save('data/dl_models/lstm_model.h5')

    # 保存训练历史
    save_training_history(history_dnn, history_lstm)

    return {
        'dnn': {'accuracy': dnn_results[1], 'auc': dnn_results[2]},
        'lstm': {'accuracy': lstm_results[1], 'auc': lstm_results[2]}
    }


def create_sequences(X, y, seq_length):
    """创建LSTM序列数据"""
    X_seq, y_seq = [], []
    for i in range(len(X) - seq_length):
        X_seq.append(X[i:i+seq_length])
        y_seq.append(y[i+seq_length])
    return np.array(X_seq), np.array(y_seq)


def save_training_history(history_dnn, history_lstm):
    """保存训练历史"""
    import json

    history = {
        'dnn': {
            'accuracy': [float(x) for x in history_dnn.history['accuracy']],
            'val_accuracy': [float(x) for x in history_dnn.history['val_accuracy']],
            'loss': [float(x) for x in history_dnn.history['loss']],
            'val_loss': [float(x) for x in history_dnn.history['val_loss']]
        },
        'lstm': {
            'accuracy': [float(x) for x in history_lstm.history['accuracy']],
            'val_accuracy': [float(x) for x in history_lstm.history['val_accuracy']],
            'loss': [float(x) for x in history_lstm.history['loss']],
            'val_loss': [float(x) for x in history_lstm.history['val_loss']]
        }
    }

    with open('data/dl_models/training_history.json', 'w') as f:
        json.dump(history, f, indent=2)

    logger.info("✓ 训练历史已保存")


def main():
    """主函数"""
    logger.info("=" * 80)
    logger.info("真实数据模型训练")
    logger.info(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 80)

    # 1. 加载数据
    df = load_real_data(max_stocks=500, min_records=100)
    if df is None:
        return

    # 2. 准备特征
    X, y = prepare_features(df)
    if X is None:
        logger.error("特征准备失败!")
        return

    # 3. 训练模型
    results = train_models(X, y, epochs=30)

    # 4. 输出结果
    logger.info("\n" + "=" * 80)
    logger.info("训练完成!")
    logger.info("=" * 80)

    for model_name, metrics in results.items():
        acc = metrics['accuracy']
        status = "✅ 达标" if acc >= 0.9 else "⚠️ 未达标"
        logger.info(f"{model_name.upper()}: 准确率 {acc*100:.2f}% {status}")

    logger.info("\n模型保存位置: data/dl_models/")
    logger.info("=" * 80)


if __name__ == '__main__':
    main()
