"""
深度学习优化 - 简化启动脚本
"""

import sys
import pandas as pd
import numpy as np
from pathlib import Path

from config import Config
from utils import logger
from advanced_optimizer import AdvancedDLOptimizer


def generate_demo_data():
    """生成演示数据"""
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
    return df


def main():
    print("\n" + "=" * 60)
    print("深度学习优化 - 快速开始")
    print("=" * 60)

    # 生成数据
    print("\n[1/3] 准备数据...")
    df = generate_demo_data()
    print(f"[OK] 数据准备完成: {len(df)} 条记录")

    # 创建优化器
    print("\n[2/3] 创建优化器...")
    optimizer = AdvancedDLOptimizer()
    print("[OK] 优化器创建成功")

    # 训练基础模型
    print("\n[3/3] 训练模型...")
    print("正在训练 3 个基础模型 (LSTM, Transformer, LSTM+Attention)...")
    print("这可能需要 1-2 分钟...\n")

    optimizer.base_manager.prepare_features(df)
    results = optimizer.base_manager.train()

    # 显示结果
    print("\n" + "=" * 60)
    print("训练完成！")
    print("=" * 60)

    print("\n模型性能:")
    print("-" * 60)
    for model_name, metrics in results.items():
        print(f"\n{model_name.upper()}:")
        print(f"  准确率: {metrics['accuracy']:.2%}")
        print(f"  AUC:   {metrics['auc']:.4f}")
        print(f"  F1:    {metrics['f1']:.4f}")

    # 生成预测
    print("\n" + "-" * 60)
    print("生成交易信号...")
    pred_df = optimizer.base_manager.predict(df)
    signals = pred_df['dl_signal'].values

    print(f"\n信号统计:")
    print(f"  总信号数: {len(signals)}")
    buy_signals = (signals == 1).sum()
    sell_signals = (signals == -1).sum()
    hold_signals = (signals == 0).sum()
    print(f"  买入信号: {buy_signals} ({buy_signals/len(signals)*100:.1f}%)")
    print(f"  卖出信号: {sell_signals} ({sell_signals/len(signals)*100:.1f}%)")
    print(f"  持有信号: {hold_signals} ({hold_signals/len(signals)*100:.1f}%)")

    # 显示最近信号
    print(f"\n最近 10 个交易信号:")
    recent_dates = pred_df['date'].iloc[-10:].values if 'date' in pred_df.columns else range(len(signals)-10, len(signals))
    recent_signals = signals[-10:]
    for date, signal in zip(recent_dates, recent_signals):
        if signal == 1:
            signal_name = "[买入]"
        elif signal == -1:
            signal_name = "[卖出]"
        else:
            signal_name = "[持有]"
        date_str = str(date)[:10] if hasattr(date, '__str__') else str(date)
        print(f"  {date_str}: {signal_name}")

    # 保存位置
    save_dir = Path(Config.DEEP_LEARNING['model_save_dir'])
    print(f"\n模型已保存到: {save_dir}")

    print("\n" + "=" * 60)
    print("[OK] 全部完成！")
    print("=" * 60)

    print("\n下一步:")
    print("1. 查看模型文件: data/dl_models/")
    print("2. 运行完整优化: python quick_start_advanced.py")
    print("3. 查看文档: 使用说明.md")
    print("4. 运行测试: python test_advanced_dl.py")

    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\n用户中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
