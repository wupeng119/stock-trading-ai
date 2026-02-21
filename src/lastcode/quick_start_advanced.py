"""
高级深度学习优化 - 快速入门示例

演示如何使用新增的高级功能:
1. 强化学习智能体
2. 注意力机制
3. 完整优化流程
"""

import pandas as pd
import numpy as np
from pathlib import Path

from config import Config
from utils import logger
from data_get import DataFetcher
from advanced_optimizer import AdvancedDLOptimizer


def example_1_rl_agent():
    """示例1: 使用强化学习智能体进行交易"""
    logger.info("\n" + "=" * 60)
    logger.info("示例 1: 强化学习智能体交易")
    logger.info("=" * 60)

    from rl_agent import RLTradingAgent

    # 获取数据
    fetcher = DataFetcher()
    df = fetcher.get_data(Config.SYMBOL, Config.START_DATE, Config.END_DATE)

    if df is None or len(df) < 100:
        logger.warning("数据不足，使用模拟数据")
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

    # 创建并训练 RL 智能体
    agent = RLTradingAgent(
        state_dim=10,
        action_dim=3,
        hidden_dim=128,
        use_dueling=True
    )

    logger.info("开始训练 RL 智能体 (50 轮)...")
    metrics = agent.train(df, episodes=50)

    logger.info(f"\n训练完成!")
    logger.info(f"  最终收益率: {metrics.get('final_return', 0):.2%}")
    logger.info(f"  平均奖励: {metrics.get('avg_reward', 0):.4f}")
    logger.info(f"  最终 Epsilon: {metrics.get('final_epsilon', 0):.4f}")

    # 保存模型
    save_path = Path(Config.DEEP_LEARNING['model_save_dir']) / 'rl_agent_example.pt'
    agent.save(save_path)
    logger.info(f"\n模型已保存到: {save_path}")


def example_2_attention_models():
    """示例2: 使用注意力增强模型"""
    logger.info("\n" + "=" * 60)
    logger.info("示例 2: 注意力增强模型")
    logger.info("=" * 60)

    import torch
    from advanced_attention import AttentionEnhancedLSTM, HybridAttentionModel

    # 模拟数据
    batch_size, seq_len, input_size = 32, 30, 20
    x = torch.randn(batch_size, seq_len, input_size)

    # 1. 注意力增强 LSTM
    logger.info("\n1. 注意力增强 LSTM")
    model1 = AttentionEnhancedLSTM(
        input_size=input_size,
        hidden_size=128,
        num_layers=2,
        num_classes=2
    )
    output1 = model1(x)
    logger.info(f"   输入形状: {x.shape}")
    logger.info(f"   输出形状: {output1.shape}")
    logger.info(f"   参数数量: {sum(p.numel() for p in model1.parameters()):,}")

    # 2. 混合注意力模型
    logger.info("\n2. 混合注意力模型")
    model2 = HybridAttentionModel(
        input_size=input_size,
        hidden_size=128,
        num_classes=2
    )
    output2 = model2(x)
    logger.info(f"   输入形状: {x.shape}")
    logger.info(f"   输出形状: {output2.shape}")
    logger.info(f"   参数数量: {sum(p.numel() for p in model2.parameters()):,}")


def example_3_full_optimization():
    """示例3: 完整优化流程"""
    logger.info("\n" + "=" * 60)
    logger.info("示例 3: 完整深度学习优化流程")
    logger.info("=" * 60)

    # 获取数据
    fetcher = DataFetcher()
    df = fetcher.get_data(Config.SYMBOL, Config.START_DATE, Config.END_DATE)

    if df is None or len(df) < 100:
        logger.warning("数据不足，使用模拟数据")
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

    # 创建优化器
    optimizer = AdvancedDLOptimizer()

    # 运行完整优化流程 (快速模式 - 仅启用注意力)
    logger.info("\n运行快速优化流程...")
    results = optimizer.full_optimization_pipeline(
        df,
        enable_rl=False,              # 跳过 RL (耗时)
        enable_attention=True,        # 启用注意力
        enable_distillation=False,    # 跳过蒸馏
        enable_adversarial=False,     # 跳过对抗训练
        enable_compression=False      # 跳过压缩
    )

    # 显示结果
    logger.info("\n优化结果:")
    for key, value in results.items():
        logger.info(f"  {key}: {value}")


def example_4_generate_signals():
    """示例4: 生成交易信号"""
    logger.info("\n" + "=" * 60)
    logger.info("示例 4: 生成交易信号")
    logger.info("=" * 60)

    # 获取数据
    fetcher = DataFetcher()
    df = fetcher.get_data(Config.SYMBOL, Config.START_DATE, Config.END_DATE)

    if df is None or len(df) < 100:
        logger.warning("数据不足，使用模拟数据")
        dates = pd.date_range('2023-01-01', '2023-12-31', freq='D')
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

    # 创建优化器并训练
    optimizer = AdvancedDLOptimizer()
    optimizer.base_manager.prepare_features(df)
    optimizer.base_manager.train()

    # 生成信号
    logger.info("\n生成交易信号...")
    signals = optimizer.generate_ensemble_signals(df)

    logger.info(f"\n信号统计:")
    logger.info(f"  总信号数: {len(signals)}")
    logger.info(f"  买入信号: {(signals == 1).sum()}")
    logger.info(f"  卖出信号: {(signals == 0).sum()}")

    # 显示最近10个信号
    logger.info(f"\n最近 10 个信号:")
    recent_dates = df['date'].iloc[-10:].values if 'date' in df.columns else range(len(signals)-10, len(signals))
    recent_signals = signals[-10:]
    for date, signal in zip(recent_dates, recent_signals):
        signal_name = "买入" if signal == 1 else "卖出"
        logger.info(f"  {date}: {signal_name}")


def main():
    """主函数 - 运行所有示例"""
    logger.info("=" * 60)
    logger.info("高级深度学习优化 - 快速入门示例")
    logger.info("=" * 60)

    # 选择要运行的示例
    examples = {
        '1': ('强化学习智能体', example_1_rl_agent),
        '2': ('注意力增强模型', example_2_attention_models),
        '3': ('完整优化流程', example_3_full_optimization),
        '4': ('生成交易信号', example_4_generate_signals),
    }

    logger.info("\n可用示例:")
    for key, (name, _) in examples.items():
        logger.info(f"  {key}. {name}")
    logger.info("  0. 运行所有示例")

    choice = input("\n请选择要运行的示例 (0-4): ").strip()

    if choice == '0':
        for name, func in examples.values():
            try:
                func()
            except Exception as e:
                logger.error(f"{name} 失败: {e}")
    elif choice in examples:
        name, func = examples[choice]
        func()
    else:
        # 默认运行示例2 (最快)
        logger.info("\n运行默认示例: 注意力增强模型")
        example_2_attention_models()


if __name__ == '__main__':
    main()
