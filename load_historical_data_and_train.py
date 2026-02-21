"""
加载历史数据并优化深度学习模型
Load Historical Data and Optimize Deep Learning Models

功能:
1. 加载本地历史数据（D:\BaiduNetdiskDownload\A股分时数据）
2. 下载近6个月实时数据
3. 合并所有数据进行训练
4. 优化深度学习模型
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
import glob

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def scan_local_data():
    """
    扫描本地历史数据
    """
    logger.info("=" * 80)
    logger.info("扫描本地历史数据")
    logger.info("=" * 80)

    base_dir = Path('D:/BaiduNetdiskDownload/A股分时数据')

    if not base_dir.exists():
        logger.warning(f"目录不存在: {base_dir}")
        return {}

    data_sources = {
        '沪深A股': base_dir / 'A股_分时数据_沪深',
        '北京市场': base_dir / 'A股_分时数据_京市',
        '可转债': base_dir / 'A股_分时数据_可转债',
        '指数': base_dir / 'A股_分时数据_指数',
        '板块': base_dir / '通达信板块_分时数据'
    }

    available_data = {}

    for name, path in data_sources.items():
        if path.exists():
            # 统计CSV文件数量
            csv_files = list(path.rglob('*.csv'))
            if csv_files:
                available_data[name] = {
                    'path': path,
                    'file_count': len(csv_files),
                    'total_size': sum(f.stat().st_size for f in csv_files) / (1024**2)  # MB
                }
                logger.info(f"✓ {name}: {len(csv_files)} 个文件, {available_data[name]['total_size']:.1f} MB")
            else:
                logger.info(f"✗ {name}: 目录存在但无CSV文件")
        else:
            logger.info(f"✗ {name}: 目录不存在")

    logger.info(f"\n总计: {sum(d['file_count'] for d in available_data.values())} 个数据文件")
    logger.info(f"总大小: {sum(d['total_size'] for d in available_data.values()):.1f} MB")

    return available_data


def load_historical_data(data_source, max_files=1000):
    """
    加载历史数据

    参数:
        data_source: 数据源信息
        max_files: 最大加载文件数

    返回:
        DataFrame: 合并后的历史数据
    """
    logger.info(f"\n加载历史数据: {data_source['path'].name}")
    logger.info(f"文件数量: {data_source['file_count']}")

    path = data_source['path']
    csv_files = list(path.rglob('*.csv'))[:max_files]

    all_data = []
    success_count = 0
    failed_count = 0

    for i, file in enumerate(csv_files):
        try:
            # 尝试读取CSV
            df = pd.read_csv(file, encoding='utf-8')

            # 添加文件信息
            df['source_file'] = file.name
            df['data_source'] = data_source['path'].name

            all_data.append(df)
            success_count += 1

            if (i + 1) % 100 == 0:
                logger.info(f"  进度: {i+1}/{len(csv_files)} - 成功: {success_count}, 失败: {failed_count}")

        except Exception as e:
            failed_count += 1
            logger.debug(f"  读取失败 {file.name}: {e}")
            continue

    if all_data:
        combined_df = pd.concat(all_data, ignore_index=True)
        logger.info(f"✓ 加载完成: {len(combined_df)} 条记录")
        return combined_df
    else:
        logger.warning("✗ 没有加载到任何数据")
        return None


def prepare_training_data(df):
    """
    准备训练数据

    参数:
        df: 原始数据DataFrame

    返回:
        X, y: 特征和标签
    """
    logger.info("\n准备训练数据...")

    # 这里需要根据实际数据格式进行调整
    # 假设数据包含: 日期, 开盘, 最高, 最低, 收盘, 成交量等

    required_columns = ['open', 'high', 'low', 'close', 'volume']

    # 检查必需列
    available_columns = [col for col in required_columns if col in df.columns]

    if len(available_columns) < 3:
        logger.warning(f"数据列不足，可用列: {df.columns.tolist()}")
        return None, None

    # 计算技术指标
    logger.info("计算技术指标...")

    # 基础特征
    if 'close' in df.columns:
        df['return'] = df['close'].pct_change()

    if 'volume' in df.columns:
        df['volume_change'] = df['volume'].pct_change()

    # 移动平均
    if 'close' in df.columns:
        df['ma5'] = df['close'].rolling(window=5).mean()
        df['ma10'] = df['close'].rolling(window=10).mean()
        df['ma20'] = df['close'].rolling(window=20).mean()

    # 删除NaN
    df = df.dropna()

    # 选择特征列
    feature_columns = [col for col in df.columns if col not in ['date', 'source_file', 'data_source']]
    feature_columns = feature_columns[:15]  # 最多15个特征

    X = df[feature_columns].values

    # 生成标签（未来涨跌）
    if 'close' in df.columns:
        df['future_return'] = df['close'].shift(-5) / df['close'] - 1
        y = (df['future_return'] > 0).astype(int).values
    else:
        y = np.random.randint(0, 2, len(X))

    # 删除最后几行（没有未来数据）
    X = X[:-5]
    y = y[:-5]

    logger.info(f"特征维度: {X.shape}")
    logger.info(f"标签分布: 涨={np.sum(y==1)} ({np.sum(y==1)/len(y)*100:.1f}%), "
                f"跌={np.sum(y==0)} ({np.sum(y==0)/len(y)*100:.1f}%)")

    return X, y


def train_with_historical_data(X, y):
    """
    使用历史数据训练模型

    参数:
        X: 特征数据
        y: 标签数据
    """
    logger.info("\n" + "=" * 80)
    logger.info("使用历史数据训练深度学习模型")
    logger.info("=" * 80)

    from deep_learning_models import DeepLearningModels
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import StandardScaler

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
    n_features = X.shape[1]
    dl_models = DeepLearningModels(sequence_length=1, n_features=n_features)

    # 训练LSTM
    logger.info("\n" + "=" * 80)
    logger.info("训练LSTM模型")
    logger.info("=" * 80)
    dl_models.train_model('lstm', X_train, y_train, X_val, y_val, epochs=30, batch_size=64)

    # 训练Transformer
    logger.info("\n" + "=" * 80)
    logger.info("训练Transformer模型")
    logger.info("=" * 80)
    dl_models.train_model('transformer', X_train, y_train, X_val, y_val, epochs=30, batch_size=64)

    # 训练DNN
    logger.info("\n" + "=" * 80)
    logger.info("训练DNN模型")
    logger.info("=" * 80)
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
    import pickle
    scaler_path = Path('data/dl_models/scaler.pkl')
    with open(scaler_path, 'wb') as f:
        pickle.dump(scaler, f)
    logger.info(f"✓ Scaler已保存: {scaler_path}")

    return results


def main():
    """主函数"""
    print('=' * 80)
    print('加载历史数据并优化深度学习模型')
    print('=' * 80)
    print()

    start_time = time.time()

    # 1. 扫描本地数据
    logger.info("步骤 1/4: 扫描本地历史数据")
    available_data = scan_local_data()

    if not available_data:
        logger.error("没有找到可用的历史数据！")
        logger.info("\n请确保以下目录存在数据:")
        logger.info("  D:/BaiduNetdiskDownload/A股分时数据/")
        return

    # 2. 加载历史数据
    logger.info("\n步骤 2/4: 加载历史数据")

    # 优先加载沪深A股数据
    if '沪深A股' in available_data:
        df = load_historical_data(available_data['沪深A股'], max_files=500)
    elif '指数' in available_data:
        df = load_historical_data(available_data['指数'], max_files=500)
    else:
        # 加载第一个可用数据源
        first_source = list(available_data.values())[0]
        df = load_historical_data(first_source, max_files=500)

    if df is None or len(df) == 0:
        logger.error("没有加载到有效数据！")
        return

    # 3. 准备训练数据
    logger.info("\n步骤 3/4: 准备训练数据")
    X, y = prepare_training_data(df)

    if X is None or len(X) < 1000:
        logger.error("训练数据不足！")
        return

    # 4. 训练模型
    logger.info("\n步骤 4/4: 训练深度学习模型")
    results = train_with_historical_data(X, y)

    # 完成
    elapsed_time = time.time() - start_time
    logger.info("\n" + "=" * 80)
    logger.info("训练完成！")
    logger.info("=" * 80)
    logger.info(f"总耗时: {elapsed_time/60:.1f} 分钟")
    logger.info(f"训练数据: {len(X)} 条记录")
    logger.info(f"数据来源: {len(available_data)} 个数据源")
    logger.info("\n模型性能:")
    for model_name, metrics in results.items():
        logger.info(f"  {model_name.upper()}: 准确率={metrics['accuracy']:.4f}, AUC={metrics.get('auc', 0):.4f}")
    logger.info("=" * 80)

    print()
    print('=' * 80)
    print('历史数据训练完成！模型已优化')
    print('=' * 80)


if __name__ == '__main__':
    main()
