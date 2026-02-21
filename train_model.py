"""
训练LSTM+Transformer模型
目标: 使用真实数据训练模型，达到准确率>90%
"""

import sys
sys.path.append('C:\\Users\\55155\\quant_trading_pdf')

import torch
import logging
from pathlib import Path
import pandas as pd
import numpy as np
from datetime import datetime

from src.models.lstm_transformer import create_model, LSTMTransformerConfig
from src.training.dataset import create_dataloaders
from src.training.trainer import create_trainer
from src.training.hyperparameter_tuner import EarlyStopping, LearningRateScheduler

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_training_data():
    """加载训练数据"""
    logger.info("=" * 80)
    logger.info("加载训练数据")
    logger.info("=" * 80)

    # 尝试加载FastDataLoader生成的数据
    data_path = Path('C:/Users/55155/quant_trading_pdf/data/fast_cache/60分钟_2023_2024.parquet')

    if data_path.exists():
        logger.info(f"从Parquet文件加载: {data_path}")
        data = pd.read_parquet(data_path)
        logger.info(f"✓ 数据加载成功: {len(data)} 条记录")
        logger.info(f"  特征数: {len(data.columns)}")
        logger.info(f"  股票数: {data['code'].nunique() if 'code' in data.columns else 'N/A'}")
        return data
    else:
        logger.error(f"数据文件不存在: {data_path}")
        logger.info("请先运行FastDataLoader生成数据")
        return None


def prepare_features(data):
    """准备特征和目标"""
    logger.info("=" * 80)
    logger.info("准备特征和目标")
    logger.info("=" * 80)

    logger.info(f"原始列名: {list(data.columns)}")

    # 重命名列（处理中文列名）
    column_mapping = {
        '时间': 'date',
        '代码': 'code',
        '名称': 'name',
        '开盘价': 'open',
        '收盘价': 'close',
        '最高价': 'high',
        '最低价': 'low',
        '成交量': 'volume',
        '成交额': 'amount',
        '振幅': 'amplitude',
        '涨跌幅': 'pct_change'
    }

    # 重命名存在的列
    rename_dict = {k: v for k, v in column_mapping.items() if k in data.columns}
    data = data.rename(columns=rename_dict)
    logger.info(f"✓ 重命名列: {list(data.columns)}")

    # 排除非特征列
    exclude_cols = ['code', 'name', 'date', 'datetime', 'time', 'timestamp']

    # 创建目标列（预测下一期涨跌）
    if 'close' in data.columns and 'code' in data.columns:
        data = data.sort_values(['code', 'date'])
        data['target'] = data.groupby('code')['close'].pct_change().shift(-1)
        logger.info("✓ 创建目标列: 预测下一期收益率")
    else:
        logger.error(f"数据中缺少必要列: close={('close' in data.columns)}, code={('code' in data.columns)}")
        return None

    # 删除缺失值
    data = data.dropna()
    logger.info(f"✓ 删除缺失值后: {len(data)} 条记录")

    return data


def main():
    """主训练流程"""
    logger.info("=" * 80)
    logger.info("🚀 开始训练LSTM+Transformer模型")
    logger.info("=" * 80)
    logger.info(f"训练时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 80)

    # 1. 加载数据
    data = load_training_data()
    if data is None:
        return

    # 2. 准备特征
    data = prepare_features(data)
    if data is None:
        return

    # 3. 创建数据加载器
    logger.info("=" * 80)
    logger.info("创建数据加载器")
    logger.info("=" * 80)

    try:
        train_loader, val_loader, test_loader = create_dataloaders(
            data=data,
            seq_len=60,
            batch_size=32,
            train_ratio=0.7,
            val_ratio=0.15,
            test_ratio=0.15,
            target_col='target',
            scale=True,
            augment_train=True
        )

        logger.info(f"✓ 训练批次: {len(train_loader)}")
        logger.info(f"✓ 验证批次: {len(val_loader)}")
        logger.info(f"✓ 测试批次: {len(test_loader)}")

    except Exception as e:
        logger.error(f"创建数据加载器失败: {e}")
        return

    # 4. 创建模型
    logger.info("=" * 80)
    logger.info("创建LSTM+Transformer模型")
    logger.info("=" * 80)

    # 获取特征维度
    sample_X, _ = next(iter(train_loader))
    input_dim = sample_X.shape[2]
    logger.info(f"输入维度: {input_dim}")

    config = LSTMTransformerConfig(
        input_dim=input_dim,
        d_model=256,
        num_heads=8,
        num_layers=4,
        lstm_hidden_dim=128,
        lstm_num_layers=2,
        dropout=0.1,
        output_dim=1
    )

    model = create_model(config)
    logger.info(f"✓ 模型创建成功")
    logger.info(f"  参数量: {sum(p.numel() for p in model.parameters()):,}")

    # 5. 创建训练器
    logger.info("=" * 80)
    logger.info("创建训练器")
    logger.info("=" * 80)

    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    logger.info(f"使用设备: {device}")

    trainer = create_trainer(
        model=model,
        train_loader=train_loader,
        val_loader=val_loader,
        test_loader=test_loader,
        learning_rate=0.001,
        weight_decay=1e-5,
        device=device
    )

    # 6. 训练模型
    logger.info("=" * 80)
    logger.info("开始训练")
    logger.info("=" * 80)

    # 早停策略
    early_stopping = EarlyStopping(
        patience=10,
        min_delta=0.001,
        mode='min'
    )

    # 学习率调度
    lr_scheduler = LearningRateScheduler(
        optimizer=trainer.optimizer,
        patience=5,
        factor=0.5,
        min_lr=1e-6
    )

    # 训练
    history = trainer.train(
        n_epochs=100,
        early_stopping=early_stopping,
        lr_scheduler=lr_scheduler,
        save_best=True,
        save_every=10
    )

    # 7. 测试模型
    logger.info("=" * 80)
    logger.info("测试模型")
    logger.info("=" * 80)

    test_loss, test_acc = trainer.test()
    logger.info(f"测试损失: {test_loss:.4f}")
    logger.info(f"测试准确率: {test_acc:.4f} ({test_acc*100:.2f}%)")

    # 8. 生成训练摘要
    logger.info("=" * 80)
    logger.info("训练摘要")
    logger.info("=" * 80)

    summary = trainer.get_summary()
    for key, value in summary.items():
        if isinstance(value, float):
            logger.info(f"  {key}: {value:.4f}")
        else:
            logger.info(f"  {key}: {value}")

    # 9. 评估结果
    logger.info("=" * 80)
    logger.info("评估结果")
    logger.info("=" * 80)

    if test_acc >= 0.90:
        logger.info("✅ 成功达到目标准确率 >90%!")
    else:
        logger.info(f"⚠️ 当前准确率 {test_acc*100:.2f}% 未达到目标 90%")
        logger.info("建议:")
        logger.info("  1. 增加训练轮数")
        logger.info("  2. 调整超参数")
        logger.info("  3. 增加数据增强")
        logger.info("  4. 使用超参数优化")

    logger.info("=" * 80)
    logger.info("✅ 训练完成")
    logger.info("=" * 80)
    logger.info(f"最佳模型保存在: checkpoints/best_model.pth")
    logger.info(f"训练历史保存在: logs/training_history.json")


if __name__ == '__main__':
    main()
