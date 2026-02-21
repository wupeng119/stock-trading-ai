"""
DataLoader多进程性能测试
对比单线程 vs 多线程加载性能
"""
import time
import pandas as pd
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import logging
import sys

# 设置UTF-8编码
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

print("=" * 80)
print("DataLoader多进程性能测试")
print("=" * 80)
print()

# 测试数据路径
cache_dir = Path('data/fast_cache')
parquet_file = cache_dir / '60分钟_2023_2024.parquet'

if not parquet_file.exists():
    print(f"[ERROR] 测试文件不存在: {parquet_file}")
    print("请先运行 train_ml_with_local_data.py 生成缓存文件")
    exit(1)

print(f"找到测试文件: {parquet_file}")
print(f"  文件大小: {parquet_file.stat().st_size / 1024 / 1024:.2f}MB")
print()

# 测试1: 单次加载（基准）
print("=" * 80)
print("[测试1] 单次加载（基准测试）")
print("=" * 80)

start = time.time()
df = pd.read_parquet(parquet_file)
single_time = time.time() - start

print(f"加载完成")
print(f"  耗时: {single_time:.3f}秒")
print(f"  数据量: {len(df):,}行")
print(f"  内存: {df.memory_usage(deep=True).sum() / 1024 / 1024:.1f}MB")
print()

# 测试2: 多次单线程加载
print("=" * 80)
print("[测试2] 多次单线程加载（5次）")
print("=" * 80)

def load_data():
    """加载数据"""
    return pd.read_parquet(parquet_file)

start = time.time()
results = []
for i in range(5):
    df = load_data()
    results.append(df)
    print(f"  第{i+1}次加载完成")
sequential_time = time.time() - start

print(f"全部完成")
print(f"  总耗时: {sequential_time:.3f}秒")
print(f"  平均耗时: {sequential_time/5:.3f}秒/次")
print()

# 测试3: 多线程并行加载
print("=" * 80)
print("[测试3] 多线程并行加载（5次，4个worker）")
print("=" * 80)

start = time.time()
with ThreadPoolExecutor(max_workers=4) as executor:
    futures = [executor.submit(load_data) for _ in range(5)]
    results = [f.result() for f in futures]
    print(f"  并行加载完成")
thread_time = time.time() - start

print(f"✓ 全部完成")
print(f"  总耗时: {thread_time:.3f}秒")
print(f"  平均耗时: {thread_time/5:.3f}秒/次")
print()

# 测试4: 更多worker的多线程加载
print("=" * 80)
print("[测试4] 多线程并行加载（5次，8个worker）")
print("=" * 80)

start = time.time()
with ThreadPoolExecutor(max_workers=8) as executor:
    futures = [executor.submit(load_data) for _ in range(5)]
    results = [f.result() for f in futures]
    print(f"  并行加载完成")
thread_time_8 = time.time() - start

print(f"✓ 全部完成")
print(f"  总耗时: {thread_time_8:.3f}秒")
print(f"  平均耗时: {thread_time_8/5:.3f}秒/次")
print()

# 性能对比
print("=" * 80)
print("性能对比总结")
print("=" * 80)
print()

print(f"单次加载基准:        {single_time:.3f}秒")
print(f"5次单线程加载:       {sequential_time:.3f}秒 (平均 {sequential_time/5:.3f}秒/次)")
print(f"5次多线程加载(4w):   {thread_time:.3f}秒 (平均 {thread_time/5:.3f}秒/次)")
print(f"5次多线程加载(8w):   {thread_time_8:.3f}秒 (平均 {thread_time_8/5:.3f}秒/次)")
print()

speedup_4 = sequential_time / thread_time
speedup_8 = sequential_time / thread_time_8

print(f"多线程提速(4 workers): {speedup_4:.2f}倍")
print(f"多线程提速(8 workers): {speedup_8:.2f}倍")
print()

if speedup_4 > 1.5:
    print(f"[OK] 多线程加载效果显著！提速 {speedup_4:.2f}倍")
elif speedup_4 > 1.0:
    print(f"[WARN] 多线程加载有提升，但不明显（提速 {speedup_4:.2f}倍）")
else:
    print(f"[FAIL] 多线程加载未提速（{speedup_4:.2f}倍）")

print()
print("=" * 80)
print("测试完成")
print("=" * 80)
print()
print("说明:")
print("- 单次加载: 基准性能")
print("- 单线程加载: 顺序执行，总时间 = 单次时间 × 5")
print("- 多线程加载: 并行执行，利用多核CPU加速")
print("- 提速倍数: 单线程时间 / 多线程时间")
print()
print("注意:")
print("- Parquet格式本身已经很快，多线程提升可能有限")
print("- 如果数据在缓存中，多线程优势更明显")
print("- 实际应用中，多线程主要用于加载多个不同文件")
