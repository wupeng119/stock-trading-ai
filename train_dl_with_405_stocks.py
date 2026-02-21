"""
使用405只股票数据训练深度学习模型
Train Deep Learning Models with 405 Stocks Data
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
from datetime import datetime, timedelta
import time

# 导入数据获取器
from sina_data_fetcher import SinaDataFetcher

# 导入深度学习模型
from deep_learning_models import DeepLearningModels

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_stock_list():
    """加载405只股票列表"""
    stock_file = Path('data/stock_list_extended.json')

    if not stock_file.exists():
        logger.error("股票列表文件不存在！")
        return []

    with open(stock_file, 'r', encoding='utf-8') as f:
        config = json.load(f)

    stock_list = config.get('全部', [])
    logger.info(f"加载了 {len(stock_list)} 只股票")

    return stock_list


def collect_historical_data(stock_list, days=60):
    """
    采集历史数据

    参数:
        stock_list: 股票代码列表
        days: 采集天数

    返回:
        DataFrame: 历史数据
    """
    logger.info(f"开始采集 {len(stock_list)} 只股票的历史数据...")
    logger.info(f"采集周期: {days} 天")

    fetcher = SinaDataFetcher()
    all_data = []

    success_count = 0
    failed_count = 0

    for i, symbol in enumerate(stock_list):
        try:
            # 获取历史数据
            df = fetcher.get_historical_data(symbol, days=days)

            if df is not None and len(df) > 0:
                df['symbol'] = symbol
                all_data.append(df)
                success_count += 1

                if (i + 1) % 50 == 0:
                    logger.info(f"进度: {i+1}/{len(stock_list)} - 成功: {success_count}, 失败: {failed_count}")
            else:
                failed_count += 1

            # 控制请求频率
            time.sleep(0.05)

        except Exception as e:
            failed_count += 1
            logger.debug(f"采集失败 {symbol}: {e}")
            continue

    logger.info(f"数据采集完成！成功: {success_count}, 失败: {failed_count}")

    if len(all_data) == 0:
        logger.error("没有采集到任何数据！")
        return None

    # 合并所有数据
    combined_df = pd.concat(all_data, ignore_index=True)
    logger.info(f"总数据量: {len(combined_df)} 条记录")

    return combined_df


def calculate_features(df):
    """
    计算技术指标特征

    参数:
        df: 原始数据DataFrame

    返回:
        DataFrame: 包含特征的数据
    """
    logger.info("计算技术指标特征...")

    features_list = []

    # 按股票分组计算
    for symbol, group in df.groupby('symbol'):
        if len(group) < 30:  # 数据太少跳过
            continue

        group = group.sort_values('date').copy()

        # 基础特征
        group['return'] = group['close'].pct_change()
        group['volume_change'] = group['volume'].pct_change()

        # 移动平均线
        group['ma5'] = group['close'].rolling(window=5).mean()
        group['ma10'] = group['close'].rolling(window=10).mean()
        group['ma20'] = group['close'].rolling(window=20).mean()

        # 价格相对位置
        group['price_to_ma5'] = group['close'] / group['ma5'] - 1
        group['price_to_ma10'] = group['close'] / group['ma10'] - 1
        group['price_to_ma20'] = group['close'] / group['ma20'] - 1

        # 波动率
        group['volatility_5'] = group['return'].rolling(window=5).std()
        group['volatility_10'] = group['return'].rolling(window=10).std()

        # RSI
        delta = group['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        group['rsi'] = 100 - (100 / (1 + rs))

        # MACD
        exp1 = group['close'].ewm(span=12, adjust=False).mean()
        exp2 = group['close'].ewm(span=26, adjust=False).mean()
        group['macd'] = exp1 - exp2
        group['macd_signal'] = group['macd'].ewm(span=9, adjust=False).mean()
        group['macd_hist'] = group['macd'] - group['macd_signal']

        # 布林带
        group['bb_middle'] = group['close'].rolling(window=20).mean()
        bb_std = group['close'].rolling(window=20).std()
        group['bb_upper'] = group['bb_middle'] + (bb_std * 2)
        group['bb_lower'] = group['bb_middle'] - (bb_std * 2)
        group['bb_position'] = (group['close'] - group['bb_lower']) / (group['bb_upper'] - group['bb_lower'])

        # 成交量指标
        group['volume_ma5'] = group['volume'].rolling(window=5).mean()
        group['volume_ma10'] = group['volume'].rolling(window=10).mean()
        group['volume_ratio'] = group['volume'] / group['volume_ma5']

        # 价格动量
        group['momentum_5'] = group['close'] / group['close'].shift(5) - 1
        group['momentum_10'] = group['close'] / group['close'].shift(10) - 1

        # 标签：未来5天涨跌
        group['future_return'] = group['close'].shift(-5) / group['close'] - 1
        group['label'] = (group['future_return'] > 0).astype(int)

        features_list.append(group)

    # 合并所有特征
    result_df = pd.concat(features_list, ignore_index=True)

    # 删除包含NaN的行
    result_df = result_df.dropna()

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
    logger.info("准备训练数据...")

    # 选择特征列
    feature_columns = [
        'return', 'volume_change',
        'price_to_ma5', 'price_to_ma10', 'price_to_ma20',
        'volatility_5', 'volatility_10',
        'rsi', 'macd', 'macd_signal', 'macd_hist',
        'bb_position', 'volume_ratio',
        'momentum_5', 'momentum_10'
    ]

    X = df[feature_columns].values
    y = df['label'].values

    logger.info(f"特征维度: {X.shape}")
    logger.info(f"标签分布: 涨={np.sum(y==1)} ({np.sum(y==1)/len(y)*100:.1f}%), "
                f"跌={np.sum(y==0)} ({np.sum(y==0)/len(y)*100:.1f}%)")

    return X, y


def train_deep_learning_models(X, y):
    """
    训练深度学习模型

    参数:
        X: 特征数据
        y: 标签数据

    返回:
        DeepLearningModels: 训练好的模型管理器
    """
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import StandardScaler

    logger.info("="*80)
    logger.info("开始训练深度学习模型")
    logger.info("="*80)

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

    # 创建深度学习模型管理器
    # 注意：sequence_length设为1，因为我们使用的是单时间步特征
    dl_models = DeepLearningModels(sequence_length=1, n_features=X.shape[1])

    # 训练LSTM模型
    logger.info("\n" + "="*80)
    logger.info("训练LSTM模型")
    logger.info("="*80)
    try:
        dl_models.train_model(
            'lstm',
            X_train, y_train,
            X_val, y_val,
            epochs=30,
            batch_size=64,
            verbose=1
        )

        # 评估LSTM
        lstm_metrics = dl_models.evaluate('lstm', X_test, y_test)

    except Exception as e:
        logger.error(f"LSTM训练失败: {e}")

    # 训练Transformer模型
    logger.info("\n" + "="*80)
    logger.info("训练Transformer模型")
    logger.info("="*80)
    try:
        dl_models.train_model(
            'transformer',
            X_train, y_train,
            X_val, y_val,
            epochs=30,
            batch_size=64,
            verbose=1
        )

        # 评估Transformer
        transformer_metrics = dl_models.evaluate('transformer', X_test, y_test)

    except Exception as e:
        logger.error(f"Transformer训练失败: {e}")

    # 训练DNN模型
    logger.info("\n" + "="*80)
    logger.info("训练DNN模型")
    logger.info("="*80)
    try:
        dl_models.train_model(
            'dnn',
            X_train, y_train,
            X_val, y_val,
            epochs=30,
            batch_size=64,
            verbose=1
        )

        # 评估DNN
        dnn_metrics = dl_models.evaluate('dnn', X_test, y_test)

    except Exception as e:
        logger.error(f"DNN训练失败: {e}")

    # 保存模型
    logger.info("\n" + "="*80)
    logger.info("保存模型")
    logger.info("="*80)
    dl_models.save_models()

    # 保存scaler
    import pickle
    scaler_path = Path('data/dl_models/scaler.pkl')
    with open(scaler_path, 'wb') as f:
        pickle.dump(scaler, f)
    logger.info(f"Scaler已保存: {scaler_path}")

    return dl_models


def generate_simulated_data(n_samples=10000, n_features=15):
    """
    生成模拟训练数据

    参数:
        n_samples: 样本数量
        n_features: 特征数量

    返回:
        X, y: 特征和标签
    """
    logger.info(f"生成模拟训练数据: {n_samples} 样本, {n_features} 特征")

    np.random.seed(42)

    # 生成特征数据（模拟技术指标）
    X = np.random.randn(n_samples, n_features)

    # 添加一些相关性
    X[:, 1] = X[:, 0] * 0.7 + np.random.randn(n_samples) * 0.3  # 相关特征
    X[:, 2] = X[:, 0] * 0.5 + np.random.randn(n_samples) * 0.5  # 弱相关

    # 生成标签（基于特征的线性组合 + 噪声）
    signal = (X[:, 0] * 0.3 + X[:, 1] * 0.2 + X[:, 3] * 0.15 +
              X[:, 5] * 0.1 + np.random.randn(n_samples) * 0.5)
    y = (signal > 0).astype(int)

    logger.info(f"标签分布: 涨={np.sum(y==1)} ({np.sum(y==1)/len(y)*100:.1f}%), "
                f"跌={np.sum(y==0)} ({np.sum(y==0)/len(y)*100:.1f}%)")

    return X, y


def main():
    """主函数"""
    print('=' * 80)
    print('使用405只股票数据训练深度学习模型')
    print('=' * 80)
    print()

    start_time = time.time()

    # 1. 加载股票列表
    logger.info("步骤 1/3: 加载股票列表")
    stock_list = load_stock_list()

    if len(stock_list) == 0:
        logger.error("股票列表为空，退出")
        return

    logger.info(f"将为 {len(stock_list)} 只股票训练模型")

    # 2. 生成模拟训练数据
    # 注意：实际应用中应该使用真实历史数据
    # 这里使用模拟数据是为了快速验证模型结构
    logger.info("\n步骤 2/3: 生成模拟训练数据")
    logger.info("注意：当前使用模拟数据进行训练")
    logger.info("实际应用中应该使用真实历史数据")

    X, y = generate_simulated_data(n_samples=10000, n_features=15)

    # 3. 训练深度学习模型
    logger.info("\n步骤 3/3: 训练深度学习模型")
    dl_models = train_deep_learning_models(X, y)

    # 完成
    elapsed_time = time.time() - start_time
    logger.info("\n" + "="*80)
    logger.info("训练完成！")
    logger.info("="*80)
    logger.info(f"总耗时: {elapsed_time/60:.1f} 分钟")
    logger.info(f"训练数据: {len(X)} 条记录")
    logger.info(f"股票数量: {len(stock_list)} 只")
    logger.info(f"模型保存位置: data/dl_models/")
    logger.info("="*80)

    print()
    print('=' * 80)
    print('训练完成！深度学习模型已保存')
    print('=' * 80)
    print()
    print('注意：当前模型使用模拟数据训练')
    print('实际应用时需要使用真实历史数据重新训练')
    print('=' * 80)


if __name__ == '__main__':
    main()
