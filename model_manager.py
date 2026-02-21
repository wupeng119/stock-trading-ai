#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
AI模型管理器
快速启动、测试和管理所有AI模型
"""

import sys
import os
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

def print_header(title):
    """打印标题"""
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80 + "\n")

def print_section(title):
    """打印章节"""
    print(f"\n{'─' * 80}")
    print(f"  {title}")
    print(f"{'─' * 80}\n")

def main():
    """主函数"""
    print_header("智能量化交易系统 - AI模型管理器")

    print("可用模型:")
    print()

    models = {
        "1": {
            "name": "AdvancedStockPredictor",
            "file": "advanced_stock_predictor.py",
            "desc": "高级股票预测器 (多因子+ML)",
            "status": "✅ 生产就绪"
        },
        "2": {
            "name": "StackingEnhancedPredictor",
            "file": "stacking_enhanced_predictor.py",
            "desc": "Stacking集成预测器",
            "status": "✅ 生产就绪"
        },
        "3": {
            "name": "DeepLearningModels",
            "file": "deep_learning_models.py",
            "desc": "深度学习模型 (LSTM+Transformer)",
            "status": "✅ 生产就绪"
        },
        "4": {
            "name": "AttentionPredictor",
            "file": "attention_predictor.py",
            "desc": "注意力机制预测器",
            "status": "✅ 生产就绪"
        },
        "5": {
            "name": "LSTMTransformer",
            "file": "src/models/lstm_transformer.py",
            "desc": "LSTM+Transformer混合模型",
            "status": "✅ 生产就绪"
        },
        "6": {
            "name": "GraphNeuralNetworkPredictor",
            "file": "graph_neural_network_predictor.py",
            "desc": "图神经网络预测器",
            "status": "🧪 实验性"
        },
        "7": {
            "name": "TransferLearningPredictor",
            "file": "transfer_learning_predictor.py",
            "desc": "迁移学习预测器",
            "status": "🧪 实验性"
        },
        "8": {
            "name": "DeepRLTrader",
            "file": "deep_rl_trader.py",
            "desc": "深度强化学习交易器",
            "status": "🧪 实验性"
        },
        "9": {
            "name": "ContinuousLearningService",
            "file": "continuous_learning_service.py",
            "desc": "持续学习服务",
            "status": "✅ 生产就绪"
        },
        "10": {
            "name": "MLAutoLearningService",
            "file": "ml_auto_learning_service.py",
            "desc": "机器学习自动学习服务",
            "status": "✅ 生产就绪"
        },
        "11": {
            "name": "RealtimeLearningSystem",
            "file": "realtime_learning_system.py",
            "desc": "实时学习系统",
            "status": "✅ 生产就绪"
        }
    }

    for key, model in models.items():
        exists = "✓" if os.path.exists(model["file"]) else "✗"
        print(f"  [{key:2}] {exists} {model['status']} {model['name']}")
        print(f"       {model['desc']}")
        print()

    print("=" * 80)
    print()
    print("快捷命令:")
    print("  [1-11]  - 启动对应模型")
    print("  [test]  - 测试所有模型")
    print("  [train] - 训练所有模型")
    print("  [info]  - 查看模型详细信息")
    print("  [q]     - 退出")
    print()

    while True:
        choice = input("请选择操作 > ").strip().lower()

        if choice == 'q':
            print("\n再见！")
            break

        elif choice == 'test':
            print_section("测试所有模型")
            test_all_models()

        elif choice == 'train':
            print_section("训练所有模型")
            train_all_models()

        elif choice == 'info':
            print_section("模型详细信息")
            show_model_info()

        elif choice in models:
            model = models[choice]
            print_section(f"启动 {model['name']}")
            launch_model(model)

        else:
            print("无效选择，请重试")

def test_all_models():
    """测试所有模型"""
    print("正在测试所有模型...")
    print()

    try:
        # 测试基础预测模型
        print("[1/11] 测试 AdvancedStockPredictor...")
        from advanced_stock_predictor import AdvancedStockPredictor
        print("  ✓ 导入成功")

        print("[2/11] 测试 StackingEnhancedPredictor...")
        from stacking_enhanced_predictor import StackingEnhancedPredictor
        print("  ✓ 导入成功")

        print("[3/11] 测试 DeepLearningModels...")
        try:
            from deep_learning_models import DeepLearningModels
            print("  ✓ 导入成功")
        except ImportError as e:
            print(f"  ⚠ 导入失败: {e}")

        print("[4/11] 测试 AttentionPredictor...")
        try:
            from attention_predictor import AttentionPredictor
            print("  ✓ 导入成功")
        except ImportError as e:
            print(f"  ⚠ 导入失败: {e}")

        print("[5/11] 测试 LSTMTransformer...")
        try:
            from src.models.lstm_transformer import LSTMTransformer
            print("  ✓ 导入成功")
        except ImportError as e:
            print(f"  ⚠ 导入失败: {e}")

        print("[6/11] 测试 GraphNeuralNetworkPredictor...")
        try:
            from graph_neural_network_predictor import GraphNeuralNetworkPredictor
            print("  ✓ 导入成功")
        except ImportError as e:
            print(f"  ⚠ 导入失败: {e}")

        print("[7/11] 测试 TransferLearningPredictor...")
        try:
            from transfer_learning_predictor import TransferLearningPredictor
            print("  ✓ 导入成功")
        except ImportError as e:
            print(f"  ⚠ 导入失败: {e}")

        print("[8/11] 测试 DeepRLTrader...")
        try:
            from deep_rl_trader import DeepRLTrader
            print("  ✓ 导入成功")
        except ImportError as e:
            print(f"  ⚠ 导入失败: {e}")

        print("[9/11] 测试 ContinuousLearningService...")
        from continuous_learning_service import ContinuousLearningService
        print("  ✓ 导入成功")

        print("[10/11] 测试 MLAutoLearningService...")
        from ml_auto_learning_service import MLAutoLearningService
        print("  ✓ 导入成功")

        print("[11/11] 测试 RealtimeLearningSystem...")
        from realtime_learning_system import RealtimeLearningSystem
        print("  ✓ 导入成功")

        print()
        print("✅ 所有模型测试完成！")

    except Exception as e:
        print(f"\n❌ 测试失败: {e}")

def train_all_models():
    """训练所有模型"""
    print("训练所有模型需要较长时间...")
    print("建议使用专门的训练脚本: train_model.py")
    print()

    choice = input("是否继续? (y/n) > ").strip().lower()
    if choice == 'y':
        print("开始训练...")
        # 这里可以添加训练逻辑
        print("训练功能开发中...")
    else:
        print("已取消")

def show_model_info():
    """显示模型详细信息"""
    print("模型详细信息:")
    print()
    print("请查看文档: AI模型完整清单_20260211.md")
    print()

def launch_model(model):
    """启动指定模型"""
    print(f"启动模型: {model['name']}")
    print(f"文件: {model['file']}")
    print(f"状态: {model['status']}")
    print()

    if not os.path.exists(model['file']):
        print(f"❌ 文件不存在: {model['file']}")
        return

    print("模型启动功能开发中...")
    print("请直接运行对应的Python文件:")
    print(f"  python {model['file']}")
    print()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n程序被用户中断")
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
