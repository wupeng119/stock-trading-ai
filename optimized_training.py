"""
优化版深度学习训练脚本
目标: 准确率 > 70%

优化点:
1. 特征工程: 10个 → 50+个高级技术指标
2. 模型结构: 添加BatchNorm、更多正则化
3. 训练策略: 学习率调度、早停、类别权重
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
        logging.FileHandler(f'logs/optimized_training_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


# ============================================================
# 1. 高级特征工程
# ============================================================

def calculate_rsi(prices, period=14):
    """RSI指标"""
    delta = prices.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))


def calculate_macd(prices, fast=12, slow=26, signal=9):
    """MACD指标"""
    ema_fast = prices.ewm(span=fast).mean()
    ema_slow = prices.ewm(span=slow).mean()
    macd = ema_fast - ema_slow
    signal_line = macd.ewm(span=signal).mean()
    return macd, signal_line


def calculate_bollinger_bands(prices, period=20, std_dev=2):
    """布林带"""
    ma = prices.rolling(period).mean()
    std = prices.rolling(period).std()
    upper = ma + std_dev * std
    lower = ma - std_dev * std
    return upper, ma, lower


def calculate_atr(high, low, close, period=14):
    """ATR波动率"""
    tr1 = high - low
    tr2 = abs(high - close.shift(1))
    tr3 = abs(low - close.shift(1))
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    return tr.rolling(period).mean()


def calculate_williams_r(high, low, close, period=14):
    """威廉指标"""
    highest = high.rolling(period).max()
    lowest = low.rolling(period).min()
    return -100 * (highest - close) / (highest - lowest)


def calculate_cci(high, low, close, period=20):
    """CCI指标"""
    tp = (high + low + close) / 3
    ma = tp.rolling(period).mean()
    md = tp.rolling(period).apply(lambda x: np.abs(x - x.mean()).mean())
    return (tp - ma) / (0.015 * md)


def calculate_obv(close, volume):
    """OBV能量潮"""
    return (np.sign(close.diff()) * volume).cumsum()


def calculate_adx(high, low, close, period=14):
    """ADX趋势强度"""
    plus_dm = high.diff()
    minus_dm = -low.diff()
    plus_dm[plus_dm < 0] = 0
    minus_dm[minus_dm < 0] = 0

    tr = calculate_atr(high, low, close, 1) * period
    plus_di = 100 * (plus_dm.rolling(period).sum() / tr)
    minus_di = 100 * (minus_dm.rolling(period).sum() / tr)

    dx = 100 * abs(plus_di - minus_di) / (plus_di + minus_di)
    return dx.rolling(period).mean()


def add_advanced_features(df):
    """添加50+个高级特征"""
    logger.info("添加高级特征...")

    c = df['close']
    h = df['high']
    l = df['low']
    v = df['volume']
    o = df['open']

    # 1. 价格动量 (8个)
    for period in [3, 5, 10, 20]:
        df[f'momentum_{period}'] = c.pct_change(period)
        df[f'roc_{period}'] = (c - c.shift(period)) / c.shift(period)

    # 2. 移动平均 (6个)
    for period in [5, 10, 20, 30, 60, 120]:
        df[f'ma_{period}'] = c.rolling(period).mean()
        df[f'ma_ratio_{period}'] = c / df[f'ma_{period}']

    # 3. 波动率 (6个)
    for period in [5, 10, 20]:
        df[f'volatility_{period}'] = c.pct_change().rolling(period).std()
        df[f'atr_{period}'] = calculate_atr(h, l, c, period)

    # 4. RSI多周期 (3个)
    for period in [6, 14, 28]:
        df[f'rsi_{period}'] = calculate_rsi(c, period)

    # 5. MACD (3个)
    df['macd'], df['macd_signal'] = calculate_macd(c)
    df['macd_hist'] = df['macd'] - df['macd_signal']

    # 6. 布林带 (4个)
    bb_upper, bb_mid, bb_lower = calculate_bollinger_bands(c)
    df['bb_upper'] = bb_upper
    df['bb_lower'] = bb_lower
    df['bb_width'] = (bb_upper - bb_lower) / bb_mid
    df['bb_position'] = (c - bb_lower) / (bb_upper - bb_lower)

    # 7. 成交量特征 (6个)
    df['volume_ma5'] = v.rolling(5).mean()
    df['volume_ma20'] = v.rolling(20).mean()
    df['volume_ratio'] = v / df['volume_ma20']
    df['obv'] = calculate_obv(c, v)
    df['obv_ma'] = df['obv'].rolling(20).mean()
    df['volume_price_trend'] = (c.pct_change() * v).cumsum()

    # 8. 价格形态 (6个)
    df['high_low_range'] = (h - l) / c
    df['close_position'] = (c - l) / (h - l)
    df['upper_shadow'] = (h - c.where(c > o, o)) / (h - l + 1e-10)
    df['lower_shadow'] = (c.where(c < o, o) - l) / (h - l + 1e-10)
    df['body_size'] = abs(c - o) / (h - l + 1e-10)
    df['gap'] = o / c.shift(1) - 1

    # 9. 趋势指标 (4个)
    df['williams_r'] = calculate_williams_r(h, l, c, 14)
    df['cci'] = calculate_cci(h, l, c, 20)
    df['adx'] = calculate_adx(h, l, c, 14)
    df['trend_strength'] = abs(df['ma_ratio_5'] - 1) + abs(df['ma_ratio_20'] - 1)

    # 10. 统计特征 (4个)
    df['skewness_20'] = c.rolling(20).skew()
    df['kurtosis_20'] = c.rolling(20).kurt()
    df['zscore_20'] = (c - c.rolling(20).mean()) / c.rolling(20).std()
    df['percentile_20'] = c.rolling(20).apply(lambda x: pd.Series(x).rank().iloc[-1] / len(x))

    logger.info(f"特征数量: {len([c for c in df.columns if c not in ['open','high','low','close','volume','code','date']])}")

    return df


# ============================================================
# 2. 数据加载
# ============================================================

def load_real_data(max_stocks=300, min_records=100):
    """加载真实历史数据 - 包括金融数据文件夹"""
    logger.info("=" * 80)
    logger.info("加载真实历史数据")
    logger.info("=" * 80)

    all_data = []
    stock_codes = set()

    # 1. 加载金融数据文件夹中的大型CSV文件
    finance_dir = Path('data/historical_data/金融数据/A股全股票交易数据/extracted')
    if finance_dir.exists():
        csv_files = list(finance_dir.glob('*.csv'))
        logger.info(f"发现 {len(csv_files)} 个金融数据文件")

        for file in csv_files:
            try:
                logger.info(f"加载: {file.name}...")
                df = pd.read_csv(file, encoding='utf-8-sig')

                # 重命名列
                col_map = {
                    '日期': 'date',
                    '股票代码': 'code',
                    '开盘价': 'open',
                    '最高价': 'high',
                    '最低价': 'low',
                    '收盘价': 'close',
                    '成交量(手)': 'volume',
                    '成交额(元)': 'amount',
                    '涨幅(%)': 'change_pct',
                    '换手率(%)': 'turnover'
                }
                df = df.rename(columns=col_map)

                required = ['code', 'open', 'high', 'low', 'close', 'volume']
                if not all(c in df.columns for c in required):
                    continue

                # 只保留需要的列
                keep_cols = [c for c in ['date', 'code', 'open', 'high', 'low', 'close', 'volume', 'amount', 'change_pct', 'turnover'] if c in df.columns]
                df = df[keep_cols].copy()
                df = df.dropna(subset=['open', 'high', 'low', 'close', 'volume'])

                # 记录股票代码
                codes_in_file = df['code'].unique()
                stock_codes.update(codes_in_file)

                all_data.append(df)
                logger.info(f"  加载 {len(df)} 条记录, {len(codes_in_file)} 只股票")

            except Exception as e:
                logger.warning(f"加载 {file.name} 失败: {e}")
                continue

    # 2. 加载原有的单股票CSV文件
    data_dir = Path('data/historical_data')
    csv_files = list(data_dir.glob('*.csv'))
    logger.info(f"发现 {len(csv_files)} 个单股票数据文件")

    loaded = 0
    for file in csv_files:
        if loaded >= max_stocks:
            break

        try:
            df = pd.read_csv(file)

            # 标准化列名
            col_mapping = {}
            for col in df.columns:
                col_lower = str(col).lower()
                if 'open' in col_lower:
                    col_mapping[col] = 'open'
                elif 'close' in col_lower or col_lower == '收盘':
                    col_mapping[col] = 'close'
                elif 'high' in col_lower or col_lower == '最高':
                    col_mapping[col] = 'high'
                elif 'low' in col_lower or col_lower == '最低':
                    col_mapping[col] = 'low'
                elif 'volume' in col_lower or col_lower == '成交量':
                    col_mapping[col] = 'volume'

            if col_mapping:
                df = df.rename(columns=col_mapping)

            required = ['open', 'high', 'low', 'close', 'volume']
            if not all(c in df.columns for c in required):
                continue

            df = df[required].copy()
            df = df.dropna()

            if len(df) >= min_records:
                code = file.stem
                if code not in stock_codes:  # 避免重复
                    df['code'] = code
                    all_data.append(df)
                    stock_codes.add(code)
                    loaded += 1

        except Exception as e:
            continue

    if not all_data:
        logger.error("没有加载到数据!")
        return None

    combined = pd.concat(all_data, ignore_index=True)
    logger.info(f"数据加载完成: {len(combined)} 条记录, {len(stock_codes)} 只股票")

    return combined


# ============================================================
# 3. 特征准备
# ============================================================

def prepare_features(df, lookback=5):
    """准备特征和标签"""
    logger.info("=" * 80)
    logger.info("准备特征和标签")
    logger.info("=" * 80)

    features_list = []
    labels_list = []

    stocks = df['code'].unique()
    logger.info(f"处理 {len(stocks)} 只股票...")

    processed = 0
    for i, code in enumerate(stocks):
        try:
            stock_df = df[df['code'] == code].copy()

            if len(stock_df) < 80:
                continue

            # 添加高级特征
            stock_df = add_advanced_features(stock_df)

            # 标签: 未来N日涨跌 (使用更短周期)
            stock_df['future_return'] = stock_df['close'].shift(-lookback) / stock_df['close'] - 1

            # 使用阈值过滤噪声 (涨跌幅>1%才算有效信号)
            threshold = 0.01
            stock_df['label'] = 0  # 中性
            stock_df.loc[stock_df['future_return'] > threshold, 'label'] = 1  # 涨
            stock_df.loc[stock_df['future_return'] < -threshold, 'label'] = 0  # 跌

            # 删除中性样本 (可选)
            # stock_df = stock_df[stock_df['label'] != 0]

            # 删除NaN
            stock_df = stock_df.dropna()

            if len(stock_df) < 30:
                continue

            # 选择特征列 (排除基础列)
            exclude_cols = ['open', 'high', 'low', 'close', 'volume', 'code', 'date',
                           'future_return', 'label']
            feature_cols = [c for c in stock_df.columns if c not in exclude_cols]

            if len(feature_cols) < 20:
                continue

            features_list.append(stock_df[feature_cols].values)
            labels_list.append(stock_df['label'].values)
            processed += 1

        except Exception as e:
            continue

        if (i + 1) % 50 == 0:
            logger.info(f"  进度: {i+1}/{len(stocks)}, 已处理: {processed}")

    if not features_list:
        logger.error("没有提取到特征!")
        return None, None, None

    X = np.vstack(features_list)
    y = np.hstack(labels_list)

    # 处理无穷值
    X = np.nan_to_num(X, nan=0, posinf=0, neginf=0)

    # 标准化
    from sklearn.preprocessing import StandardScaler
    scaler = StandardScaler()
    X = scaler.fit_transform(X)

    logger.info(f"特征准备完成: {X.shape[0]} 样本, {X.shape[1]} 特征")
    logger.info(f"正样本比例: {y.mean()*100:.2f}%")

    return X, y, feature_cols


# ============================================================
# 4. 优化模型结构
# ============================================================

def build_optimized_dnn(n_features, dropout=0.3):
    """构建优化的DNN模型"""
    import tensorflow as tf
    from tensorflow.keras import layers, models, regularizers

    model = models.Sequential([
        # 输入层 + BatchNorm
        layers.Input(shape=(n_features,)),
        layers.BatchNormalization(),

        # 第一隐藏层
        layers.Dense(256, kernel_regularizer=regularizers.l2(0.01)),
        layers.BatchNormalization(),
        layers.Activation('relu'),
        layers.Dropout(dropout),

        # 第二隐藏层
        layers.Dense(128, kernel_regularizer=regularizers.l2(0.01)),
        layers.BatchNormalization(),
        layers.Activation('relu'),
        layers.Dropout(dropout),

        # 第三隐藏层
        layers.Dense(64, kernel_regularizer=regularizers.l2(0.01)),
        layers.BatchNormalization(),
        layers.Activation('relu'),
        layers.Dropout(dropout),

        # 第四隐藏层
        layers.Dense(32),
        layers.Activation('relu'),

        # 输出层
        layers.Dense(1, activation='sigmoid')
    ])

    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=0.001),
        loss='binary_crossentropy',
        metrics=['accuracy', 'AUC']
    )

    return model


def build_optimized_lstm(n_features, seq_len=10, dropout=0.3):
    """构建优化的LSTM模型"""
    import tensorflow as tf
    from tensorflow.keras import layers, models, regularizers

    model = models.Sequential([
        layers.Input(shape=(seq_len, n_features)),

        # LSTM层 + 正则化
        layers.LSTM(64, return_sequences=True,
                   kernel_regularizer=regularizers.l2(0.01),
                   recurrent_regularizer=regularizers.l2(0.01)),
        layers.BatchNormalization(),
        layers.Dropout(dropout),

        layers.LSTM(32, return_sequences=False,
                   kernel_regularizer=regularizers.l2(0.01)),
        layers.BatchNormalization(),
        layers.Dropout(dropout),

        # 全连接层
        layers.Dense(16, activation='relu'),
        layers.Dense(1, activation='sigmoid')
    ])

    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=0.001),
        loss='binary_crossentropy',
        metrics=['accuracy', 'AUC']
    )

    return model


# ============================================================
# 5. 训练函数 (使用 LightGBM + XGBoost + HistGradientBoosting 集成)
# ============================================================

def train_models(X, y, epochs=50):
    """训练优化模型 - 使用 LightGBM + XGBoost + HistGradientBoosting 集成"""
    from sklearn.model_selection import train_test_split
    from sklearn.utils.class_weight import compute_class_weight
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.metrics import accuracy_score, roc_auc_score, classification_report
    import pickle

    # 导入高性能梯度提升库
    import lightgbm as lgb
    import xgboost as xgb

    logger.info("=" * 80)
    logger.info("训练优化模型 (LightGBM + XGBoost + HistGradientBoosting 集成)")
    logger.info("=" * 80)

    # 划分数据
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    logger.info(f"训练集: {len(X_train)} 样本")
    logger.info(f"测试集: {len(X_test)} 样本")

    # 计算类别权重
    class_weights = compute_class_weight('balanced', classes=np.unique(y_train), y=y_train)
    weight_dict = {i: w for i, w in enumerate(class_weights)}
    scale_pos_weight = weight_dict[1] / weight_dict[0]
    logger.info(f"类别权重: {weight_dict}")
    logger.info(f"正样本权重比: {scale_pos_weight:.4f}")

    results = {}
    trained_models = {}
    model_dir = Path('data/dl_models')
    model_dir.mkdir(exist_ok=True, parents=True)

    # ============================================================
    # 1. LightGBM
    # ============================================================
    logger.info("\n" + "=" * 40)
    logger.info("训练 LightGBM...")
    logger.info("=" * 40)

    lgb_model = lgb.LGBMClassifier(
        n_estimators=500,
        max_depth=8,
        learning_rate=0.05,
        num_leaves=63,
        subsample=0.8,
        colsample_bytree=0.8,
        reg_alpha=0.1,
        reg_lambda=0.1,
        scale_pos_weight=scale_pos_weight,
        random_state=42,
        n_jobs=-1,
        verbose=-1
    )

    lgb_model.fit(
        X_train, y_train,
        eval_set=[(X_test, y_test)],
        callbacks=[lgb.early_stopping(50, verbose=False)]
    )

    lgb_pred = lgb_model.predict(X_test)
    lgb_prob = lgb_model.predict_proba(X_test)[:, 1]
    lgb_acc = accuracy_score(y_test, lgb_pred)
    lgb_auc = roc_auc_score(y_test, lgb_prob)

    results['LightGBM'] = {'accuracy': lgb_acc, 'auc': lgb_auc}
    trained_models['LightGBM'] = lgb_model
    logger.info(f"LightGBM: 准确率={lgb_acc*100:.2f}%, AUC={lgb_auc:.4f}")

    with open(model_dir / 'lightgbm_optimized.pkl', 'wb') as f:
        pickle.dump(lgb_model, f)

    # ============================================================
    # 2. XGBoost
    # ============================================================
    logger.info("\n" + "=" * 40)
    logger.info("训练 XGBoost...")
    logger.info("=" * 40)

    xgb_model = xgb.XGBClassifier(
        n_estimators=500,
        max_depth=8,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        reg_alpha=0.1,
        reg_lambda=0.1,
        scale_pos_weight=scale_pos_weight,
        random_state=42,
        n_jobs=-1,
        eval_metric='logloss',
        early_stopping_rounds=50
    )

    xgb_model.fit(
        X_train, y_train,
        eval_set=[(X_test, y_test)],
        verbose=False
    )

    xgb_pred = xgb_model.predict(X_test)
    xgb_prob = xgb_model.predict_proba(X_test)[:, 1]
    xgb_acc = accuracy_score(y_test, xgb_pred)
    xgb_auc = roc_auc_score(y_test, xgb_prob)

    results['XGBoost'] = {'accuracy': xgb_acc, 'auc': xgb_auc}
    trained_models['XGBoost'] = xgb_model
    logger.info(f"XGBoost: 准确率={xgb_acc*100:.2f}%, AUC={xgb_auc:.4f}")

    with open(model_dir / 'xgboost_optimized.pkl', 'wb') as f:
        pickle.dump(xgb_model, f)

    # ============================================================
    # 3. HistGradientBoosting (sklearn内置，类似CatBoost)
    # ============================================================
    logger.info("\n" + "=" * 40)
    logger.info("训练 HistGradientBoosting...")
    logger.info("=" * 40)

    # 计算样本权重
    sample_weights = np.where(y_train == 1, scale_pos_weight, 1.0)

    hist_model = HistGradientBoostingClassifier(
        max_iter=500,
        max_depth=8,
        learning_rate=0.05,
        l2_regularization=0.1,
        early_stopping=True,
        validation_fraction=0.1,
        n_iter_no_change=50,
        random_state=42
    )

    hist_model.fit(X_train, y_train, sample_weight=sample_weights)

    hist_pred = hist_model.predict(X_test)
    hist_prob = hist_model.predict_proba(X_test)[:, 1]
    hist_acc = accuracy_score(y_test, hist_pred)
    hist_auc = roc_auc_score(y_test, hist_prob)

    results['HistGradientBoosting'] = {'accuracy': hist_acc, 'auc': hist_auc}
    trained_models['HistGradientBoosting'] = hist_model
    logger.info(f"HistGradientBoosting: 准确率={hist_acc*100:.2f}%, AUC={hist_auc:.4f}")

    with open(model_dir / 'histgb_optimized.pkl', 'wb') as f:
        pickle.dump(hist_model, f)

    # ============================================================
    # 4. 集成模型 (平均概率 + 投票)
    # ============================================================
    logger.info("\n" + "=" * 40)
    logger.info("构建集成模型...")
    logger.info("=" * 40)

    # 方法1: 概率平均
    ensemble_prob = (lgb_prob + xgb_prob + hist_prob) / 3
    ensemble_pred_avg = (ensemble_prob > 0.5).astype(int)
    ensemble_acc_avg = accuracy_score(y_test, ensemble_pred_avg)
    ensemble_auc_avg = roc_auc_score(y_test, ensemble_prob)

    results['Ensemble_Avg'] = {'accuracy': ensemble_acc_avg, 'auc': ensemble_auc_avg}
    logger.info(f"集成(概率平均): 准确率={ensemble_acc_avg*100:.2f}%, AUC={ensemble_auc_avg:.4f}")

    # 方法2: 投票
    ensemble_vote = ((lgb_pred + xgb_pred + hist_pred) >= 2).astype(int)
    ensemble_acc_vote = accuracy_score(y_test, ensemble_vote)

    results['Ensemble_Vote'] = {'accuracy': ensemble_acc_vote, 'auc': ensemble_auc_avg}
    logger.info(f"集成(多数投票): 准确率={ensemble_acc_vote*100:.2f}%")

    # 方法3: 加权平均 (根据单模型AUC加权)
    total_auc = lgb_auc + xgb_auc + hist_auc
    w_lgb = lgb_auc / total_auc
    w_xgb = xgb_auc / total_auc
    w_hist = hist_auc / total_auc

    ensemble_prob_weighted = w_lgb * lgb_prob + w_xgb * xgb_prob + w_hist * hist_prob
    ensemble_pred_weighted = (ensemble_prob_weighted > 0.5).astype(int)
    ensemble_acc_weighted = accuracy_score(y_test, ensemble_pred_weighted)
    ensemble_auc_weighted = roc_auc_score(y_test, ensemble_prob_weighted)

    results['Ensemble_Weighted'] = {'accuracy': ensemble_acc_weighted, 'auc': ensemble_auc_weighted}
    logger.info(f"集成(加权平均): 准确率={ensemble_acc_weighted*100:.2f}%, AUC={ensemble_auc_weighted:.4f}")
    logger.info(f"  权重: LightGBM={w_lgb:.3f}, XGBoost={w_xgb:.3f}, HistGB={w_hist:.3f}")

    # 保存集成模型信息
    ensemble_info = {
        'models': ['LightGBM', 'XGBoost', 'HistGradientBoosting'],
        'weights': {'LightGBM': w_lgb, 'XGBoost': w_xgb, 'HistGradientBoosting': w_hist},
        'results': results
    }
    with open(model_dir / 'ensemble_info.pkl', 'wb') as f:
        pickle.dump(ensemble_info, f)

    # 找出最佳模型
    best_model_name = max(results, key=lambda x: results[x]['accuracy'])
    best_acc = results[best_model_name]['accuracy']
    logger.info(f"\n最佳模型: {best_model_name} ({best_acc*100:.2f}%)")

    return results


# ============================================================
# 6. 主函数
# ============================================================

def main():
    """主函数"""
    logger.info("=" * 80)
    logger.info("优化版深度学习训练")
    logger.info(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 80)

    # 1. 加载数据 - 使用更多股票
    df = load_real_data(max_stocks=2000, min_records=50)
    if df is None:
        return

    # 2. 准备特征
    X, y, feature_cols = prepare_features(df, lookback=5)
    if X is None:
        logger.error("特征准备失败!")
        return

    logger.info(f"使用特征: {len(feature_cols)} 个")

    # 3. 训练模型
    results = train_models(X, y, epochs=50)

    # 4. 输出结果
    logger.info("\n" + "=" * 80)
    logger.info("训练完成!")
    logger.info("=" * 80)

    best_acc = 0
    best_model = None

    for model_name, metrics in results.items():
        acc = metrics['accuracy']
        if acc > best_acc:
            best_acc = acc
            best_model = model_name

        if acc >= 0.7:
            status = "✅ 达标 (>70%)"
        elif acc >= 0.6:
            status = "⚠️ 接近 (60-70%)"
        else:
            status = "❌ 未达标 (<60%)"

        logger.info(f"{model_name.upper()}: 准确率 {acc*100:.2f}% {status}")

    logger.info(f"\n最佳模型: {best_model.upper()} ({best_acc*100:.2f}%)")
    logger.info("模型保存位置: data/dl_models/")
    logger.info("=" * 80)

    return results


if __name__ == '__main__':
    main()

