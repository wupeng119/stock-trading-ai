# -*- coding: utf-8 -*-
"""
使用完整A股交易数据训练ML模型
数据源: D:\BaiduNetdiskDownload\金融数据\A股全股票交易数据（已解压）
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

# 数据目录
DATA_DIR = Path(r'D:\BaiduNetdiskDownload\金融数据\A股全股票交易数据（已解压）')
OUTPUT_DIR = Path('data/ml_models')


def load_all_data(years=None):
    """加载多年数据"""
    if years is None:
        years = [2022, 2023, 2024]

    all_dfs = []

    for year in years:
        for market in ['上证', '深圳']:
            file_path = DATA_DIR / f'A股交易数据{market}-{year}.csv'
            if file_path.exists():
                logger.info(f"Loading {file_path.name}...")
                try:
                    df = pd.read_csv(file_path, encoding='utf-8-sig')
                    df['market'] = market
                    all_dfs.append(df)
                    logger.info(f"  Loaded {len(df)} rows")
                except Exception as e:
                    logger.error(f"  Error: {e}")

    if not all_dfs:
        return None

    combined = pd.concat(all_dfs, ignore_index=True)
    logger.info(f"Total loaded: {len(combined)} rows")
    return combined


def preprocess_data(df):
    """数据预处理"""
    # 列名标准化
    col_map = {
        '日期': 'date',
        '股票代码': 'code',
        '股票名称': 'name',
        '开盘价': 'open',
        '最高价': 'high',
        '最低价': 'low',
        '收盘价': 'close',
        '成交量(手)': 'volume',
        '成交额(元)': 'amount',
        '换手率(%)': 'turnover',
        '涨幅(%)': 'change_pct',
        '振幅%': 'amplitude',
        '均线_5日': 'ma5',
        '均线_10日': 'ma10',
        '均线_20日': 'ma20',
        '均线_60日': 'ma60',
        'RSI_6日指标': 'rsi6',
        'RSI_12日指标': 'rsi12',
        'RSI_24日指标': 'rsi24',
        'BOLL_中轨': 'boll_mid',
        'BOLL_上轨': 'boll_upper',
        'BOLL_下轨': 'boll_lower',
    }
    df = df.rename(columns=col_map)

    # 过滤有效数据
    required_cols = ['date', 'code', 'open', 'high', 'low', 'close', 'volume']
    for col in required_cols:
        if col not in df.columns:
            logger.error(f"Missing column: {col}")
            return None

    # 过滤ST股票和异常数据
    if 'name' in df.columns:
        df = df[~df['name'].str.contains('ST|退市', na=False)]

    # 过滤价格异常
    df = df[(df['close'] > 0) & (df['open'] > 0)]
    df = df[df['volume'] > 0]

    # 排序
    df = df.sort_values(['code', 'date']).reset_index(drop=True)

    logger.info(f"After preprocessing: {len(df)} rows")
    return df


def extract_features(group):
    """提取特征（针对单只股票）"""
    if len(group) < 30:
        return None, None

    features = pd.DataFrame(index=group.index)

    close = group['close'].values
    high = group['high'].values
    low = group['low'].values
    open_price = group['open'].values
    volume = group['volume'].values

    # 价格位置特征
    features['price_position'] = (close - low) / (high - low + 1e-10)

    # 涨跌幅
    features['return_1d'] = np.concatenate([[0], np.diff(close) / close[:-1]])

    # 成交量比率
    vol_ma5 = pd.Series(volume).rolling(5, min_periods=1).mean().values
    features['volume_ratio'] = volume / (vol_ma5 + 1)

    # 振幅
    features['amplitude'] = (high - low) / (close + 1e-10)

    # 使用数据中已有的均线
    if 'ma5' in group.columns:
        features['ma5_ratio'] = close / (group['ma5'].values + 1e-10)
    else:
        ma5 = pd.Series(close).rolling(5, min_periods=1).mean().values
        features['ma5_ratio'] = close / (ma5 + 1e-10)

    if 'ma10' in group.columns:
        features['ma10_ratio'] = close / (group['ma10'].values + 1e-10)
    else:
        ma10 = pd.Series(close).rolling(10, min_periods=1).mean().values
        features['ma10_ratio'] = close / (ma10 + 1e-10)

    if 'ma20' in group.columns:
        features['ma20_ratio'] = close / (group['ma20'].values + 1e-10)
    else:
        ma20 = pd.Series(close).rolling(20, min_periods=1).mean().values
        features['ma20_ratio'] = close / (ma20 + 1e-10)

    # RSI特征
    if 'rsi6' in group.columns:
        features['rsi6'] = group['rsi6'].fillna(50).values
        features['rsi12'] = group['rsi12'].fillna(50).values
    else:
        delta = pd.Series(close).diff()
        gain = delta.where(delta > 0, 0).rolling(14, min_periods=1).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14, min_periods=1).mean()
        rs = gain / (loss + 1e-10)
        features['rsi'] = (100 - (100 / (1 + rs))).values

    # BOLL特征
    if 'boll_mid' in group.columns and 'boll_upper' in group.columns:
        boll_mid = group['boll_mid'].values
        boll_upper = group['boll_upper'].values
        boll_lower = group['boll_lower'].values
        # 价格在布林带中的位置
        features['boll_position'] = (close - boll_lower) / (boll_upper - boll_lower + 1e-10)

    # 涨跌幅特征
    if 'change_pct' in group.columns:
        features['change_pct'] = group['change_pct'].fillna(0).values

    # 换手率
    if 'turnover' in group.columns:
        features['turnover'] = group['turnover'].fillna(0).values

    # 创建标签：未来5天涨幅超过3%为1
    labels = np.zeros(len(close))
    for i in range(len(close) - 5):
        future_return = (close[i + 5] - close[i]) / close[i]
        labels[i] = 1 if future_return > 0.03 else 0

    # 去掉最后5天（没有标签）和前20天（特征不稳定）
    valid_start = 20
    valid_end = len(close) - 5

    if valid_end <= valid_start:
        return None, None

    features = features.iloc[valid_start:valid_end]
    labels = labels[valid_start:valid_end]

    return features.fillna(0), labels


def train_models(X, y):
    """训练模型"""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # 分割数据
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    logger.info(f"Training set: {len(X_train)}, Test set: {len(X_test)}")
    logger.info(f"Positive ratio - Train: {y_train.mean():.2%}, Test: {y_test.mean():.2%}")

    # 标准化
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    # 保存scaler
    with open(OUTPUT_DIR / 'scaler_full_data.pkl', 'wb') as f:
        pickle.dump(scaler, f)
    logger.info("Saved scaler")

    # 保存特征名
    feature_names = X.columns.tolist() if hasattr(X, 'columns') else [f'f{i}' for i in range(X.shape[1])]
    with open(OUTPUT_DIR / 'feature_names.pkl', 'wb') as f:
        pickle.dump(feature_names, f)

    results = {}

    # RandomForest
    logger.info("Training RandomForest...")
    rf = RandomForestClassifier(
        n_estimators=200,
        max_depth=12,
        min_samples_split=50,
        min_samples_leaf=20,
        random_state=42,
        n_jobs=-1
    )
    rf.fit(X_train_scaled, y_train)
    rf_score = rf.score(X_test_scaled, y_test)
    results['RandomForest'] = rf_score
    logger.info(f"RandomForest accuracy: {rf_score:.4f}")

    with open(OUTPUT_DIR / 'RandomForest_full_data.pkl', 'wb') as f:
        pickle.dump(rf, f)

    # 特征重要性
    if hasattr(X, 'columns'):
        importance = pd.DataFrame({
            'feature': X.columns,
            'importance': rf.feature_importances_
        }).sort_values('importance', ascending=False)
        logger.info("Top 10 features:")
        for _, row in importance.head(10).iterrows():
            logger.info(f"  {row['feature']}: {row['importance']:.4f}")

    # GradientBoosting
    logger.info("Training GradientBoosting...")
    gb = GradientBoostingClassifier(
        n_estimators=150,
        max_depth=6,
        learning_rate=0.1,
        min_samples_split=50,
        random_state=42
    )
    gb.fit(X_train_scaled, y_train)
    gb_score = gb.score(X_test_scaled, y_test)
    results['GradientBoosting'] = gb_score
    logger.info(f"GradientBoosting accuracy: {gb_score:.4f}")

    with open(OUTPUT_DIR / 'GradientBoosting_full_data.pkl', 'wb') as f:
        pickle.dump(gb, f)

    return results


def main():
    logger.info("=" * 60)
    logger.info("ML Model Training with Full A-Share Data")
    logger.info("=" * 60)

    # 加载数据
    df = load_all_data(years=[2022, 2023, 2024])
    if df is None:
        logger.error("Failed to load data!")
        return

    # 预处理
    df = preprocess_data(df)
    if df is None or len(df) < 10000:
        logger.error("Not enough data after preprocessing!")
        return

    # 按股票分组提取特征
    logger.info("Extracting features...")
    all_features = []
    all_labels = []

    stock_count = 0
    for code, group in df.groupby('code'):
        features, labels = extract_features(group)
        if features is not None and len(features) > 0:
            all_features.append(features)
            all_labels.append(labels)
            stock_count += 1

        if stock_count % 500 == 0:
            logger.info(f"Processed {stock_count} stocks...")

    logger.info(f"Total stocks processed: {stock_count}")

    if not all_features:
        logger.error("No valid features extracted!")
        return

    # 合并数据
    X = pd.concat(all_features, ignore_index=True)
    y = np.concatenate(all_labels)

    logger.info(f"Total samples: {len(X)}")
    logger.info(f"Positive samples: {y.sum():.0f} ({y.mean()*100:.1f}%)")
    logger.info(f"Features: {X.shape[1]}")

    # 训练模型
    results = train_models(X, y)

    logger.info("=" * 60)
    logger.info("Training Complete!")
    logger.info(f"RandomForest: {results['RandomForest']:.4f}")
    logger.info(f"GradientBoosting: {results['GradientBoosting']:.4f}")
    logger.info("=" * 60)
    logger.info(f"Models saved to: {OUTPUT_DIR}")


if __name__ == '__main__':
    main()
