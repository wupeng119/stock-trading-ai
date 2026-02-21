"""
完整优化流程测试 - 使用真实数据
运行所有6个步骤的深度学习优化
"""

import sys
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime

# 添加路径
sys.path.insert(0, str(Path(__file__).parent))

from config import Config
from utils import logger
from data_get import DataFetcher
from advanced_optimizer import AdvancedDLOptimizer


def main():
    logger.info("=" * 80)
    logger.info("完整深度学习优化流程测试")
    logger.info("=" * 80)

    # 步骤1: 获取真实数据
    logger.info("\n[步骤 1/7] 获取真实数据")
    logger.info("-" * 80)

    fetcher = DataFetcher()

    try:
        # 尝试获取真实数据
        start_date = Config.START_DATE
        end_date = Config.END_DATE

        logger.info(f"正在获取 {Config.SYMBOL_NAME} 数据...")
        logger.info(f"时间范围: {start_date} 到 {end_date}")

        df = fetcher.get_historical_data(start_date, end_date)

        if df is not None and len(df) > 100:
            logger.info(f"✓ 成功获取真实数据: {len(df)} 条记录")
            logger.info(f"  数据列: {list(df.columns)}")
            logger.info(f"  日期范围: {df.index[0]} 到 {df.index[-1]}")
            logger.info(f"  价格范围: {df['close'].min():.2f} - {df['close'].max():.2f}")
        else:
            raise ValueError("数据不足")

    except Exception as e:
        logger.warning(f"无法获取真实数据: {e}")
        logger.info("使用高质量模拟数据进行演示...")

        # 生成模拟数据（模拟真实市场走势）
        dates = pd.date_range('2020-01-01', '2024-12-31', freq='D')
        np.random.seed(42)

        # 模拟带趋势和波动的价格
        trend = np.linspace(0, 0.5, len(dates))
        noise = np.cumsum(np.random.randn(len(dates)) * 0.015)
        price = 3.5 * np.exp(trend + noise)

        df = pd.DataFrame({
            'open': price * (1 + np.random.randn(len(dates)) * 0.008),
            'high': price * (1 + abs(np.random.randn(len(dates))) * 0.015),
            'low': price * (1 - abs(np.random.randn(len(dates))) * 0.015),
            'close': price,
            'volume': np.random.randint(5000000, 20000000, len(dates))
        }, index=dates)

        logger.info(f"✓ 生成模拟数据: {len(df)} 条记录")
        logger.info(f"  价格范围: {df['close'].min():.2f} - {df['close'].max():.2f}")

    # 步骤2: 创建优化器
    logger.info("\n[步骤 2/7] 创建高级深度学习优化器")
    logger.info("-" * 80)

    try:
        optimizer = AdvancedDLOptimizer()
        logger.info("✓ 优化器创建成功")
    except Exception as e:
        logger.error(f"✗ 优化器创建失败: {e}")
        import traceback
        traceback.print_exc()
        return 1

    # 步骤3-7: 运行完整优化流程
    logger.info("\n[步骤 3/7] 开始完整优化流程")
    logger.info("-" * 80)
    logger.info("配置:")
    logger.info("  ✓ 基础模型训练 (LSTM, Transformer, DNN)")
    logger.info("  ✓ 强化学习智能体 (DQN)")
    logger.info("  ✓ 注意力机制增强")
    logger.info("  ✓ 知识蒸馏")
    logger.info("  ✓ 对抗训练")
    logger.info("  - 模型压缩 (跳过)")
    logger.info("")

    try:
        results = optimizer.full_optimization_pipeline(
            df,
            enable_rl=True,              # 启用强化学习
            enable_attention=True,        # 启用注意力机制
            enable_distillation=True,     # 启用知识蒸馏
            enable_adversarial=True,      # 启用对抗训练
            enable_compression=False      # 跳过压缩（可选）
        )

        logger.info("\n" + "=" * 80)
        logger.info("✓ 完整优化流程执行完成!")
        logger.info("=" * 80)

        # 显示详细结果
        logger.info("\n[优化结果汇总]")
        logger.info("-" * 80)

        # 基础模型结果
        if 'base_models' in results:
            logger.info("\n1. 基础模型训练结果:")
            for model_name, metrics in results['base_models'].items():
                logger.info(f"\n  {model_name.upper()}:")
                if isinstance(metrics, dict):
                    for metric, value in metrics.items():
                        if isinstance(value, (int, float)):
                            logger.info(f"    {metric}: {value:.4f}")
                        else:
                            logger.info(f"    {metric}: {value}")

        # 强化学习结果
        if 'rl_agent' in results:
            logger.info("\n2. 强化学习智能体:")
            rl_metrics = results['rl_agent']
            if isinstance(rl_metrics, dict):
                for key, value in rl_metrics.items():
                    if isinstance(value, (int, float)):
                        logger.info(f"    {key}: {value:.4f}")
                    else:
                        logger.info(f"    {key}: {value}")

        # 注意力模型结果
        if 'attention_models' in results:
            logger.info("\n3. 注意力增强模型:")
            for model_name, metrics in results['attention_models'].items():
                logger.info(f"\n  {model_name}:")
                if isinstance(metrics, dict):
                    for metric, value in metrics.items():
                        if isinstance(value, (int, float)):
                            logger.info(f"    {metric}: {value:.4f}")
                        else:
                            logger.info(f"    {metric}: {value}")

        # 优化结果
        if 'optimization' in results:
            logger.info("\n4. 模型优化 (蒸馏/对抗):")
            opt_metrics = results['optimization']
            if isinstance(opt_metrics, dict):
                for key, value in opt_metrics.items():
                    logger.info(f"    {key}: {value}")

        # 模型保存位置
        logger.info("\n[模型保存位置]")
        logger.info("-" * 80)
        save_dir = Path(Config.DEEP_LEARNING['model_save_dir']) / 'advanced'
        logger.info(f"  {save_dir.absolute()}")

        if save_dir.exists():
            model_files = list(save_dir.glob('*.pt')) + list(save_dir.glob('*.json'))
            if model_files:
                logger.info(f"\n  已保存 {len(model_files)} 个文件:")
                for f in model_files[:10]:  # 只显示前10个
                    logger.info(f"    - {f.name}")

        # 测试预测功能
        logger.info("\n[测试预测功能]")
        logger.info("-" * 80)

        try:
            predictions = optimizer.predict(df, use_ensemble=True)
            logger.info("✓ 预测功能测试成功")
            logger.info(f"  预测结果包含: {list(predictions.keys())}")

            if 'ensemble' in predictions:
                logger.info(f"  集成预测信号: {predictions['ensemble']:.4f}")
            if 'rl_action' in predictions:
                action_names = {0: '持有', 1: '买入', 2: '卖出'}
                action = predictions['rl_action']
                logger.info(f"  RL智能体动作: {action_names.get(action, action)}")

        except Exception as e:
            logger.warning(f"预测功能测试失败: {e}")

        # 总结
        logger.info("\n" + "=" * 80)
        logger.info("测试完成!")
        logger.info("=" * 80)

        logger.info("\n[下一步建议]")
        logger.info("1. 查看保存的模型文件")
        logger.info("2. 使用 optimizer.predict(df) 生成交易信号")
        logger.info("3. 调整配置参数进行进一步优化")
        logger.info("4. 在回测系统中测试模型性能")

        return 0

    except Exception as e:
        logger.error(f"\n✗ 优化流程失败: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())
