"""
简化版综合训练系统 - 直接使用列索引
Simplified Comprehensive Training System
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
import time
import warnings
warnings.filterwarnings('ignore')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'logs/simple_training_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def load_and_train():
    """加载数据并训练"""
    logger.info("=" * 80)
    logger.info("简化版综合训练系统")
    logger.info("=" * 80)

    # 1. 加载tushare数据
    logger.info("\n步骤 1: 加载tushare数据")
    data_dir = Path('data/historical_data')
    csv_files = list(data_dir.glob('*.csv'))[:500]  # 加载500只股票

    all_data = []
    for i, file in enumerate(csv_files):
        try:
            df = pd.read_csv(file, encoding='utf-8-sig')
            # 使用列索引而不是列名
            # 列顺序: 股票代码,日期,开盘,最高,最低,收盘,pre_close,涨跌额,涨跌幅,成交量,成交额,振幅,换手率,symbol
            df.columns = ['code', 'date', 'open', 'high', 'low', 'close', 'pre_close',
                         'change', 'pct_change', 'volume', 'amount', 'amplitude', 'turnover', 'symbol']
            all_data.append(df)

            if (i + 1) % 100 == 0:
                logger.info(f"  加载进度: {i+1}/{len(csv_files)}")
        except Exception as e:
            continue

    if not all_data:
        logger.error("没有加载到数据")
        return

    combined_df = pd.concat(all_data, ignore_index=True)
    logger.info(f"✓ 数据加载完成: {len(combined_df)} 条记录")

    # 2. 计算特征
    logger.info("\n步骤 2: 计算技术指标")

    # 按股票分组计算
    features_list = []
    labels_list = []

    for symbol in combined_df['symbol'].unique()[:50]:  # 使用前50只股票
        stock_df = combined_df[combined_df['symbol'] == symbol].copy()
        stock_df = stock_df.sort_values('date')

        if len(stock_df) < 100:
            continue

        # 计算特征
        features = pd.DataFrame()

        # 价格特征
        features['returns'] = stock_df['close'].pct_change()
        features['log_returns'] = np.log(stock_df['close'] / stock_df['close'].shift(1))

        # 移动平均
        for period in [5, 10, 20]:
            features[f'ma_{period}'] = stock_df['close'].rolling(period).mean()
            features[f'ma_ratio_{period}'] = stock_df['close'] / features[f'ma_{period}']

        # 波动率
        features['volatility_5'] = stock_df['close'].pct_change().rolling(5).std()
        features['volatility_20'] = stock_df['close'].pct_change().rolling(20).std()

        # 成交量特征
        features['volume_ma_5'] = stock_df['volume'].rolling(5).mean()
        features['volume_ratio'] = stock_df['volume'] / features['volume_ma_5']

        # RSI
        delta = stock_df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs = gain / loss
        features['rsi'] = 100 - (100 / (1 + rs))

        # 删除缺失值
        features = features.dropna()

        if len(features) < 50:
            continue

        # 创建标签
        labels = (stock_df['close'].shift(-1) > stock_df['close']).astype(int)
        labels = labels.loc[features.index]

        features_list.append(features)
        labels_list.append(labels)

    if not features_list:
        logger.error("没有足够的特征数据")
        return

    X = pd.concat(features_list, ignore_index=True)
    y = pd.concat(labels_list, ignore_index=True)

    logger.info(f"✓ 特征计算完成: {len(X)} 样本, {X.shape[1]} 特征")

    # 3. 训练模型
    logger.info("\n步骤 3: 训练模型")

    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import StandardScaler
    from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
    from sklearn.metrics import accuracy_score, f1_score, classification_report
    import joblib

    # 划分数据
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    # 标准化
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    logger.info(f"训练集: {len(X_train)} 样本")
    logger.info(f"测试集: {len(X_test)} 样本")

    # 保存scaler
    Path('models/comprehensive_trained').mkdir(parents=True, exist_ok=True)
    joblib.dump(scaler, 'models/comprehensive_trained/scaler.pkl')

    # 训练RandomForest
    logger.info("\n训练 RandomForest...")
    rf_model = RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1)
    rf_model.fit(X_train_scaled, y_train)
    y_pred_rf = rf_model.predict(X_test_scaled)

    rf_acc = accuracy_score(y_test, y_pred_rf)
    rf_f1 = f1_score(y_test, y_pred_rf)

    logger.info(f"✓ RandomForest 完成:")
    logger.info(f"  准确率: {rf_acc:.4f}")
    logger.info(f"  F1分数: {rf_f1:.4f}")

    joblib.dump(rf_model, 'models/comprehensive_trained/randomforest_model.pkl')

    # 训练GradientBoosting
    logger.info("\n训练 GradientBoosting...")
    gb_model = GradientBoostingClassifier(n_estimators=100, random_state=42)
    gb_model.fit(X_train_scaled, y_train)
    y_pred_gb = gb_model.predict(X_test_scaled)

    gb_acc = accuracy_score(y_test, y_pred_gb)
    gb_f1 = f1_score(y_test, y_pred_gb)

    logger.info(f"✓ GradientBoosting 完成:")
    logger.info(f"  准确率: {gb_acc:.4f}")
    logger.info(f"  F1分数: {gb_f1:.4f}")

    joblib.dump(gb_model, 'models/comprehensive_trained/gradientboosting_model.pkl')

    # 训练深度学习模型
    try:
        import tensorflow as tf
        from tensorflow import keras
        from tensorflow.keras import layers

        logger.info("\n训练 LSTM...")

        # 重塑数据
        X_train_lstm = X_train_scaled.reshape((X_train_scaled.shape[0], X_train_scaled.shape[1], 1))
        X_test_lstm = X_test_scaled.reshape((X_test_scaled.shape[0], X_test_scaled.shape[1], 1))

        # 构建LSTM模型
        lstm_model = keras.Sequential([
            layers.LSTM(64, return_sequences=True, input_shape=(X_train_scaled.shape[1], 1)),
            layers.Dropout(0.3),
            layers.LSTM(32),
            layers.Dropout(0.3),
            layers.Dense(16, activation='relu'),
            layers.Dense(1, activation='sigmoid')
        ])

        lstm_model.compile(optimizer='adam', loss='binary_crossentropy', metrics=['accuracy'])

        history = lstm_model.fit(
            X_train_lstm, y_train,
            validation_split=0.2,
            epochs=20,
            batch_size=64,
            verbose=0,
            callbacks=[keras.callbacks.EarlyStopping(patience=3, restore_best_weights=True)]
        )

        y_pred_lstm = (lstm_model.predict(X_test_lstm) > 0.5).astype(int).flatten()

        lstm_acc = accuracy_score(y_test, y_pred_lstm)
        lstm_f1 = f1_score(y_test, y_pred_lstm)

        logger.info(f"✓ LSTM 完成:")
        logger.info(f"  准确率: {lstm_acc:.4f}")
        logger.info(f"  F1分数: {lstm_f1:.4f}")

        lstm_model.save('models/comprehensive_trained/lstm_model.h5')

    except Exception as e:
        logger.warning(f"深度学习模型训练失败: {e}")

    # 4. 保存结果
    logger.info("\n" + "=" * 80)
    logger.info("训练完成！")
    logger.info("=" * 80)
    logger.info(f"模型保存位置: models/comprehensive_trained/")
    logger.info(f"\n模型性能汇总:")
    logger.info(f"  RandomForest    - 准确率: {rf_acc:.4f}, F1: {rf_f1:.4f}")
    logger.info(f"  GradientBoosting - 准确率: {gb_acc:.4f}, F1: {gb_f1:.4f}")
    if 'lstm_acc' in locals():
        logger.info(f"  LSTM            - 准确率: {lstm_acc:.4f}, F1: {lstm_f1:.4f}")


if __name__ == '__main__':
    load_and_train()
