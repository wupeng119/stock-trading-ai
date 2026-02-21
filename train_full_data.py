"""
全量数据训练与优化
使用全部5112只股票数据
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import os
os.chdir(r"C:\Users\55155\quant_trading_pdf")

import numpy as np
import pandas as pd
from pathlib import Path
import pickle
import zipfile
import logging
from datetime import datetime
import json
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
import warnings
warnings.filterwarnings('ignore')

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def load_all_data(year=2024, batch_size=500):
    """分批加载全部股票数据"""
    data_root = Path(r"D:\BaiduNetdiskDownload\A股分时数据\A股_分时数据_沪深")
    zip_file = data_root / "60分钟_按年汇总" / f"{year}_60min.zip"

    all_data = []

    with zipfile.ZipFile(zip_file, 'r') as zf:
        csv_files = [f for f in zf.namelist() if f.endswith('.csv')]
        total = len(csv_files)
        logger.info(f"总股票数: {total}")

        for i, csv_file in enumerate(csv_files):
            try:
                with zf.open(csv_file) as f:
                    df = pd.read_csv(f)
                    if len(df) >= 30:
                        df['code'] = csv_file.replace('.csv', '').split('/')[-1]
                        all_data.append(df)
            except:
                continue

            if (i + 1) % batch_size == 0:
                logger.info(f"加载进度: {i+1}/{total} ({(i+1)/total*100:.1f}%)")

    logger.info(f"有效股票数: {len(all_data)}")
    return all_data


def calculate_features(df):
    """计算技术指标特征"""
    df = df.copy()

    # 基础特征
    df['returns'] = df['close'].pct_change()
    df['ma5'] = df['close'].rolling(5).mean() / df['close']
    df['ma10'] = df['close'].rolling(10).mean() / df['close']
    df['ma20'] = df['close'].rolling(20).mean() / df['close']
    df['std5'] = df['close'].rolling(5).std() / df['close']
    df['std10'] = df['close'].rolling(10).std() / df['close']

    # 成交量特征
    df['vol_ma5'] = df['volume'].rolling(5).mean()
    df['vol_ratio'] = df['volume'] / (df['vol_ma5'] + 1e-10)

    # K线形态
    df['price_range'] = (df['high'] - df['low']) / df['close']
    df['upper_shadow'] = (df['high'] - df[['open', 'close']].max(axis=1)) / df['close']
    df['lower_shadow'] = (df[['open', 'close']].min(axis=1) - df['low']) / df['close']

    # RSI
    delta = df['close'].diff()
    gain = delta.where(delta > 0, 0).rolling(14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
    df['rsi'] = 100 - (100 / (1 + gain / (loss + 1e-10)))

    # MACD
    exp1 = df['close'].ewm(span=12).mean()
    exp2 = df['close'].ewm(span=26).mean()
    df['macd'] = exp1 - exp2
    df['macd_signal'] = df['macd'].ewm(span=9).mean()

    # 目标变量: 未来5周期收益率
    df['future_return'] = df['close'].shift(-5) / df['close'] - 1
    df['target'] = (df['future_return'] > 0.02).astype(int)  # 涨幅>2%为正样本

    return df


def prepare_training_data(all_data):
    """准备训练数据"""
    feature_cols = ['returns', 'ma5', 'ma10', 'ma20', 'std5', 'std10',
                   'vol_ratio', 'price_range', 'upper_shadow', 'lower_shadow',
                   'rsi', 'macd', 'macd_signal']

    X_list = []
    y_list = []

    logger.info("计算特征...")
    for i, df in enumerate(all_data):
        col_mapping = {'时间': 'datetime', '开盘价': 'open', '收盘价': 'close',
                      '最高价': 'high', '最低价': 'low', '成交量': 'volume'}
        df = df.rename(columns={k: v for k, v in col_mapping.items() if k in df.columns})
        df = df.sort_values('datetime').reset_index(drop=True)

        df = calculate_features(df)
        df = df.dropna()

        if len(df) > 0:
            X_list.append(df[feature_cols].values)
            y_list.append(df['target'].values)

        if (i + 1) % 1000 == 0:
            logger.info(f"特征计算进度: {i+1}/{len(all_data)}")

    X = np.vstack(X_list)
    y = np.concatenate(y_list)

    # 清理异常值
    X = np.nan_to_num(X, nan=0, posinf=0, neginf=0)

    logger.info(f"训练样本数: {len(X)}")
    logger.info(f"正样本比例: {y.mean()*100:.2f}%")

    return X, y, feature_cols


def train_models(X, y):
    """训练模型"""
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    # 标准化
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    logger.info(f"训练集: {len(X_train)}, 测试集: {len(X_test)}")

    # RandomForest
    logger.info("训练RandomForest...")
    rf = RandomForestClassifier(
        n_estimators=200,
        max_depth=15,
        min_samples_split=50,
        min_samples_leaf=20,
        n_jobs=-1,
        random_state=42
    )
    rf.fit(X_train_scaled, y_train)
    rf_acc = rf.score(X_test_scaled, y_test)
    logger.info(f"RandomForest准确率: {rf_acc*100:.2f}%")

    # GradientBoosting
    logger.info("训练GradientBoosting...")
    gb = GradientBoostingClassifier(
        n_estimators=150,
        max_depth=8,
        learning_rate=0.1,
        min_samples_split=50,
        random_state=42
    )
    gb.fit(X_train_scaled, y_train)
    gb_acc = gb.score(X_test_scaled, y_test)
    logger.info(f"GradientBoosting准确率: {gb_acc*100:.2f}%")

    return rf, gb, scaler, rf_acc, gb_acc, X_test_scaled, y_test


def save_models(rf, gb, scaler):
    """保存模型"""
    output_dir = Path('data/dl_models')
    output_dir.mkdir(parents=True, exist_ok=True)

    with open(output_dir / 'rf_full.pkl', 'wb') as f:
        pickle.dump(rf, f)
    with open(output_dir / 'gb_full.pkl', 'wb') as f:
        pickle.dump(gb, f)
    with open(output_dir / 'scaler_full.pkl', 'wb') as f:
        pickle.dump(scaler, f)

    logger.info(f"模型已保存到 {output_dir}/")


def main():
    logger.info("=" * 80)
    logger.info("全量数据训练")
    logger.info(f"时间: {datetime.now()}")
    logger.info("=" * 80)

    # 加载数据
    logger.info("\n加载全部股票数据...")
    all_data = load_all_data(year=2024)

    # 准备训练数据
    logger.info("\n准备训练数据...")
    X, y, feature_cols = prepare_training_data(all_data)

    # 训练模型
    logger.info("\n训练模型...")
    rf, gb, scaler, rf_acc, gb_acc, X_test, y_test = train_models(X, y)

    # 保存模型
    save_models(rf, gb, scaler)

    # 保存训练结果
    results = {
        'timestamp': datetime.now().isoformat(),
        'total_samples': len(X),
        'positive_ratio': float(y.mean()),
        'rf_accuracy': rf_acc,
        'gb_accuracy': gb_acc,
        'feature_cols': feature_cols
    }

    with open('backtest_results/full_training_results.json', 'w') as f:
        json.dump(results, f, indent=2)

    print("\n" + "=" * 80)
    print("训练完成")
    print("=" * 80)
    print(f"总样本数: {len(X):,}")
    print(f"RandomForest准确率: {rf_acc*100:.2f}%")
    print(f"GradientBoosting准确率: {gb_acc*100:.2f}%")
    print("=" * 80)


if __name__ == '__main__':
    main()
