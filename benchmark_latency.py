"""
延迟性能测试脚本
对比不同优化级别的性能差异
"""

import time
import numpy as np
import pandas as pd
import asyncio
import aiohttp
from numba import jit
import matplotlib.pyplot as plt
from datetime import datetime


class LatencyBenchmark:
    """延迟性能测试"""

    def __init__(self):
        self.results = {}
        # 生成测试数据
        self.test_data = np.random.randn(10000)

    def benchmark_all(self):
        """运行所有测试"""
        print("=" * 80)
        print("延迟性能测试".center(80))
        print("=" * 80)
        print()

        # 1. 数据获取测试
        print("【1】数据获取延迟测试")
        print("-" * 80)
        self.test_data_fetching()
        print()

        # 2. 计算性能测试
        print("【2】计算性能测试")
        print("-" * 80)
        self.test_computation()
        print()

        # 3. 策略执行测试
        print("【3】策略执行测试")
        print("-" * 80)
        self.test_strategy_execution()
        print()

        # 4. 生成报告
        self.generate_report()

    # ========================================
    # 数据获取测试
    # ========================================

    def test_data_fetching(self):
        """测试数据获取延迟"""

        # 方法1：串行请求（当前方法）
        print("方法1：串行请求（当前系统）")
        start = time.perf_counter()
        self._fetch_serial(['sh600000', 'sh600036', 'sh600519'])
        serial_time = time.perf_counter() - start
        print(f"  延迟: {serial_time*1000:.2f}ms")
        self.results['数据获取-串行'] = serial_time * 1000

        # 方法2：并发请求
        print("方法2：异步并发请求")
        start = time.perf_counter()
        asyncio.run(self._fetch_async(['sh600000', 'sh600036', 'sh600519']))
        async_time = time.perf_counter() - start
        print(f"  延迟: {async_time*1000:.2f}ms")
        print(f"  提升: {serial_time/async_time:.1f}x")
        self.results['数据获取-并发'] = async_time * 1000

    def _fetch_serial(self, symbols):
        """串行获取数据（模拟）"""
        for symbol in symbols:
            time.sleep(0.1)  # 模拟网络延迟

    async def _fetch_async(self, symbols):
        """异步并发获取数据"""
        tasks = [self._fetch_single(symbol) for symbol in symbols]
        await asyncio.gather(*tasks)

    async def _fetch_single(self, symbol):
        """单个异步请求"""
        await asyncio.sleep(0.1)  # 模拟网络延迟

    # ========================================
    # 计算性能测试
    # ========================================

    def test_computation(self):
        """测试计算性能"""
        prices = self.test_data

        # 方法1：Python循环
        print("方法1：Python循环")
        start = time.perf_counter()
        result1 = self._calculate_ma_python(prices, 20)
        python_time = time.perf_counter() - start
        print(f"  延迟: {python_time*1000:.2f}ms")
        self.results['计算-Python'] = python_time * 1000

        # 方法2：NumPy向量化
        print("方法2：NumPy向量化")
        start = time.perf_counter()
        result2 = self._calculate_ma_numpy(prices, 20)
        numpy_time = time.perf_counter() - start
        print(f"  延迟: {numpy_time*1000:.2f}ms")
        print(f"  提升: {python_time/numpy_time:.1f}x")
        self.results['计算-NumPy'] = numpy_time * 1000

        # 方法3：Numba JIT
        print("方法3：Numba JIT编译")
        start = time.perf_counter()
        result3 = self._calculate_ma_numba(prices, 20)
        numba_time = time.perf_counter() - start
        print(f"  延迟: {numba_time*1000:.2f}ms")
        print(f"  提升: {python_time/numba_time:.1f}x")
        self.results['计算-Numba'] = numba_time * 1000

    def _calculate_ma_python(self, prices, window):
        """Python循环计算移动平均"""
        result = []
        for i in range(len(prices) - window + 1):
            result.append(sum(prices[i:i+window]) / window)
        return result

    def _calculate_ma_numpy(self, prices, window):
        """NumPy向量化计算"""
        return np.convolve(prices, np.ones(window)/window, mode='valid')

    @staticmethod
    @jit(nopython=True, cache=True)
    def _calculate_ma_numba(prices, window):
        """Numba JIT编译计算"""
        n = len(prices)
        result = np.zeros(n - window + 1)
        for i in range(n - window + 1):
            result[i] = np.mean(prices[i:i+window])
        return result

    # ========================================
    # 策略执行测试
    # ========================================

    def test_strategy_execution(self):
        """测试策略执行延迟"""
        prices = self.test_data
        volumes = np.random.randint(1000, 10000, len(prices))

        # 方法1：标准策略
        print("方法1：标准策略（当前系统）")
        start = time.perf_counter()
        for i in range(100):
            signal = self._strategy_standard(prices, volumes)
        standard_time = (time.perf_counter() - start) / 100
        print(f"  延迟: {standard_time*1000:.2f}ms")
        self.results['策略-标准'] = standard_time * 1000

        # 方法2：优化策略
        print("方法2：优化策略（NumPy）")
        start = time.perf_counter()
        for i in range(100):
            signal = self._strategy_optimized(prices, volumes)
        optimized_time = (time.perf_counter() - start) / 100
        print(f"  延迟: {optimized_time*1000:.2f}ms")
        print(f"  提升: {standard_time/optimized_time:.1f}x")
        self.results['策略-优化'] = optimized_time * 1000

        # 方法3：JIT策略
        print("方法3：JIT编译策略")
        start = time.perf_counter()
        for i in range(100):
            signal = self._strategy_jit(prices, volumes)
        jit_time = (time.perf_counter() - start) / 100
        print(f"  延迟: {jit_time*1000:.2f}ms")
        print(f"  提升: {standard_time/jit_time:.1f}x")
        self.results['策略-JIT'] = jit_time * 1000

    def _strategy_standard(self, prices, volumes):
        """标准策略（Python循环）"""
        if len(prices) < 20:
            return 0

        # 计算均线
        ma5 = sum(prices[-5:]) / 5
        ma20 = sum(prices[-20:]) / 20

        # 成交量
        vol_avg = sum(volumes[-5:]) / 5

        # 信号
        if ma5 > ma20 and volumes[-1] > vol_avg * 1.2:
            return 1
        elif ma5 < ma20:
            return -1
        return 0

    def _strategy_optimized(self, prices, volumes):
        """优化策略（NumPy）"""
        if len(prices) < 20:
            return 0

        ma5 = np.mean(prices[-5:])
        ma20 = np.mean(prices[-20:])
        vol_avg = np.mean(volumes[-5:])

        if ma5 > ma20 and volumes[-1] > vol_avg * 1.2:
            return 1
        elif ma5 < ma20:
            return -1
        return 0

    @staticmethod
    @jit(nopython=True)
    def _strategy_jit(prices, volumes):
        """JIT编译策略"""
        if len(prices) < 20:
            return 0

        ma5 = np.mean(prices[-5:])
        ma20 = np.mean(prices[-20:])
        vol_avg = np.mean(volumes[-5:])

        if ma5 > ma20 and volumes[-1] > vol_avg * 1.2:
            return 1
        elif ma5 < ma20:
            return -1
        return 0

    # ========================================
    # 报告生成
    # ========================================

    def generate_report(self):
        """生成性能报告"""
        print("=" * 80)
        print("性能测试总结".center(80))
        print("=" * 80)
        print()

        # 计算总延迟
        current_latency = (
            self.results['数据获取-串行'] +
            self.results['计算-Python'] +
            self.results['策略-标准']
        )

        optimized_latency = (
            self.results['数据获取-并发'] +
            self.results['计算-Numba'] +
            self.results['策略-JIT']
        )

        print(f"【当前系统总延迟】: {current_latency:.2f}ms")
        print(f"【优化后总延迟】: {optimized_latency:.2f}ms")
        print(f"【性能提升】: {current_latency/optimized_latency:.1f}x")
        print()

        # 详细对比
        print("详细对比：")
        print("-" * 80)
        print(f"{'模块':<20} {'当前':<15} {'优化后':<15} {'提升':<10}")
        print("-" * 80)

        comparisons = [
            ('数据获取', '数据获取-串行', '数据获取-并发'),
            ('技术指标计算', '计算-Python', '计算-Numba'),
            ('策略执行', '策略-标准', '策略-JIT'),
        ]

        for name, current_key, optimized_key in comparisons:
            current = self.results[current_key]
            optimized = self.results[optimized_key]
            improvement = current / optimized
            print(f"{name:<20} {current:>10.2f}ms {optimized:>10.2f}ms {improvement:>8.1f}x")

        print("-" * 80)
        print()

        # 可视化
        self.plot_results()

    def plot_results(self):
        """绘制性能对比图"""
        categories = ['数据获取', '技术指标', '策略执行']
        current = [
            self.results['数据获取-串行'],
            self.results['计算-Python'],
            self.results['策略-标准']
        ]
        optimized = [
            self.results['数据获取-并发'],
            self.results['计算-Numba'],
            self.results['策略-JIT']
        ]

        x = np.arange(len(categories))
        width = 0.35

        fig, ax = plt.subplots(figsize=(10, 6))
        bars1 = ax.bar(x - width/2, current, width, label='当前系统', color='#ff6b6b')
        bars2 = ax.bar(x + width/2, optimized, width, label='优化后', color='#51cf66')

        ax.set_ylabel('延迟 (ms)', fontsize=12)
        ax.set_title('性能优化对比', fontsize=14, fontweight='bold')
        ax.set_xticks(x)
        ax.set_xticklabels(categories, fontsize=11)
        ax.legend(fontsize=11)
        ax.grid(axis='y', alpha=0.3)

        # 添加数值标签
        for bars in [bars1, bars2]:
            for bar in bars:
                height = bar.get_height()
                ax.text(bar.get_x() + bar.get_width()/2., height,
                       f'{height:.1f}ms',
                       ha='center', va='bottom', fontsize=9)

        plt.tight_layout()
        plt.savefig('charts/latency_comparison.png', dpi=300)
        print(f"性能对比图已保存: charts/latency_comparison.png")
        print()


def main():
    """主函数"""
    print()
    print("开始性能测试...")
    print()

    benchmark = LatencyBenchmark()
    benchmark.benchmark_all()

    print("=" * 80)
    print("测试完成！".center(80))
    print("=" * 80)
    print()
    print("建议：")
    print("1. 立即实施秒级优化（异步+NumPy+Numba）")
    print("2. 预期性能提升：10-50倍")
    print("3. 实施成本：$0（纯软件优化）")
    print("4. 实施时间：1-2周")
    print()


if __name__ == '__main__':
    main()
