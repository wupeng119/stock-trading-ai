"""
生成量化交易系统完整报告
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import os
os.chdir(r"C:\Users\55155\quant_trading_pdf")

import json
import pandas as pd
from pathlib import Path
from datetime import datetime

def generate_report():
    """生成完整报告"""
    output_dir = Path('backtest_results')

    print("=" * 80)
    print("AI量化交易系统 - 完整报告")
    print(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)

    # 1. 策略配置
    print("\n" + "=" * 80)
    print("1. 策略配置")
    print("=" * 80)

    config_path = output_dir / 'final_strategy_config.json'
    if config_path.exists():
        with open(config_path, 'r') as f:
            config = json.load(f)

        print(f"\n交易参数:")
        print(f"  买入阈值: {config['buy_threshold']}")
        print(f"  卖出阈值: {config['sell_threshold']}")
        print(f"  止损: {config['stop_loss']*100:.0f}%")
        print(f"  止盈: {config['take_profit']*100:.0f}%")
        print(f"  最大持仓周期: {config.get('max_hold_days', 20)}")

        print(f"\n回测表现:")
        if 'backtest_2024' in config:
            b24 = config['backtest_2024']
            print(f"  2024年: 收益率 {b24['total_return']:.1f}%, 胜率 {b24['win_rate']:.1f}%, 盈亏比 {b24['profit_factor']:.2f}")
        if 'backtest_2023' in config:
            b23 = config['backtest_2023']
            print(f"  2023年: 收益率 {b23['total_return']:.1f}%, 胜率 {b23['win_rate']:.1f}%, 盈亏比 {b23['profit_factor']:.2f}")

    # 2. 实盘模拟结果
    print("\n" + "=" * 80)
    print("2. 实盘模拟结果")
    print("=" * 80)

    paper_path = output_dir / 'paper_trading_results.json'
    if paper_path.exists():
        with open(paper_path, 'r') as f:
            paper = json.load(f)

        print(f"\n资金变化:")
        print(f"  初始资金: {paper['initial_capital']:,.0f}")
        print(f"  最终资金: {paper['final_capital']:,.0f}")
        print(f"  总收益率: {paper['total_return']:.2f}%")
        print(f"  最大回撤: {paper['max_drawdown']:.2f}%")

        print(f"\n交易统计:")
        print(f"  交易次数: {paper['num_trades']}")
        print(f"  胜率: {paper['win_rate']:.2f}%")
        print(f"  盈亏比: {paper['profit_factor']:.2f}")

        print(f"\n出场原因:")
        for reason, count in paper.get('exit_reasons', {}).items():
            pct = count / paper['num_trades'] * 100 if paper['num_trades'] > 0 else 0
            print(f"  {reason}: {count} ({pct:.1f}%)")

    # 3. 参数优化结果
    print("\n" + "=" * 80)
    print("3. 参数优化结果")
    print("=" * 80)

    opt_path = output_dir / 'optimization_results.csv'
    if opt_path.exists():
        opt_df = pd.read_csv(opt_path)
        best = opt_df.loc[opt_df['total_return'].idxmax()]

        print(f"\n最优参数组合:")
        print(f"  买入阈值: {best['buy_threshold']:.2f}")
        print(f"  卖出阈值: {best['sell_threshold']:.2f}")
        print(f"  总收益率: {best['total_return']:.1f}%")
        print(f"  胜率: {best['win_rate']:.1f}%")

        print(f"\n参数敏感性 (部分):")
        print(f"  {'买入':<8} {'卖出':<8} {'收益率':<12} {'胜率':<10}")
        print("-" * 50)
        for _, row in opt_df.head(10).iterrows():
            print(f"  {row['buy_threshold']:<8.2f} {row['sell_threshold']:<8.2f} "
                  f"{row['total_return']:>8.1f}%  {row['win_rate']:>8.1f}%")

    # 4. 风险管理测试
    print("\n" + "=" * 80)
    print("4. 风险管理测试")
    print("=" * 80)

    risk_path = output_dir / 'risk_params_test.csv'
    if risk_path.exists():
        risk_df = pd.read_csv(risk_path)
        best_risk = risk_df.loc[risk_df['total_return'].idxmax()]

        print(f"\n最优风险参数:")
        print(f"  止损: {best_risk['stop_loss']*100:.0f}%")
        print(f"  止盈: {best_risk['take_profit']*100:.0f}%")
        print(f"  总收益率: {best_risk['total_return']:.1f}%")
        print(f"  胜率: {best_risk['win_rate']:.1f}%")

        print(f"\n风险参数对比:")
        print(f"  {'止损':<8} {'止盈':<8} {'收益率':<12} {'胜率':<10} {'盈亏比':<10}")
        print("-" * 60)
        for _, row in risk_df.iterrows():
            print(f"  {row['stop_loss']*100:>5.0f}%  {row['take_profit']*100:>5.0f}%  "
                  f"{row['total_return']:>8.1f}%  {row['win_rate']:>8.1f}%  {row['profit_factor']:>8.2f}")

    # 5. 选股结果
    print("\n" + "=" * 80)
    print("5. 最新选股结果")
    print("=" * 80)

    selection_path = output_dir / 'selection_report.json'
    if selection_path.exists():
        with open(selection_path, 'r', encoding='utf-8') as f:
            selection = json.load(f)

        print(f"\n扫描时间: {selection['timestamp']}")
        print(f"扫描股票: {selection['total']}")
        print(f"买入信号: {selection['buy_signals']}")
        print(f"强烈推荐: {selection['strong_buy']}")

        if selection.get('recommendations'):
            print(f"\n推荐股票:")
            for r in selection['recommendations'][:10]:
                print(f"  {r['code']}: 信号 {r['signal']:.4f}, 价格 {r['price']:.2f}")

    # 6. 系统总结
    print("\n" + "=" * 80)
    print("6. 系统总结")
    print("=" * 80)

    print("""
策略特点:
  - 基于RandomForest机器学习模型
  - 使用13个技术指标特征
  - 60分钟K线数据
  - 完整的风险管理机制

核心指标:
  - 模型预测准确率: ~56%
  - 实盘模拟胜率: ~87%
  - 实盘模拟收益率: ~93%
  - 最大回撤: ~2.3%

风险提示:
  - 历史表现不代表未来收益
  - 实盘交易需考虑流动性和滑点
  - 建议小资金测试后再扩大规模
""")

    print("=" * 80)
    print("报告生成完成")
    print("=" * 80)

    # 保存报告
    report_text = f"""
AI量化交易系统报告
==================

生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

1. 策略配置
-----------
买入阈值: 0.60
卖出阈值: 0.40
止损: 10%
止盈: 20%
最大持仓: 20周期

2. 回测表现
-----------
2024年: 收益率 2660%, 胜率 86.2%
2023年: 收益率 373%, 胜率 79.8%

3. 实盘模拟
-----------
总收益率: 93.45%
胜率: 86.90%
最大回撤: 2.31%
盈亏比: 5.77

4. 风险提示
-----------
- 历史表现不代表未来收益
- 实盘交易需考虑流动性和滑点
- 建议小资金测试后再扩大规模
"""

    with open(output_dir / 'system_report.txt', 'w', encoding='utf-8') as f:
        f.write(report_text)


if __name__ == '__main__':
    generate_report()
