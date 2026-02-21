"""
全量数据训练 - 使用所有可用数据
包括：沪深60分钟(2000-2025)、京市60分钟(2020-2025)、历史日线数据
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
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier, ExtraTreesClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
import warnings
warnings.filterwarnings('ignore')

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def calculate_features(df, is_daily=False):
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
    if 'volume' in df.columns:
        df['vol_ma5'] = df['volume'].rolling(5).mean()
        df['vol_ratio'] = df['volume'] / (df['vol_ma5'] + 1e-10)
    else:
        df['vol_ratio'] = 1.0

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

    # 目标变量
    future_periods = 5 if not is_daily else 3
    threshold = 0.02 if not is_daily else 0.03
    df['future_return'] = df['close'].shift(-future_periods) / df['close'] - 1
    df['target'] = (df['future_return'] > threshold).astype(int)

    return df


def load_60min_data(zip_path, max_stocks=None):
    """加载60分钟数据"""
    data_list = []

    try:
        with zipfile.ZipFile(zip_path, 'r') as zf:
            csv_files = [f for f in zf.namelist() if f.endswith('.csv')]
            if max_stocks:
                csv_files = csv_files[:max_stocks]

            for csv_file in csv_files:
                try:
                    with zf.open(csv_file) as f:
                        df = pd.read_csv(f)
                        if len(df) >= 30:
                            df['code'] = csv_file.replace('.csv', '').split('/')[-1]
                            data_list.append(df)
                except:
                    continue
    except Exception as e:
        logger.warning(f"无法读取 {zip_path}: {e}")

    return data_list


def load_daily_data(data_dir, max_stocks=None):
    """加载日线数据"""
    data_list = []
    csv_files = list(Path(data_dir).glob('*.csv'))

    if max_stocks:
        csv_files = csv_files[:max_stocks]

    for csv_file in csv_files:
        if csv_file.name.startswith('download_report'):
            continue
        try:
            df = pd.read_csv(csv_file)
            if len(df) >= 30:
                df['code'] = csv_file.stem
                data_list.append(df)
        except:
            continue

    return data_list


def prepare_features(data_list, is_daily=False):
    """准备特征数据"""
    feature_cols = ['returns', 'ma5', 'ma10', 'ma20', 'std5', 'std10',
                   'vol_ratio', 'price_range', 'upper_shadow', 'lower_shadow',
                   'rsi', 'macd', 'macd_signal']

    X_list, y_list = [], []

    for df in data_list:
        try:
            # 列名映射
            col_mapping = {
                '时间': 'datetime', '日期': 'datetime', 'date': 'datetime',
                '开盘价': 'open', '收盘价': 'close', '最高价': 'high', '最低价': 'low',
                '成交量': 'volume', 'vol': 'volume'
            }
            df = df.rename(columns={k: v for k, v in col_mapping.items() if k in df.columns})

            # 检查必要列
            required_cols = ['open', 'close', 'high', 'low']
            if not all(col in df.columns for col in required_cols):
                continue

            if 'datetime' in df.columns:
                df = df.sort_values('datetime').reset_index(drop=True)

            df = calculate_features(df, is_daily)
            df = df.dropna()

            if len(df) > 0:
                X_list.append(df[feature_cols].values)
                y_list.append(df['target'].values)
        except:
            continue

    if not X_list:
        return np.array([]), np.array([])

    X = np.vstack(X_list)
    y = np.concatenate(y_list)
    X = np.nan_to_num(X, nan=0, posinf=0, neginf=0)

    return X, y


def main():
    logger.info("=" * 80)
    logger.info("全量数据训练")
    logger.info(f"时间: {datetime.now()}")
    logger.info("=" * 80)

    all_X, all_y = [], []

    # 1. 加载沪深60分钟数据 (2000-2025)
    logger.info("\n加载沪深60分钟数据...")
    hs_path = Path(r"D:\BaiduNetdiskDownload\A股分时数据\A股_分时数据_沪深\60分钟_按年汇总")
    for year in range(2015, 2026):  # 使用近10年数据
        zip_file = hs_path / f"{year}_60min.zip"
        if zip_file.exists():
            data_list = load_60min_data(zip_file)
            if data_list:
                X, y = prepare_features(data_list, is_daily=False)
                if len(X) > 0:
                    all_X.append(X)
                    all_y.append(y)
                    logger.info(f"  {year}年: {len(data_list)}只股票, {len(X)}条样本")

    # 2. 加载京市60分钟数据 (2020-2025)
    logger.info("\n加载京市60分钟数据...")
    js_path = Path(r"D:\BaiduNetdiskDownload\A股分时数据\A股_分时数据_京市\60分钟_按年汇总")
    for year in range(2020, 2026):
        zip_file = js_path / f"{year}_60min.zip"
        if zip_file.exists():
            data_list = load_60min_data(zip_file)
            if data_list:
                X, y = prepare_features(data_list, is_daily=False)
                if len(X) > 0:
                    all_X.append(X)
                    all_y.append(y)
                    logger.info(f"  {year}年: {len(data_list)}只股票, {len(X)}条样本")

    # 3. 加载历史日线数据
    logger.info("\n加载历史日线数据...")
    daily_path = Path(r"C:\Users\55155\quant_trading_pdf\data\historical_data")
    data_list = load_daily_data(daily_path)
    if data_list:
        X, y = prepare_features(data_list, is_daily=True)
        if len(X) > 0:
            all_X.append(X)
            all_y.append(y)
            logger.info(f"  日线数据: {len(data_list)}只股票, {len(X)}条样本")

    # 合并所有数据
    X = np.vstack(all_X)
    y = np.concatenate(all_y)

    logger.info(f"\n原始样本数: {len(X):,}")
    logger.info(f"正样本比例: {y.mean()*100:.2f}%")

    # 采样以减少内存使用 (最多使用1500万样本)
    max_samples = 15_000_000
    if len(X) > max_samples:
        logger.info(f"\n采样到 {max_samples:,} 样本...")
        indices = np.random.choice(len(X), max_samples, replace=False)
        X = X[indices]
        y = y[indices]
        logger.info(f"采样后样本数: {len(X):,}")

    # 训练模型
    logger.info("\n开始训练模型...")
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    logger.info(f"训练集: {len(X_train):,}, 测试集: {len(X_test):,}")

    # RandomForest
    logger.info("\n训练RandomForest...")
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

    # ExtraTrees
    logger.info("\n训练ExtraTrees...")
    et = ExtraTreesClassifier(
        n_estimators=200,
        max_depth=18,
        min_samples_split=40,
        min_samples_leaf=15,
        n_jobs=-1,
        random_state=42
    )
    et.fit(X_train_scaled, y_train)
    et_acc = et.score(X_test_scaled, y_test)
    logger.info(f"ExtraTrees准确率: {et_acc*100:.2f}%")

    # 保存最佳模型
    output_dir = Path('data/dl_models')
    output_dir.mkdir(parents=True, exist_ok=True)

    best_model = rf if rf_acc >= et_acc else et
    best_acc = max(rf_acc, et_acc)
    best_name = 'RandomForest' if rf_acc >= et_acc else 'ExtraTrees'

    with open(output_dir / 'best_model_all.pkl', 'wb') as f:
        pickle.dump(best_model, f)
    with open(output_dir / 'scaler_all.pkl', 'wb') as f:
        pickle.dump(scaler, f)

    # 保存结果
    results = {
        'timestamp': datetime.now().isoformat(),
        'total_samples': len(X),
        'train_samples': len(X_train),
        'test_samples': len(X_test),
        'positive_ratio': float(y.mean()),
        'rf_accuracy': rf_acc,
        'et_accuracy': et_acc,
        'best_model': best_name,
        'best_accuracy': best_acc
    }

    with open('backtest_results/all_data_training_results.json', 'w') as f:
        json.dump(results, f, indent=2)

    print("\n" + "=" * 80)
    print("训练完成")
    print("=" * 80)
    print(f"总样本数: {len(X):,}")
    print(f"RandomForest准确率: {rf_acc*100:.2f}%")
    print(f"ExtraTrees准确率: {et_acc*100:.2f}%")
    print(f"最佳模型: {best_name} ({best_acc*100:.2f}%)")
    print("=" * 80)


if __name__ == '__main__':
    main()
