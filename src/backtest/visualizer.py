"""
回测结果可视化模块
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from typing import Dict, List
import json

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei']
plt.rcParams['axes.unicode_minus'] = False

# 设置样式
sns.set_style('whitegrid')


class BacktestVisualizer:
    """回测结果可视化"""

    def __init__(self, results_dir: str):
        """
        初始化可视化器

        参数:
            results_dir: 回测结果目录
        """
        self.results_dir = Path(results_dir)

        # 加载数据
        self.trades = None
        self.equity_curve = None
        self.metrics = None

        self._load_results()

    def _load_results(self):
        """加载回测结果"""
        # 查找最新的结果文件
        trades_files = list(self.results_dir.glob('trades_*.csv'))
        equity_files = list(self.results_dir.glob('equity_curve_*.csv'))
        metrics_files = list(self.results_dir.glob('metrics_*.json'))

        if not trades_files or not equity_files or not metrics_files:
            raise FileNotFoundError(f"在 {self.results_dir} 中未找到回测结果文件")

        # 加载最新文件
        self.trades = pd.read_csv(sorted(trades_files)[-1])
        self.equity_curve = pd.read_csv(sorted(equity_files)[-1])
        self.equity_curve['date'] = pd.to_datetime(self.equity_curve['date'])

        with open(sorted(metrics_files)[-1], 'r') as f:
            self.metrics = json.load(f)

        print(f"✓ 加载回测结果:")
        print(f"  交易记录: {len(self.trades)}条")
        print(f"  资金曲线: {len(self.equity_curve)}个数据点")

    def plot_equity_curve(self, save_path: str = None):
        """绘制资金曲线"""
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10))

        # 资金曲线
        ax1.plot(self.equity_curve['date'], self.equity_curve['equity'],
                label='总权益', linewidth=2, color='#2E86AB')
        ax1.axhline(y=self.equity_curve['equity'].iloc[0],
                   color='gray', linestyle='--', alpha=0.5, label='初始资金')
        ax1.fill_between(self.equity_curve['date'],
                        self.equity_curve['equity'].iloc[0],
                        self.equity_curve['equity'],
                        alpha=0.3, color='#2E86AB')

        ax1.set_title('资金曲线', fontsize=16, fontweight='bold')
        ax1.set_xlabel('日期', fontsize=12)
        ax1.set_ylabel('权益 (元)', fontsize=12)
        ax1.legend(fontsize=10)
        ax1.grid(True, alpha=0.3)

        # 回撤曲线
        equity = self.equity_curve['equity']
        cummax = equity.cummax()
        drawdown = (equity - cummax) / cummax * 100

        ax2.fill_between(self.equity_curve['date'], 0, drawdown,
                        alpha=0.5, color='#A23B72', label='回撤')
        ax2.plot(self.equity_curve['date'], drawdown,
                color='#A23B72', linewidth=2)

        ax2.set_title('回撤曲线', fontsize=16, fontweight='bold')
        ax2.set_xlabel('日期', fontsize=12)
        ax2.set_ylabel('回撤 (%)', fontsize=12)
        ax2.legend(fontsize=10)
        ax2.grid(True, alpha=0.3)

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"✓ 资金曲线图已保存: {save_path}")

        plt.show()

    def plot_trades(self, save_path: str = None):
        """绘制交易分布"""
        if len(self.trades) == 0:
            print("没有交易记录")
            return

        fig, axes = plt.subplots(2, 2, figsize=(14, 10))

        # 交易动作分布
        action_counts = self.trades['action'].value_counts()
        axes[0, 0].bar(action_counts.index, action_counts.values,
                      color=['#06A77D', '#D62246'])
        axes[0, 0].set_title('交易动作分布', fontsize=14, fontweight='bold')
        axes[0, 0].set_ylabel('次数', fontsize=12)

        # 利润分布（仅卖出交易）
        sell_trades = self.trades[self.trades['action'] == 'SELL']
        if len(sell_trades) > 0 and 'profit' in sell_trades.columns:
            profits = sell_trades['profit']
            axes[0, 1].hist(profits, bins=20, color='#2E86AB', alpha=0.7, edgecolor='black')
            axes[0, 1].axvline(x=0, color='red', linestyle='--', linewidth=2)
            axes[0, 1].set_title('交易利润分布', fontsize=14, fontweight='bold')
            axes[0, 1].set_xlabel('利润 (元)', fontsize=12)
            axes[0, 1].set_ylabel('频数', fontsize=12)

        # 交易价格分布
        axes[1, 0].scatter(range(len(self.trades)), self.trades['price'],
                          c=['green' if a == 'BUY' else 'red' for a in self.trades['action']],
                          alpha=0.6, s=50)
        axes[1, 0].set_title('交易价格分布', fontsize=14, fontweight='bold')
        axes[1, 0].set_xlabel('交易序号', fontsize=12)
        axes[1, 0].set_ylabel('价格 (元)', fontsize=12)

        # 持仓时间分布（如果有）
        if len(sell_trades) > 0:
            self.trades['date'] = pd.to_datetime(self.trades['date'])
            buy_trades = self.trades[self.trades['action'] == 'BUY'].reset_index(drop=True)
            sell_trades = self.trades[self.trades['action'] == 'SELL'].reset_index(drop=True)

            if len(buy_trades) > 0 and len(sell_trades) > 0:
                holding_days = []
                for i in range(min(len(buy_trades), len(sell_trades))):
                    days = (sell_trades.iloc[i]['date'] - buy_trades.iloc[i]['date']).days
                    holding_days.append(days)

                if holding_days:
                    axes[1, 1].hist(holding_days, bins=15, color='#F18F01', alpha=0.7, edgecolor='black')
                    axes[1, 1].set_title('持仓时间分布', fontsize=14, fontweight='bold')
                    axes[1, 1].set_xlabel('持仓天数', fontsize=12)
                    axes[1, 1].set_ylabel('频数', fontsize=12)

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"✓ 交易分布图已保存: {save_path}")

        plt.show()

    def plot_metrics_summary(self, save_path: str = None):
        """绘制指标摘要"""
        fig, axes = plt.subplots(2, 3, figsize=(16, 10))
        fig.suptitle('回测指标摘要', fontsize=18, fontweight='bold')

        # 总收益率
        axes[0, 0].bar(['总收益率'], [self.metrics['total_return']],
                      color='#06A77D' if self.metrics['total_return'] > 0 else '#D62246')
        axes[0, 0].set_ylabel('%', fontsize=12)
        axes[0, 0].set_title('总收益率', fontsize=14)
        axes[0, 0].axhline(y=0, color='black', linestyle='-', linewidth=0.5)

        # 夏普比率
        axes[0, 1].bar(['夏普比率'], [self.metrics['sharpe_ratio']],
                      color='#2E86AB')
        axes[0, 1].set_title('夏普比率', fontsize=14)
        axes[0, 1].axhline(y=1, color='orange', linestyle='--', linewidth=1, label='良好水平')
        axes[0, 1].legend(fontsize=8)

        # 最大回撤
        axes[0, 2].bar(['最大回撤'], [abs(self.metrics['max_drawdown'])],
                      color='#A23B72')
        axes[0, 2].set_ylabel('%', fontsize=12)
        axes[0, 2].set_title('最大回撤', fontsize=14)

        # 交易次数
        axes[1, 0].bar(['交易次数'], [self.metrics['num_trades']],
                      color='#F18F01')
        axes[1, 0].set_title('交易次数', fontsize=14)

        # 胜率
        axes[1, 1].bar(['胜率'], [self.metrics['win_rate']],
                      color='#06A77D')
        axes[1, 1].set_ylabel('%', fontsize=12)
        axes[1, 1].set_title('胜率', fontsize=14)
        axes[1, 1].axhline(y=50, color='gray', linestyle='--', linewidth=1, label='50%基准')
        axes[1, 1].legend(fontsize=8)

        # 平均每笔收益
        axes[1, 2].bar(['平均每笔收益'], [self.metrics['avg_return_per_trade']],
                      color='#2E86AB')
        axes[1, 2].set_ylabel('%', fontsize=12)
        axes[1, 2].set_title('平均每笔收益', fontsize=14)
        axes[1, 2].axhline(y=0, color='black', linestyle='-', linewidth=0.5)

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"✓ 指标摘要图已保存: {save_path}")

        plt.show()

    def generate_report(self, output_path: str = None):
        """生成完整报告"""
        print("=" * 80)
        print("回测报告")
        print("=" * 80)

        print("\n📊 性能指标:")
        print(f"  总收益率: {self.metrics['total_return']:.2f}%")
        print(f"  夏普比率: {self.metrics['sharpe_ratio']:.2f}")
        print(f"  最大回撤: {self.metrics['max_drawdown']:.2f}%")
        print(f"  交易次数: {self.metrics['num_trades']}")
        print(f"  胜率: {self.metrics['win_rate']:.2f}%")
        print(f"  平均每笔收益: {self.metrics['avg_return_per_trade']:.2f}%")

        print("\n📈 资金曲线:")
        print(f"  初始资金: {self.equity_curve['equity'].iloc[0]:,.2f}")
        print(f"  最终权益: {self.equity_curve['equity'].iloc[-1]:,.2f}")
        print(f"  最高权益: {self.equity_curve['equity'].max():,.2f}")
        print(f"  最低权益: {self.equity_curve['equity'].min():,.2f}")

        print("\n💼 交易统计:")
        print(f"  总交易次数: {len(self.trades)}")
        if len(self.trades) > 0:
            buy_count = (self.trades['action'] == 'BUY').sum()
            sell_count = (self.trades['action'] == 'SELL').sum()
            print(f"  买入次数: {buy_count}")
            print(f"  卖出次数: {sell_count}")

        # 生成图表
        if output_path:
            output_dir = Path(output_path)
            output_dir.mkdir(parents=True, exist_ok=True)

            self.plot_equity_curve(output_dir / 'equity_curve.png')
            self.plot_trades(output_dir / 'trades_distribution.png')
            self.plot_metrics_summary(output_dir / 'metrics_summary.png')

            print(f"\n✓ 报告已保存到: {output_dir}")


if __name__ == '__main__':
    # 示例用法
    visualizer = BacktestVisualizer('backtest_results')
    visualizer.generate_report('backtest_results/charts')
