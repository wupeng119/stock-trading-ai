"""
可视化图表生成
生成资金曲线、收益分布等图表
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import os
os.chdir(r"C:\Users\55155\quant_trading_pdf")

import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
import json

# 尝试导入matplotlib
try:
    import matplotlib.pyplot as plt
    import matplotlib
    matplotlib.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial']
    matplotlib.rcParams['axes.unicode_minus'] = False
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False
    print("matplotlib未安装，将生成文本报告")


def plot_equity_curve():
    """绘制资金曲线"""
    equity_path = Path('backtest_results/paper_trading_equity.csv')
    if not equity_path.exists():
        print("资金曲线数据不存在")
        return

    df = pd.read_csv(equity_path)

    if not HAS_MATPLOTLIB:
        print("\n资金曲线数据:")
        print(f"  起始: {df['total'].iloc[0]:,.0f}")
        print(f"  最高: {df['total'].max():,.0f}")
        print(f"  最低: {df['total'].min():,.0f}")
        print(f"  最终: {df['total'].iloc[-1]:,.0f}")
        return

    fig, axes = plt.subplots(2, 1, figsize=(12, 8))

    # 资金曲线
    ax1 = axes[0]
    ax1.plot(df['total'], label='总资产', linewidth=1.5, color='blue')
    ax1.axhline(y=100000, color='red', linestyle='--', label='初始资金', alpha=0.7)
    ax1.fill_between(range(len(df)), 100000, df['total'], alpha=0.3,
                     where=df['total'] >= 100000, color='green')
    ax1.fill_between(range(len(df)), 100000, df['total'], alpha=0.3,
                     where=df['total'] < 100000, color='red')
    ax1.set_title('资金曲线', fontsize=14, fontweight='bold')
    ax1.set_ylabel('资金 (元)')
    ax1.legend(loc='upper left')
    ax1.grid(True, alpha=0.3)

    # 回撤曲线
    ax2 = axes[1]
    cummax = df['total'].cummax()
    drawdown = (df['total'] - cummax) / cummax * 100
    ax2.fill_between(range(len(df)), drawdown, 0, color='red', alpha=0.5)
    ax2.plot(drawdown, color='darkred', linewidth=1)
    ax2.set_title('回撤曲线', fontsize=14, fontweight='bold')
    ax2.set_ylabel('回撤 (%)')
    ax2.set_xlabel('交易周期')
    ax2.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig('backtest_results/equity_curve.png', dpi=150, bbox_inches='tight')
    plt.close()
    print("资金曲线图已保存: backtest_results/equity_curve.png")


def plot_trade_analysis():
    """绘制交易分析图"""
    trades_path = Path('backtest_results/paper_trading_trades.csv')
    if not trades_path.exists():
        print("交易记录不存在")
        return

    df = pd.read_csv(trades_path)
    sells = df[df['action'] == 'SELL'].copy()

    if len(sells) == 0:
        print("没有卖出记录")
        return

    if not HAS_MATPLOTLIB:
        print("\n交易分析:")
        print(f"  总交易: {len(sells)}")
        print(f"  盈利: {len(sells[sells['pnl_pct'] > 0])}")
        print(f"  亏损: {len(sells[sells['pnl_pct'] <= 0])}")
        print(f"  平均收益: {sells['pnl_pct'].mean():.2f}%")
        return

    fig, axes = plt.subplots(2, 2, figsize=(14, 10))

    # 1. 收益分布直方图
    ax1 = axes[0, 0]
    pnls = sells['pnl_pct'].dropna()
    ax1.hist(pnls, bins=30, color='steelblue', edgecolor='white', alpha=0.7)
    ax1.axvline(x=0, color='red', linestyle='--', linewidth=2)
    ax1.axvline(x=pnls.mean(), color='green', linestyle='-', linewidth=2, label=f'均值: {pnls.mean():.2f}%')
    ax1.set_title('收益分布', fontsize=12, fontweight='bold')
    ax1.set_xlabel('收益率 (%)')
    ax1.set_ylabel('频次')
    ax1.legend()
    ax1.grid(True, alpha=0.3)

    # 2. 出场原因饼图
    ax2 = axes[0, 1]
    if 'reason' in sells.columns:
        reason_counts = sells['reason'].value_counts()
        colors = ['#2ecc71', '#3498db', '#e74c3c', '#f39c12', '#9b59b6']
        ax2.pie(reason_counts.values, labels=reason_counts.index, autopct='%1.1f%%',
                colors=colors[:len(reason_counts)], startangle=90)
        ax2.set_title('出场原因分布', fontsize=12, fontweight='bold')

    # 3. 累计收益曲线
    ax3 = axes[1, 0]
    cumulative_pnl = pnls.cumsum()
    ax3.plot(cumulative_pnl.values, color='blue', linewidth=1.5)
    ax3.fill_between(range(len(cumulative_pnl)), 0, cumulative_pnl.values,
                     where=cumulative_pnl.values >= 0, color='green', alpha=0.3)
    ax3.fill_between(range(len(cumulative_pnl)), 0, cumulative_pnl.values,
                     where=cumulative_pnl.values < 0, color='red', alpha=0.3)
    ax3.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
    ax3.set_title('累计收益', fontsize=12, fontweight='bold')
    ax3.set_xlabel('交易序号')
    ax3.set_ylabel('累计收益率 (%)')
    ax3.grid(True, alpha=0.3)

    # 4. 胜率统计
    ax4 = axes[1, 1]
    wins = len(pnls[pnls > 0])
    losses = len(pnls[pnls <= 0])
    ax4.bar(['盈利', '亏损'], [wins, losses], color=['green', 'red'], alpha=0.7)
    ax4.set_title(f'胜率统计 (胜率: {wins/(wins+losses)*100:.1f}%)', fontsize=12, fontweight='bold')
    ax4.set_ylabel('交易次数')

    for i, v in enumerate([wins, losses]):
        ax4.text(i, v + 1, str(v), ha='center', fontweight='bold')

    plt.tight_layout()
    plt.savefig('backtest_results/trade_analysis.png', dpi=150, bbox_inches='tight')
    plt.close()
    print("交易分析图已保存: backtest_results/trade_analysis.png")


def plot_optimization_heatmap():
    """绘制参数优化热力图"""
    opt_path = Path('backtest_results/optimization_results.csv')
    if not opt_path.exists():
        print("优化结果不存在")
        return

    df = pd.read_csv(opt_path)

    if not HAS_MATPLOTLIB:
        print("\n参数优化结果:")
        best = df.loc[df['total_return'].idxmax()]
        print(f"  最优买入阈值: {best['buy_threshold']:.2f}")
        print(f"  最优卖出阈值: {best['sell_threshold']:.2f}")
        print(f"  最高收益率: {best['total_return']:.1f}%")
        return

    # 创建透视表
    pivot_return = df.pivot_table(values='total_return', index='buy_threshold',
                                   columns='sell_threshold', aggfunc='mean')
    pivot_winrate = df.pivot_table(values='win_rate', index='buy_threshold',
                                    columns='sell_threshold', aggfunc='mean')

    fig, axes = plt.subplots(1, 2, figsize=(14, 5))

    # 收益率热力图
    ax1 = axes[0]
    im1 = ax1.imshow(pivot_return.values, cmap='RdYlGn', aspect='auto')
    ax1.set_xticks(range(len(pivot_return.columns)))
    ax1.set_yticks(range(len(pivot_return.index)))
    ax1.set_xticklabels([f'{x:.2f}' for x in pivot_return.columns])
    ax1.set_yticklabels([f'{x:.2f}' for x in pivot_return.index])
    ax1.set_xlabel('卖出阈值')
    ax1.set_ylabel('买入阈值')
    ax1.set_title('收益率热力图 (%)', fontsize=12, fontweight='bold')
    plt.colorbar(im1, ax=ax1)

    # 胜率热力图
    ax2 = axes[1]
    im2 = ax2.imshow(pivot_winrate.values, cmap='RdYlGn', aspect='auto')
    ax2.set_xticks(range(len(pivot_winrate.columns)))
    ax2.set_yticks(range(len(pivot_winrate.index)))
    ax2.set_xticklabels([f'{x:.2f}' for x in pivot_winrate.columns])
    ax2.set_yticklabels([f'{x:.2f}' for x in pivot_winrate.index])
    ax2.set_xlabel('卖出阈值')
    ax2.set_ylabel('买入阈值')
    ax2.set_title('胜率热力图 (%)', fontsize=12, fontweight='bold')
    plt.colorbar(im2, ax=ax2)

    plt.tight_layout()
    plt.savefig('backtest_results/optimization_heatmap.png', dpi=150, bbox_inches='tight')
    plt.close()
    print("参数优化热力图已保存: backtest_results/optimization_heatmap.png")


def main():
    print("=" * 80)
    print("生成可视化图表")
    print("=" * 80)

    plot_equity_curve()
    plot_trade_analysis()
    plot_optimization_heatmap()

    print("\n" + "=" * 80)
    print("图表生成完成")
    print("=" * 80)


if __name__ == '__main__':
    main()
