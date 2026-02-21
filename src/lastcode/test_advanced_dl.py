"""
高级深度学习功能测试脚本

测试内容:
1. 强化学习智能体
2. 高级注意力机制
3. 知识蒸馏
4. 对抗训练
5. 完整优化流程
"""

import sys
import pandas as pd
import numpy as np
from pathlib import Path

from config import Config
from utils import logger
from data_get import DataFetcher


def test_rl_agent():
    """测试强化学习智能体"""
    logger.info("\n" + "=" * 60)
    logger.info("测试 1: 强化学习智能体")
    logger.info("=" * 60)

    try:
        from rl_agent import RLTradingAgent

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

        # 训练 RL 智能体
        agent = RLTradingAgent(state_dim=10, action_dim=3)
        metrics = agent.train(df, episodes=20)

        logger.info(f"✓ RL 智能体训练完成")
        logger.info(f"  最终收益率: {metrics.get('final_return', 0):.2%}")
        logger.info(f"  平均奖励: {metrics.get('avg_reward', 0):.4f}")

        return True

    except Exception as e:
        logger.error(f"✗ RL 智能体测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_attention_mechanisms():
    """测试高级注意力机制"""
    logger.info("\n" + "=" * 60)
    logger.info("测试 2: 高级注意力机制")
    logger.info("=" * 60)

    try:
        import torch
        from advanced_attention import (
            MultiHeadSelfAttention,
            TemporalAttention,
            ChannelAttention,
            AttentionEnhancedLSTM
        )

        batch_size, seq_len, d_model = 4, 30, 64

        # 测试多头自注意力
        mha = MultiHeadSelfAttention(d_model, num_heads=8)
        x = torch.randn(batch_size, seq_len, d_model)
        out, attn = mha(x)
        assert out.shape == (batch_size, seq_len, d_model)
        logger.info("✓ 多头自注意力测试通过")

        # 测试时间注意力
        temporal_attn = TemporalAttention(d_model)
        out, weights = temporal_attn(x)
        assert out.shape == (batch_size, d_model)
        logger.info("✓ 时间注意力测试通过")

        # 测试通道注意力
        channel_attn = ChannelAttention(d_model)
        out, weights = channel_attn(x)
        assert out.shape == (batch_size, seq_len, d_model)
        logger.info("✓ 通道注意力测试通过")

        # 测试注意力增强 LSTM
        attn_lstm = AttentionEnhancedLSTM(
            input_size=20, hidden_size=64, num_layers=2, num_classes=2
        )
        x = torch.randn(batch_size, seq_len, 20)
        out = attn_lstm(x)
        assert out.shape == (batch_size, 2)
        logger.info("✓ 注意力增强 LSTM 测试通过")

        return True

    except Exception as e:
        logger.error(f"✗ 注意力机制测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_model_optimization():
    """测试模型优化技术"""
    logger.info("\n" + "=" * 60)
    logger.info("测试 3: 模型优化 (蒸馏/对抗)")
    logger.info("=" * 60)

    try:
        import torch
        import torch.nn as nn
        from model_optimization import KnowledgeDistillation, AdversarialTraining

        # 创建简单的教师和学生模型
        class SimpleModel(nn.Module):
            def __init__(self, input_size, hidden_size, num_classes):
                super().__init__()
                self.fc = nn.Sequential(
                    nn.Linear(input_size, hidden_size),
                    nn.ReLU(),
                    nn.Linear(hidden_size, num_classes)
                )

            def forward(self, x):
                return self.fc(x)

        teacher = SimpleModel(20, 128, 2)
        student = SimpleModel(20, 64, 2)

        # 测试知识蒸馏
        kd = KnowledgeDistillation(teacher, student, temperature=3.0, alpha=0.7)
        logger.info("✓ 知识蒸馏初始化成功")

        # 测试对抗训练
        adv_trainer = AdversarialTraining(student, epsilon=0.01, attack_type='fgsm')
        logger.info("✓ 对抗训练初始化成功")

        return True

    except Exception as e:
        logger.error(f"✗ 模型优化测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_full_pipeline():
    """测试完整优化流程"""
    logger.info("\n" + "=" * 60)
    logger.info("测试 4: 完整优化流程")
    logger.info("=" * 60)

    try:
        from advanced_optimizer import AdvancedDLOptimizer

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

        # 运行完整优化流程 (快速模式)
        optimizer = AdvancedDLOptimizer()
        results = optimizer.full_optimization_pipeline(
            df,
            enable_rl=False,  # 跳过 RL 以加快测试
            enable_attention=True,
            enable_distillation=False,
            enable_adversarial=False,
            enable_compression=False
        )

        logger.info("✓ 完整优化流程测试通过")
        logger.info(f"  结果: {list(results.keys())}")

        return True

    except Exception as e:
        logger.error(f"✗ 完整流程测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """主测试函数"""
    logger.info("开始高级深度学习功能测试")
    logger.info(f"工作目录: {Path.cwd()}")

    results = {
        'RL智能体': test_rl_agent(),
        '注意力机制': test_attention_mechanisms(),
        '模型优化': test_model_optimization(),
        # '完整流程': test_full_pipeline(),  # 可选，耗时较长
    }

    # 汇总结果
    logger.info("\n" + "=" * 60)
    logger.info("测试结果汇总")
    logger.info("=" * 60)

    for name, passed in results.items():
        status = "✓ 通过" if passed else "✗ 失败"
        logger.info(f"{name}: {status}")

    total = len(results)
    passed = sum(results.values())
    logger.info(f"\n总计: {passed}/{total} 测试通过")

    if passed == total:
        logger.info("🎉 所有测试通过!")
        return 0
    else:
        logger.warning(f"⚠️  {total - passed} 个测试失败")
        return 1


if __name__ == '__main__':
    sys.exit(main())
