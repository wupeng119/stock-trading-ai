"""
使用真实历史数据训练深度学习模型
Train Deep Learning Models with Real Historical Data
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import os
import json
import numpy as np
import pandas as pd
from pathlib import Path
import logging
from datetime import datetime
import time

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_downloaded_data(data_dir):
    """
    加载已下载的历史数据

    参数:
        data_dir: 数据目录

    返回:
        DataFrame: 合并后的数据
    """
    logger.info("=" * 80)
    logger.info("加载历史数据")
    logger.info("=" * 80)

    data_dir = Path(data_dir)

    if not data_dir.exists():
        logger.error(f"数据目录不存在: {data_dir}")
        return None

    # 查找所有CSV文件
    csv_files = list(data_dir.glob('*.csv'))

    # 排除报告文件
    csv_files = [f for f in csv_files if 'report' not in f.name.lower()]

    logger.info(f"找到 {len(csv_files)} 个数据文件")

    if len(csv_files) == 0:
        logger.error("没有找到数据文件！")
        return None

    # 加载所有数据
    all_data = []
    success_count = 0
    failed_count = 0

    for i, file in enumerate(csv_files):
        try:
            df = pd.read_csv(file, encoding='utf-8-sig')

            # 确保有symbol列
            if 'symbol' not in df.columns:
                df['symbol'] = file.stem

            all_data.append(df)
            success_count += 1

            if (i + 1) % 50 == 0:
                logger.info(f"加载进度: {i+1}/{len(csv_files)}")

        except Exception as e:
            failed_count += 1
            logger.debug(f"加载失败 {file.name}: {e}")
            continue

    if all_data:
        combined_df = pd.concat(all_data, ignore_index=True)
        logger.info(f"✓ 加载完成: {len(combined_df)} 条记录")
        logger.info(f"  成功: {success_count}, 失败: {failed_count}")
        logger.info(f"  股票数: {combined_df['symbol'].nunique()}")
        return combined_df
    else:
        logger.error("没有加载到任何数据")
        return None


def normalize_columns(df):
    """
    统一列名格式（支持中文和英文列名）
    """
    column_mapping = {
        # 英文 -> 中文
        'close': '收盘',
        'open': '开盘',
        'high': '最高',
        'low': '最低',
        'volume': '成交量',
        'amount': '成交额',
        'date': '日期',
        'change_pct': '涨跌幅',
        'turnover': '换手率',
    }

    # 如果有英文列名，映射到中文
    for eng, chn in column_mapping.items():
        if eng in df.columns and chn not in df.columns:
            df[chn] = df[eng]
        elif eng in df.columns and chn in df.columns:
            # 如果两者都存在，用英文列填充中文列的空值
            df[chn] = df[chn].fillna(df[eng])

    return df


def calculate_features(df):
    """
    计算技术指标特征

    参数:
        df: 原始数据

    返回:
        DataFrame: 包含特征的数据
    """
    logger.info("\n计算技术指标...")

    # 统一列名
    df = normalize_columns(df)

    # 删除关键列为空的行
    df = df.dropna(subset=['收盘', '成交量', '日期'])
    logger.info(f"有效数据行数: {len(df)}")

    features_list = []

    # 按股票分组计算
    for symbol, group in df.groupby('symbol'):
        if len(group) < 30:
            continue

        group = group.sort_values('日期').copy()

        # 基础特征
        group['return'] = group['收盘'].pct_change(fill_method=None)
        group['volume_change'] = group['成交量'].pct_change(fill_method=None)

        # 移动平均线
        group['ma5'] = group['收盘'].rolling(window=5).mean()
        group['ma10'] = group['收盘'].rolling(window=10).mean()
        group['ma20'] = group['收盘'].rolling(window=20).mean()

        # 价格相对位置
        group['price_to_ma5'] = group['收盘'] / group['ma5'] - 1
        group['price_to_ma10'] = group['收盘'] / group['ma10'] - 1
        group['price_to_ma20'] = group['收盘'] / group['ma20'] - 1

        # 波动率
        group['volatility_5'] = group['return'].rolling(window=5).std()
        group['volatility_10'] = group['return'].rolling(window=10).std()

        # RSI
        delta = group['收盘'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        group['rsi'] = 100 - (100 / (1 + rs))

        # MACD
        exp1 = group['收盘'].ewm(span=12, adjust=False).mean()
        exp2 = group['收盘'].ewm(span=26, adjust=False).mean()
        group['macd'] = exp1 - exp2
        group['macd_signal'] = group['macd'].ewm(span=9, adjust=False).mean()

        # 成交量指标
        group['volume_ma5'] = group['成交量'].rolling(window=5).mean()
        group['volume_ratio'] = group['成交量'] / group['volume_ma5']

        # 价格动量
        group['momentum_5'] = group['收盘'] / group['收盘'].shift(5) - 1

        # 标签：未来5天涨跌
        group['future_return'] = group['收盘'].shift(-5) / group['收盘'] - 1
        group['label'] = (group['future_return'] > 0).astype(int)

        features_list.append(group)

    # 合并所有特征
    if not features_list:
        logger.error("没有有效的股票数据")
        return None

    result_df = pd.concat(features_list, ignore_index=True)
    logger.info(f"合并后数据: {len(result_df)} 条")

    # 只对关键特征列进行dropna
    feature_columns = [
        'return', 'volume_change',
        'price_to_ma5', 'price_to_ma10', 'price_to_ma20',
        'volatility_5', 'volatility_10',
        'rsi', 'macd', 'macd_signal',
        'volume_ratio', 'momentum_5', 'label'
    ]

    # 只保留存在的列
    existing_cols = [col for col in feature_columns if col in result_df.columns]
    result_df = result_df.dropna(subset=existing_cols)

    logger.info(f"特征计算完成，有效数据: {len(result_df)} 条")

    return result_df


def prepare_training_data(df):
    """
    准备训练数据

    参数:
        df: 包含特征的DataFrame

    返回:
        X, y: 特征和标签
    """
    logger.info("\n准备训练数据...")

    # 选择特征列
    feature_columns = [
        'return', 'volume_change',
        'price_to_ma5', 'price_to_ma10', 'price_to_ma20',
        'volatility_5', 'volatility_10',
        'rsi', 'macd', 'macd_signal',
        'volume_ratio', 'momentum_5'
    ]

    # 确保所有特征列都存在
    available_features = [col for col in feature_columns if col in df.columns]

    X = df[available_features].values
    y = df['label'].values

    logger.info(f"特征维度: {X.shape}")
    logger.info(f"标签分布: 涨={np.sum(y==1)} ({np.sum(y==1)/len(y)*100:.1f}%), "
                f"跌={np.sum(y==0)} ({np.sum(y==0)/len(y)*100:.1f}%)")

    return X, y, available_features


def train_models(X, y, n_features):
    """
    训练深度学习模型

    参数:
        X: 特征数据
        y: 标签数据
        n_features: 特征数量
    """
    logger.info("\n" + "=" * 80)
    logger.info("训练深度学习模型")
    logger.info("=" * 80)

    from deep_learning_models import DeepLearningModels
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import StandardScaler
    import pickle

    # 数据标准化
    logger.info("数据标准化...")
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    # 划分数据集
    logger.info("划分数据集...")
    X_train, X_temp, y_train, y_temp = train_test_split(
        X_scaled, y, test_size=0.3, random_state=42, stratify=y
    )
    X_val, X_test, y_val, y_test = train_test_split(
        X_temp, y_temp, test_size=0.5, random_state=42, stratify=y_temp
    )

    logger.info(f"训练集: {len(X_train)} 样本")
    logger.info(f"验证集: {len(X_val)} 样本")
    logger.info(f"测试集: {len(X_test)} 样本")

    # 创建深度学习模型
    dl_models = DeepLearningModels(sequence_length=1, n_features=n_features)

    # 训练LSTM
    logger.info("\n训练LSTM模型...")
    dl_models.train_model('lstm', X_train, y_train, X_val, y_val, epochs=30, batch_size=64)

    # 训练Transformer
    logger.info("\n训练Transformer模型...")
    dl_models.train_model('transformer', X_train, y_train, X_val, y_val, epochs=30, batch_size=64)

    # 训练DNN
    logger.info("\n训练DNN模型...")
    dl_models.train_model('dnn', X_train, y_train, X_val, y_val, epochs=30, batch_size=64)

    # 评估所有模型
    logger.info("\n" + "=" * 80)
    logger.info("模型评估")
    logger.info("=" * 80)

    results = {}
    for model_name in ['lstm', 'transformer', 'dnn']:
        metrics = dl_models.evaluate(model_name, X_test, y_test)
        results[model_name] = metrics

    # 保存模型
    logger.info("\n保存模型...")
    dl_models.save_models()

    # 保存scaler
    scaler_path = Path('data/dl_models/scaler.pkl')
    with open(scaler_path, 'wb') as f:
        pickle.dump(scaler, f)
    logger.info(f"Scaler已保存: {scaler_path}")

    return results


def main():
    """主函数"""
    print('=' * 80)
    print('使用真实历史数据训练深度学习模型')
    print('=' * 80)
    print()

    start_time = time.time()

    # 1. 加载历史数据
    logger.info("步骤 1/4: 加载历史数据")
    data_dir = Path('data/historical_data')
    df = load_downloaded_data(data_dir)

    if df is None or len(df) == 0:
        logger.error("没有可用的历史数据，请先运行 download_historical_data_akshare.py")
        return

    # 2. 计算特征
    logger.info("\n步骤 2/4: 计算技术指标")
    df_features = calculate_features(df)

    if df_features is None or len(df_features) == 0:
        logger.error("特征计算失败")
        return

    # 3. 准备训练数据
    logger.info("\n步骤 3/4: 准备训练数据")
    X, y, feature_names = prepare_training_data(df_features)

    if X is None or len(X) == 0:
        logger.error("训练数据准备失败")
        return

    # 4. 训练模型
    logger.info("\n步骤 4/4: 训练深度学习模型")
    results = train_models(X, y, len(feature_names))

    # 完成
    elapsed_time = time.time() - start_time

    logger.info("\n" + "=" * 80)
    logger.info("训练完成！")
    logger.info("=" * 80)
    logger.info(f"总耗时: {elapsed_time/60:.1f} 分钟")
    logger.info(f"训练数据: {len(X)} 条记录")
    logger.info(f"特征数量: {len(feature_names)}")
    logger.info("\n模型性能:")
    for model_name, metrics in results.items():
        logger.info(f"  {model_name.upper()}: 准确率={metrics['accuracy']:.4f}, AUC={metrics.get('auc', 0):.4f}")

    print()
    print('=' * 80)
    print('训练完成！模型已保存到 data/dl_models/')
    print('=' * 80)


if __name__ == '__main__':
    main()
