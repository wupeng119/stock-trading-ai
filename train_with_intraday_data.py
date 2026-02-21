"""
使用A股分时数据训练深度学习模型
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
import zipfile
import warnings
warnings.filterwarnings('ignore')

# 机器学习库
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report

# 深度学习库
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_intraday_data(data_root, timeframe='60分钟', years=[2023, 2024], max_stocks=100):
    """加载分时数据"""
    logger.info("=" * 80)
    logger.info(f"加载 {timeframe} 分时数据")
    logger.info("=" * 80)

    data_dir = Path(data_root) / f"{timeframe}_按年汇总"

    if not data_dir.exists():
        logger.error(f"数据目录不存在: {data_dir}")
        return None

    all_data = []

    for year in years:
        zip_file = data_dir / f"{year}_60min.zip"

        if not zip_file.exists():
            logger.warning(f"文件不存在: {zip_file}")
            continue

        logger.info(f"处理文件: {zip_file.name}")

        try:
            with zipfile.ZipFile(zip_file, 'r') as zf:
                csv_files = [f for f in zf.namelist() if f.endswith('.csv')]
                logger.info(f"  找到 {len(csv_files)} 个CSV文件")

                # 限制股票数量
                csv_files = csv_files[:max_stocks]

                for i, csv_file in enumerate(csv_files):
                    try:
                        with zf.open(csv_file) as f:
                            df = pd.read_csv(f)

                            if len(df) > 0:
                                # 提取股票代码
                                stock_code = csv_file.replace('.csv', '').split('/')[-1]
                                df['code'] = stock_code
                                all_data.append(df)

                        if (i + 1) % 20 == 0:
                            logger.info(f"  已加载: {i+1}/{len(csv_files)}")

                    except Exception as e:
                        continue

        except Exception as e:
            logger.error(f"处理文件失败: {e}")
            continue

    if not all_data:
        logger.error("没有加载到任何数据!")
        return None

    # 合并数据
    df = pd.concat(all_data, ignore_index=True)
    logger.info(f"数据加载完成: {len(df)} 条记录, {df['code'].nunique()} 只股票")

    return df


def prepare_features(df):
    """准备特征和标签"""
    logger.info("=" * 80)
    logger.info("准备特征和标签")
    logger.info("=" * 80)

    # 标准化列名
    col_mapping = {
        '时间': 'datetime', '代码': 'code', '名称': 'name',
        '开盘价': 'open', '收盘价': 'close', '最高价': 'high',
        '最低价': 'low', '成交量': 'volume', '成交额': 'amount',
        '振幅': 'amplitude', '涨跌幅': 'pct_change'
    }

    df = df.rename(columns={k: v for k, v in col_mapping.items() if k in df.columns})

    # 处理重复列名
    df = df.loc[:, ~df.columns.duplicated()]

    # 确保code列是一维的
    if 'code' in df.columns:
        df['code'] = df['code'].astype(str)

    logger.info(f"数据列: {list(df.columns)}")

    # 确保必要的列存在
    required_cols = ['open', 'close', 'high', 'low', 'volume']
    for col in required_cols:
        if col not in df.columns:
            logger.error(f"缺少必要列: {col}")
            return None, None

    # 按股票分组计算特征
    features_list = []
    labels_list = []

    for code, group in df.groupby('code'):
        group = group.sort_values('datetime' if 'datetime' in group.columns else group.columns[0])
        group = group.reset_index(drop=True)

        if len(group) < 30:
            continue

        # 计算技术指标
        group['returns'] = group['close'].pct_change()
        group['ma5'] = group['close'].rolling(5).mean()
        group['ma10'] = group['close'].rolling(10).mean()
        group['ma20'] = group['close'].rolling(20).mean()
        group['std5'] = group['close'].rolling(5).std()
        group['std10'] = group['close'].rolling(10).std()
        group['vol_ma5'] = group['volume'].rolling(5).mean()
        group['vol_ratio'] = group['volume'] / group['vol_ma5']
        group['price_range'] = (group['high'] - group['low']) / group['close']
        group['upper_shadow'] = (group['high'] - group[['open', 'close']].max(axis=1)) / group['close']
        group['lower_shadow'] = (group[['open', 'close']].min(axis=1) - group['low']) / group['close']

        # RSI
        delta = group['close'].diff()
        gain = delta.where(delta > 0, 0).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs = gain / (loss + 1e-10)
        group['rsi'] = 100 - (100 / (1 + rs))

        # MACD
        exp1 = group['close'].ewm(span=12).mean()
        exp2 = group['close'].ewm(span=26).mean()
        group['macd'] = exp1 - exp2
        group['macd_signal'] = group['macd'].ewm(span=9).mean()

        # 标签: 未来5期收益率 > 0
        group['future_return'] = group['close'].shift(-5) / group['close'] - 1
        group['label'] = (group['future_return'] > 0).astype(int)

        # 删除NaN
        group = group.dropna()

        if len(group) < 10:
            continue

        # 特征列
        feature_cols = ['returns', 'ma5', 'ma10', 'ma20', 'std5', 'std10',
                       'vol_ratio', 'price_range', 'upper_shadow', 'lower_shadow',
                       'rsi', 'macd', 'macd_signal']

        # 归一化特征
        for col in ['ma5', 'ma10', 'ma20', 'std5', 'std10']:
            group[col] = group[col] / group['close']

        features_list.append(group[feature_cols].values)
        labels_list.append(group['label'].values)

    if not features_list:
        logger.error("没有生成任何特征!")
        return None, None

    X = np.vstack(features_list)
    y = np.concatenate(labels_list)

    # 处理无穷值和NaN
    X = np.nan_to_num(X, nan=0, posinf=0, neginf=0)

    logger.info(f"特征矩阵: {X.shape}")
    logger.info(f"标签分布: 0={np.sum(y==0)}, 1={np.sum(y==1)}")

    return X, y


def train_models(X, y, epochs=50):
    """训练模型"""
    logger.info("=" * 80)
    logger.info("训练模型")
    logger.info("=" * 80)

    # 数据标准化
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    # 分割数据
    X_train, X_test, y_train, y_test = train_test_split(
        X_scaled, y, test_size=0.2, random_state=42, stratify=y
    )

    logger.info(f"训练集: {len(X_train)}, 测试集: {len(X_test)}")

    results = {}

    # 1. 随机森林
    logger.info("\n训练 RandomForest...")
    rf = RandomForestClassifier(n_estimators=200, max_depth=15, random_state=42, n_jobs=-1)
    rf.fit(X_train, y_train)
    rf_pred = rf.predict(X_test)
    rf_acc = accuracy_score(y_test, rf_pred)
    results['RandomForest'] = rf_acc
    logger.info(f"RandomForest 准确率: {rf_acc:.4f} ({rf_acc*100:.2f}%)")

    # 2. 梯度提升
    logger.info("\n训练 GradientBoosting...")
    gb = GradientBoostingClassifier(n_estimators=100, max_depth=5, random_state=42)
    gb.fit(X_train, y_train)
    gb_pred = gb.predict(X_test)
    gb_acc = accuracy_score(y_test, gb_pred)
    results['GradientBoosting'] = gb_acc
    logger.info(f"GradientBoosting 准确率: {gb_acc:.4f} ({gb_acc*100:.2f}%)")

    # 3. DNN
    logger.info("\n训练 DNN...")
    dnn = keras.Sequential([
        layers.Dense(256, activation='relu', input_shape=(X_train.shape[1],)),
        layers.BatchNormalization(),
        layers.Dropout(0.3),
        layers.Dense(128, activation='relu'),
        layers.BatchNormalization(),
        layers.Dropout(0.3),
        layers.Dense(64, activation='relu'),
        layers.Dropout(0.2),
        layers.Dense(1, activation='sigmoid')
    ])

    dnn.compile(
        optimizer=keras.optimizers.Adam(learning_rate=0.001),
        loss='binary_crossentropy',
        metrics=['accuracy']
    )

    callbacks = [
        keras.callbacks.EarlyStopping(patience=10, restore_best_weights=True),
        keras.callbacks.ReduceLROnPlateau(factor=0.5, patience=5)
    ]

    dnn.fit(
        X_train, y_train,
        validation_split=0.2,
        epochs=epochs,
        batch_size=128,
        callbacks=callbacks,
        verbose=1
    )

    dnn_loss, dnn_acc = dnn.evaluate(X_test, y_test, verbose=0)
    results['DNN'] = dnn_acc
    logger.info(f"DNN 准确率: {dnn_acc:.4f} ({dnn_acc*100:.2f}%)")

    # 4. LSTM
    logger.info("\n训练 LSTM...")
    seq_len = 10
    X_seq_train, y_seq_train = create_sequences(X_train, y_train, seq_len)
    X_seq_test, y_seq_test = create_sequences(X_test, y_test, seq_len)

    lstm = keras.Sequential([
        layers.LSTM(64, return_sequences=True, input_shape=(seq_len, X_train.shape[1])),
        layers.Dropout(0.3),
        layers.LSTM(32),
        layers.Dropout(0.3),
        layers.Dense(16, activation='relu'),
        layers.Dense(1, activation='sigmoid')
    ])

    lstm.compile(
        optimizer=keras.optimizers.Adam(learning_rate=0.001),
        loss='binary_crossentropy',
        metrics=['accuracy']
    )

    lstm.fit(
        X_seq_train, y_seq_train,
        validation_split=0.2,
        epochs=epochs,
        batch_size=64,
        callbacks=callbacks,
        verbose=1
    )

    lstm_loss, lstm_acc = lstm.evaluate(X_seq_test, y_seq_test, verbose=0)
    results['LSTM'] = lstm_acc
    logger.info(f"LSTM 准确率: {lstm_acc:.4f} ({lstm_acc*100:.2f}%)")

    # 保存模型
    save_dir = Path('data/dl_models')
    save_dir.mkdir(parents=True, exist_ok=True)

    dnn.save(save_dir / 'dnn_intraday.h5')
    lstm.save(save_dir / 'lstm_intraday.h5')

    import pickle
    with open(save_dir / 'rf_intraday.pkl', 'wb') as f:
        pickle.dump(rf, f)
    with open(save_dir / 'gb_intraday.pkl', 'wb') as f:
        pickle.dump(gb, f)
    with open(save_dir / 'scaler_intraday.pkl', 'wb') as f:
        pickle.dump(scaler, f)

    logger.info("\n模型已保存到 data/dl_models/")

    return results


def create_sequences(X, y, seq_len):
    """创建序列数据"""
    X_seq, y_seq = [], []
    for i in range(len(X) - seq_len):
        X_seq.append(X[i:i+seq_len])
        y_seq.append(y[i+seq_len])
    return np.array(X_seq), np.array(y_seq)


def main():
    """主函数"""
    logger.info("=" * 80)
    logger.info("A股分时数据模型训练")
    logger.info(f"开始时间: {datetime.now()}")
    logger.info("=" * 80)

    # 数据路径
    data_root = r"D:\BaiduNetdiskDownload\A股分时数据\A股_分时数据_沪深"

    # 1. 加载数据
    df = load_intraday_data(data_root, timeframe='60分钟', years=[2023, 2024], max_stocks=200)

    if df is None:
        logger.error("数据加载失败!")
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

    for model_name, acc in results.items():
        status = "达标" if acc >= 0.9 else "未达标"
        logger.info(f"{model_name}: {acc*100:.2f}% {status}")

    # 保存结果
    import json
    with open('data/dl_models/training_results.json', 'w') as f:
        json.dump({
            'timestamp': datetime.now().isoformat(),
            'results': {k: float(v) for k, v in results.items()}
        }, f, indent=2)

    logger.info("=" * 80)


if __name__ == '__main__':
    main()
