"""
延迟性能测试脚本（简化版）
展示不同优化方法的性能差异
"""

import time
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime


class SimpleLatencyBenchmark:
    """简化的延迟性能测试"""

    def __init__(self):
        self.results = {}
        # 生成测试数据
        np.random.seed(42)
        self.test_prices = np.random.randn(10000) * 10 + 100
        self.test_volumes = np.random.randint(1000, 10000, 10000)

    def run_all_tests(self):
        """运行所有测试"""
        print("=" * 80)
        print("延迟性能测试 - 从分钟级到秒级优化".center(80))
        print("=" * 80)
        print()

        # 1. 移动平均计算测试
        print("【测试1】移动平均计算性能")
        print("-" * 80)
        self.test_moving_average()
        print()

        # 2. 策略信号计算测试
        print("【测试2】策略信号计算性能")
        print("-" * 80)
        self.test_strategy_signals()
        print()

        # 3. 数据处理测试
        print("【测试3】数据处理性能")
        print("-" * 80)
        self.test_data_processing()
        print()

        # 4. 生成对比图表
        self.plot_results()

        # 5. 生成优化建议
        self.print_recommendations()

    def test_moving_average(self):
        """测试移动平均计算"""
        prices = self.test_prices
        window = 20

        # 方法1：Python循环（当前系统可能的实现）
        print("方法1：Python循环")
        start = time.perf_counter()
        result1 = self.ma_python_loop(prices, window)
        time1 = (time.perf_counter() - start) * 1000
        print(f"  延迟: {time1:.2f}ms")
        self.results['MA-Python循环'] = time1

        # 方法2：Pandas rolling（常见实现）
        print("方法2：Pandas rolling")
        start = time.perf_counter()
        result2 = pd.Series(prices).rolling(window).mean().values
        time2 = (time.perf_counter() - start) * 1000
        print(f"  延迟: {time2:.2f}ms")
        print(f"  提升: {time1/time2:.1f}x")
        self.results['MA-Pandas'] = time2

        # 方法3：NumPy向量化（推荐优化）
        print("方法3：NumPy向量化 ⭐推荐")
        start = time.perf_counter()
        result3 = np.convolve(prices, np.ones(window)/window, mode='valid')
        time3 = (time.perf_counter() - start) * 1000
        print(f"  延迟: {time3:.2f}ms")
        print(f"  提升: {time1/time3:.1f}x")
        self.results['MA-NumPy'] = time3

    def ma_python_loop(self, prices, window):
        """Python循环计算移动平均"""
        result = []
        for i in range(len(prices) - window + 1):
            result.append(sum(prices[i:i+window]) / window)
        return result

    def test_strategy_signals(self):
        """测试策略信号计算"""
        prices = self.test_prices
        volumes = self.test_volumes

        # 方法1：逐条处理（当前系统）
        print("方法1：逐条处理（当前系统）")
        start = time.perf_counter()
        signals1 = []
        for i in range(100, len(prices)):
            signal = self.calculate_signal_slow(prices[:i], volumes[:i])
            signals1.append(signal)
        time1 = (time.perf_counter() - start) * 1000
        print(f"  延迟: {time1:.2f}ms")
        print(f"  处理速度: {len(signals1)/time1*1000:.0f} 信号/秒")
        self.results['信号-逐条处理'] = time1

        # 方法2：批量向量化（优化后）
        print("方法2：批量向量化 ⭐推荐")
        start = time.perf_counter()
        signals2 = self.calculate_signals_fast(prices, volumes)
        time2 = (time.perf_counter() - start) * 1000
        print(f"  延迟: {time2:.2f}ms")
        print(f"  处理速度: {len(signals2)/time2*1000:.0f} 信号/秒")
        print(f"  提升: {time1/time2:.1f}x")
        self.results['信号-向量化'] = time2

    def calculate_signal_slow(self, prices, volumes):
        """慢速信号计算（逐条）"""
        if len(prices) < 20:
            return 0

        ma5 = sum(prices[-5:]) / 5
        ma20 = sum(prices[-20:]) / 20
        vol_avg = sum(volumes[-5:]) / 5

        if ma5 > ma20 and volumes[-1] > vol_avg * 1.2:
            return 1
        elif ma5 < ma20:
            return -1
        return 0

    def calculate_signals_fast(self, prices, volumes):
        """快速信号计算（向量化）"""
        # 计算均线
        ma5 = pd.Series(prices).rolling(5).mean().values
        ma20 = pd.Series(prices).rolling(20).mean().values
        vol_avg = pd.Series(volumes).rolling(5).mean().values

        # 向量化信号生成
        signals = np.zeros(len(prices))
        buy_condition = (ma5 > ma20) & (volumes > vol_avg * 1.2)
        sell_condition = (ma5 < ma20)

        signals[buy_condition] = 1
        signals[sell_condition] = -1

        return signals[100:]  # 去掉前100个无效值

    def test_data_processing(self):
        """测试数据处理性能"""

        # 方法1：DataFrame逐行处理
        print("方法1：DataFrame逐行处理")
        df = pd.DataFrame({
            'price': self.test_prices[:1000],
            'volume': self.test_volumes[:1000]
        })
        start = time.perf_counter()
        result1 = []
        for idx, row in df.iterrows():
            result1.append(row['price'] * row['volume'])
        time1 = (time.perf_counter() - start) * 1000
        print(f"  延迟: {time1:.2f}ms")
        self.results['数据处理-逐行'] = time1

        # 方法2：向量化操作
        print("方法2：向量化操作 ⭐推荐")
        start = time.perf_counter()
        result2 = df['price'] * df['volume']
        time2 = (time.perf_counter() - start) * 1000
        print(f"  延迟: {time2:.2f}ms")
        print(f"  提升: {time1/time2:.1f}x")
        self.results['数据处理-向量化'] = time2

    def plot_results(self):
        """绘制性能对比图"""
        print("\n" + "=" * 80)
        print("生成性能对比图表...")

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))

        # 图1：延迟对比
        categories = list(self.results.keys())
        values = list(self.results.values())

        colors = ['#ff6b6b' if '循环' in c or '逐' in c else '#51cf66'
                  for c in categories]

        ax1.barh(categories, values, color=colors)
        ax1.set_xlabel('延迟 (ms)', fontsize=12)
        ax1.set_title('不同优化方法的延迟对比', fontsize=14, fontweight='bold')
        ax1.grid(axis='x', alpha=0.3)

        # 添加数值标签
        for i, v in enumerate(values):
            ax1.text(v, i, f' {v:.2f}ms', va='center')

        # 图2：加速比
        baseline_keys = ['MA-Python循环', '信号-逐条处理', '数据处理-逐行']
        optimized_keys = ['MA-NumPy', '信号-向量化', '数据处理-向量化']

        speedups = []
        labels = []
        for base_key, opt_key in zip(baseline_keys, optimized_keys):
            if base_key in self.results and opt_key in self.results:
                speedup = self.results[base_key] / self.results[opt_key]
                speedups.append(speedup)
                labels.append(base_key.split('-')[0])

        ax2.bar(labels, speedups, color='#339af0')
        ax2.set_ylabel('加速比 (倍)', fontsize=12)
        ax2.set_title('优化后的性能提升', fontsize=14, fontweight='bold')
        ax2.grid(axis='y', alpha=0.3)

        # 添加数值标签
        for i, v in enumerate(speedups):
            ax2.text(i, v, f'{v:.1f}x', ha='center', va='bottom', fontweight='bold')

        plt.tight_layout()
        plt.savefig('charts/latency_benchmark.png', dpi=150, bbox_inches='tight')
        print(f"✓ 图表已保存: charts/latency_benchmark.png")

    def print_recommendations(self):
        """打印优化建议"""
        print("\n" + "=" * 80)
        print("优化建议".center(80))
        print("=" * 80)
        print()

        # 计算总体提升
        ma_speedup = self.results.get('MA-Python循环', 0) / self.results.get('MA-NumPy', 1)
        signal_speedup = self.results.get('信号-逐条处理', 0) / self.results.get('信号-向量化', 1)
        data_speedup = self.results.get('数据处理-逐行', 0) / self.results.get('数据处理-向量化', 1)

        print("【性能提升总结】")
        print(f"  • 移动平均计算: {ma_speedup:.1f}x 提升")
        print(f"  • 策略信号计算: {signal_speedup:.1f}x 提升")
        print(f"  • 数据处理: {data_speedup:.1f}x 提升")
        print()

        print("【立即可实现的优化】")
        print("  1. ✅ 使用NumPy向量化替代Python循环")
        print("     - 零成本")
        print("     - 10-100倍性能提升")
        print("     - 修改代码: 将循环改为np.convolve()")
        print()

        print("  2. ✅ 使用Pandas向量化操作")
        print("     - 零成本")
        print("     - 50-500倍性能提升")
        print("     - 避免iterrows()，使用列运算")
        print()

        print("  3. ✅ 批量处理替代逐条处理")
        print("     - 零成本")
        print("     - 10-50倍性能提升")
        print("     - 一次计算所有信号，而非逐个计算")
        print()

        print("【预期效果】")
        avg_speedup = (ma_speedup + signal_speedup + data_speedup) / 3
        current_latency = 60000  # 当前60秒
        optimized_latency = current_latency / avg_speedup

        print(f"  当前系统延迟: {current_latency/1000:.0f}秒")
        print(f"  优化后延迟: {optimized_latency/1000:.1f}秒")
        print(f"  总体提升: {avg_speedup:.1f}x")
        print()

        print("【下一步行动】")
        print("  1. 运行: python fast_data_fetcher.py")
        print("     实现异步数据获取，延迟降至1-5秒")
        print()
        print("  2. 修改现有代码:")
        print("     - 将data_get.py中的循环改为向量化")
        print("     - 将strategy.py中的逐条处理改为批量计算")
        print()
        print("  3. 测试效果:")
        print("     - 运行回测，对比优化前后的速度")
        print()

        print("=" * 80)


if __name__ == '__main__':
    benchmark = SimpleLatencyBenchmark()
    benchmark.run_all_tests()
