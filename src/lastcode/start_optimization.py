"""
开始使用深度学习优化 - 完整流程演示
"""

import sys
import pandas as pd
import numpy as np
from pathlib import Path

from config import Config
from utils import logger
from data_get import DataFetcher
from advanced_optimizer import AdvancedDLOptimizer


def main():
    logger.info("=" * 60)
    logger.info("开始使用深度学习优化功能")
    logger.info("=" * 60)

    # 步骤1: 获取数据
    logger.info("\n[步骤 1/4] 获取数据")
    fetcher = DataFetcher()

    try:
        df = fetcher.get_historical_data()
        if df is not None and len(df) > 100:
            logger.info(f"✓ 成功获取真实数据: {len(df)} 条记录")
            logger.info(f"  日期范围: {df.iloc[0]['date']} 到 {df.iloc[-1]['date']}")
        else:
            raise ValueError("数据不足")
    except Exception as e:
        logger.warning(f"无法获取真实数据: {e}")
        logger.info("使用模拟数据进行演示...")

        # 生成模拟数据
        dates = pd.date_range('2020-01-01', '2023-12-31', freq='D')
        np.random.seed(42)
        price = 100 * np.exp(np.cumsum(np.random.randn(len(dates)) * 0.02))

        df = pd.DataFrame({
            'date': dates,
            'open': price * (1 + np.random.randn(len(dates)) * 0.01),
            'high': price * (1 + abs(np.random.randn(len(dates))) * 0.02),
            'low': price * (1 - abs(np.random.randn(len(dates))) * 0.02),
            'close': price,
            'volume': np.random.randint(1000000, 10000000, len(dates))
        })
        logger.info(f"✓ 生成模拟数据: {len(df)} 条记录")

    # 步骤2: 创建优化器
    logger.info("\n[步骤 2/4] 创建高级深度学习优化器")
    optimizer = AdvancedDLOptimizer()
    logger.info("✓ 优化器创建成功")

    # 步骤3: 运行优化流程 (快速模式)
    logger.info("\n[步骤 3/4] 运行优化流程")
    logger.info("配置: 启用基础模型训练 + 注意力机制")
    logger.info("(跳过 RL/蒸馏/对抗训练以加快速度)")

    try:
        results = optimizer.full_optimization_pipeline(
            df,
            enable_rl=False,              # 跳过 RL (耗时)
            enable_attention=True,        # 启用注意力
            enable_distillation=False,    # 跳过蒸馏
            enable_adversarial=False,     # 跳过对抗
            enable_compression=False      # 跳过压缩
        )

        logger.info("\n✓ 优化流程完成!")

        # 步骤4: 显示结果
        logger.info("\n[步骤 4/4] 优化结果")
        logger.info("-" * 60)

        if 'base_models' in results:
            logger.info("\n基础模型训练结果:")
            for model_name, metrics in results['base_models'].items():
                logger.info(f"  {model_name}:")
                for metric, value in metrics.items():
                    logger.info(f"    {metric}: {value:.4f}")

        if 'attention_models' in results:
            logger.info("\n注意力模型结果:")
            for model_name, metrics in results['attention_models'].items():
                logger.info(f"  {model_name}:")
                for metric, value in metrics.items():
                    logger.info(f"    {metric}: {value:.4f}")

        # 保存位置
        logger.info("\n模型保存位置:")
        save_dir = Path(Config.DEEP_LEARNING['model_save_dir'])
        logger.info(f"  {save_dir}")

        logger.info("\n" + "=" * 60)
        logger.info("深度学习优化完成!")
        logger.info("=" * 60)

        logger.info("\n下一步建议:")
        logger.info("1. 查看模型文件: data/dl_models/")
        logger.info("2. 运行完整优化: enable_rl=True, enable_distillation=True")
        logger.info("3. 生成交易信号: optimizer.predict(df)")
        logger.info("4. 查看文档: 使用说明.md")

        return 0

    except Exception as e:
        logger.error(f"\n✗ 优化失败: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())
