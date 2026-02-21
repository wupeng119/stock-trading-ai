"""
Day 11-12: 回测系统运行脚本
一键运行回测并生成报告
"""

import sys
sys.path.append('C:\\Users\\55155\\quant_trading_pdf')

from src.backtest.backtest_engine import run_backtest
from src.backtest.visualizer import BacktestVisualizer
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """主函数"""
    print("=" * 80)
    print("🚀 AI量化交易系统 - 回测模块")
    print("=" * 80)
    print()

    # 配置
    model_path = 'checkpoints/best_model.pth'
    data_path = 'C:/Users/55155/quant_trading_pdf/data/fast_cache/60分钟_2023_2024.parquet'
    output_dir = 'backtest_results'

    print("配置信息:")
    print(f"  模型路径: {model_path}")
    print(f"  数据路径: {data_path}")
    print(f"  输出目录: {output_dir}")
    print()

    # 步骤1: 运行回测
    print("=" * 80)
    print("步骤1: 运行回测")
    print("=" * 80)

    try:
        results, metrics, output_path = run_backtest(
            model_path=model_path,
            data_path=data_path,
            output_dir=output_dir
        )

        print("\n✅ 回测完成!")
        print(f"结果保存在: {output_path}")

    except FileNotFoundError as e:
        print(f"\n❌ 错误: {e}")
        print("\n提示:")
        print("  1. 请确保模型已训练完成")
        print("  2. 检查模型文件路径: checkpoints/best_model.pth")
        print("  3. 检查数据文件路径")
        return

    except Exception as e:
        print(f"\n❌ 回测失败: {e}")
        import traceback
        traceback.print_exc()
        return

    # 步骤2: 生成可视化报告
    print("\n" + "=" * 80)
    print("步骤2: 生成可视化报告")
    print("=" * 80)

    try:
        visualizer = BacktestVisualizer(output_dir)
        visualizer.generate_report(f'{output_dir}/charts')

        print("\n✅ 可视化报告生成完成!")

    except Exception as e:
        print(f"\n⚠️ 可视化失败: {e}")
        print("回测结果已保存，但图表生成失败")

    # 步骤3: 打印摘要
    print("\n" + "=" * 80)
    print("📊 回测结果摘要")
    print("=" * 80)
    print(f"\n💰 收益指标:")
    print(f"  总收益率: {metrics['total_return']:.2f}%")
    print(f"  夏普比率: {metrics['sharpe_ratio']:.2f}")
    print(f"  最大回撤: {metrics['max_drawdown']:.2f}%")

    print(f"\n📈 交易统计:")
    print(f"  交易次数: {metrics['num_trades']}")
    print(f"  胜率: {metrics['win_rate']:.2f}%")
    print(f"  平均每笔收益: {metrics['avg_return_per_trade']:.2f}%")

    print(f"\n📁 输出文件:")
    print(f"  交易记录: {output_dir}/trades_*.csv")
    print(f"  资金曲线: {output_dir}/equity_curve_*.csv")
    print(f"  性能指标: {output_dir}/metrics_*.json")
    print(f"  可视化图表: {output_dir}/charts/")

    print("\n" + "=" * 80)
    print("✅ 回测系统运行完成!")
    print("=" * 80)


if __name__ == '__main__':
    main()
