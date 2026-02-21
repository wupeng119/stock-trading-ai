# -*- coding: utf-8 -*-
"""
优化3: DataLoader多进程
- 为PyTorch DataLoader添加num_workers
- 加速batch加载
"""
import torch
from torch.utils.data import Dataset, DataLoader
import pandas as pd
import numpy as np
from pathlib import Path
import time

DATA_DIR = Path('data/cleaned')


class StockDataset(Dataset):
    """股票数据集"""

    def __init__(self, parquet_file, seq_len=20, feature_cols=None):
        self.seq_len = seq_len

        # 加载数据
        df = pd.read_parquet(parquet_file)

        # 中文列名映射
        col_map = {
            '日期': 'date', '股票代码': 'code', '开盘价': 'open',
            '最高价': 'high', '最低价': 'low', '收盘价': 'close',
            '成交量(手)': 'volume'
        }
        df = df.rename(columns=col_map)

        # 默认特征列
        if feature_cols is None:
            feature_cols = ['open', 'high', 'low', 'close', 'volume']

        self.feature_cols = [c for c in feature_cols if c in df.columns]

        # 按股票分组构建序列
        self.samples = []
        self.labels = []

        for code, group in df.groupby('code'):
            group = group.sort_values('date').reset_index(drop=True)
            if len(group) < seq_len + 5:
                continue

            # 检查特征列是否存在
            if not all(c in group.columns for c in self.feature_cols):
                continue

            data = group[self.feature_cols].values.astype(np.float32)

            # 处理NaN
            data = np.nan_to_num(data, nan=0)

            # 标准化
            mean = data.mean(axis=0)
            std = data.std(axis=0) + 1e-10
            data = (data - mean) / std

            # 构建样本
            for i in range(len(data) - seq_len - 5):
                x = data[i:i+seq_len]
                # 标签：未来5天涨幅>3%为1
                future_return = (group['close'].values[i+seq_len+5] - group['close'].values[i+seq_len]) / group['close'].values[i+seq_len]
                y = 1 if future_return > 0.03 else 0

                self.samples.append(x)
                self.labels.append(y)

        self.samples = np.array(self.samples, dtype=np.float32)
        self.labels = np.array(self.labels, dtype=np.int64)

        print(f"Dataset: {len(self.samples)} samples, {self.samples.shape[1]} seq_len, {self.samples.shape[2]} features")

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        return torch.tensor(self.samples[idx]), torch.tensor(self.labels[idx])


def benchmark_dataloader(dataset, batch_size=256, num_epochs=3):
    """对比不同num_workers的性能"""
    print("=" * 60)
    print("DataLoader Benchmark")
    print("=" * 60)

    results = {}

    for num_workers in [0, 2, 4, 8]:
        print(f"\nTesting num_workers={num_workers}...")

        loader = DataLoader(
            dataset,
            batch_size=batch_size,
            shuffle=True,
            num_workers=num_workers,
            pin_memory=True if torch.cuda.is_available() else False,
            persistent_workers=True if num_workers > 0 else False,
        )

        # 预热
        for batch in loader:
            break

        # 计时
        start = time.time()
        total_batches = 0

        for epoch in range(num_epochs):
            for batch_x, batch_y in loader:
                total_batches += 1

        elapsed = time.time() - start
        batches_per_sec = total_batches / elapsed

        results[num_workers] = {
            'time': elapsed,
            'batches': total_batches,
            'batches_per_sec': batches_per_sec,
        }

        print(f"  Time: {elapsed:.2f}s, Batches/sec: {batches_per_sec:.1f}")

    # 对比结果
    print("\n" + "=" * 60)
    print("Results Summary")
    print("=" * 60)

    baseline = results[0]['time']
    for nw, r in results.items():
        speedup = baseline / r['time']
        print(f"num_workers={nw}: {r['time']:.2f}s ({speedup:.2f}x speedup)")

    return results


def create_optimized_dataloader(parquet_file, batch_size=256, num_workers=4, seq_len=20):
    """创建优化的DataLoader"""
    dataset = StockDataset(parquet_file, seq_len=seq_len)

    loader = DataLoader(
        dataset,
        batch_size=batch_size,
        shuffle=True,
        num_workers=num_workers,
        pin_memory=True if torch.cuda.is_available() else False,
        persistent_workers=True if num_workers > 0 else False,
        prefetch_factor=2 if num_workers > 0 else None,
    )

    return loader, dataset


class OptimizedTrainer:
    """优化的训练器"""

    def __init__(self, model, loader, device='cpu'):
        self.model = model.to(device)
        self.loader = loader
        self.device = device
        self.criterion = torch.nn.CrossEntropyLoss()
        self.optimizer = torch.optim.Adam(model.parameters(), lr=0.001)

    def train_epoch(self):
        self.model.train()
        total_loss = 0
        total_correct = 0
        total_samples = 0

        for batch_x, batch_y in self.loader:
            batch_x = batch_x.to(self.device)
            batch_y = batch_y.to(self.device)

            self.optimizer.zero_grad()
            outputs = self.model(batch_x)
            loss = self.criterion(outputs, batch_y)
            loss.backward()
            self.optimizer.step()

            total_loss += loss.item() * batch_x.size(0)
            _, predicted = outputs.max(1)
            total_correct += predicted.eq(batch_y).sum().item()
            total_samples += batch_x.size(0)

        return total_loss / total_samples, total_correct / total_samples


class SimpleLSTM(torch.nn.Module):
    """简单LSTM模型"""

    def __init__(self, input_size, hidden_size=64, num_layers=2, num_classes=2):
        super().__init__()
        self.lstm = torch.nn.LSTM(input_size, hidden_size, num_layers, batch_first=True)
        self.fc = torch.nn.Linear(hidden_size, num_classes)

    def forward(self, x):
        out, _ = self.lstm(x)
        out = self.fc(out[:, -1, :])
        return out


if __name__ == '__main__':
    parquet_file = DATA_DIR / 'cleaned_stocks.parquet'

    if not parquet_file.exists():
        print(f"File not found: {parquet_file}")
        exit(1)

    print("Loading dataset (limited for benchmark)...")

    # 限制数据量
    df = pd.read_parquet(parquet_file)
    col_map = {'日期': 'date', '股票代码': 'code', '开盘价': 'open',
               '最高价': 'high', '最低价': 'low', '收盘价': 'close', '成交量(手)': 'volume'}
    df = df.rename(columns=col_map)
    top_codes = df['code'].unique()[:300]
    df_small = df[df['code'].isin(top_codes)]
    temp_file = DATA_DIR / 'temp_benchmark.parquet'
    df_small.to_parquet(temp_file)

    dataset = StockDataset(temp_file, seq_len=20)
    temp_file.unlink()

    # 运行benchmark
    results = benchmark_dataloader(dataset, batch_size=256, num_epochs=2)

    # 推荐配置
    print("\n" + "=" * 60)
    print("Recommended Configuration")
    print("=" * 60)
    print("""
loader = DataLoader(
    dataset,
    batch_size=256,
    shuffle=True,
    num_workers=4,          # 多进程加载
    pin_memory=True,        # GPU加速
    persistent_workers=True, # 保持worker进程
    prefetch_factor=2,      # 预取batch数
)
""")
