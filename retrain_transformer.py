"""
重新训练 Transformer 模型
使用现有数据重新训练以兼容 TensorFlow 2.20.0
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

# 导入深度学习模型
from deep_learning_models import DeepLearningModels

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_training_data():
    """加载已有的训练数据"""
    data_file = Path('data/training_data.pkl')

    if not data_file.exists():
        logger.error("训练数据文件不存在！")
        logger.info("请先运行 train_dl_with_405_stocks.py 生成训练数据")
        return None, None

    logger.info("加载训练数据...")
    import pickle
    with open(data_file, 'rb') as f:
        data = pickle.load(f)

    X_train = data.get('X_train')
    y_train = data.get('y_train')

    logger.info(f"训练数据形状: X={X_train.shape}, y={y_train.shape}")
    return X_train, y_train


def main():
    """主函数"""
    logger.info("=" * 80)
    logger.info("重新训练 Transformer 模型")
    logger.info("=" * 80)

    # 加载训练数据
    X_train, y_train = load_training_data()

    if X_train is None:
        logger.error("无法加载训练数据，退出")
        return

    # 初始化深度学习模型
    sequence_length = X_train.shape[1]
    n_features = X_train.shape[2]

    logger.info(f"序列长度: {sequence_length}")
    logger.info(f"特征数量: {n_features}")

    dl_models = DeepLearningModels(
        sequence_length=sequence_length,
        n_features=n_features
    )

    # 构建 Transformer 模型
    logger.info("=" * 80)
    logger.info("构建 Transformer 模型")
    logger.info("=" * 80)

    transformer_model = dl_models.build_transformer_model(
        num_heads=4,
        ff_dim=128,
        num_blocks=2,
        dropout=0.1
    )

    logger.info("模型结构:")
    transformer_model.summary()

    # 训练模型
    logger.info("=" * 80)
    logger.info("开始训练 Transformer 模型")
    logger.info("=" * 80)

    history = dl_models.train_model(
        model=transformer_model,
        X_train=X_train,
        y_train=y_train,
        model_name='transformer',
        epochs=50,
        batch_size=32,
        validation_split=0.2
    )

    # 保存模型
    logger.info("=" * 80)
    logger.info("保存 Transformer 模型")
    logger.info("=" * 80)

    dl_models.save_model('transformer')

    logger.info("✓ Transformer 模型训练完成！")
    logger.info("=" * 80)


if __name__ == '__main__':
    main()
