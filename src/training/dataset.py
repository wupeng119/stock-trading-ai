"""
文件: src/training/dataset.py
目标: 时间序列数据集
要求: 支持滑动窗口、数据增强、批量加载
版本: v1.0
"""

import torch
from torch.utils.data import Dataset, DataLoader
import pandas as pd
import numpy as np
from typing import Tuple, Optional, List
import logging
from sklearn.preprocessing import StandardScaler
import random

logger = logging.getLogger(__name__)


class TimeSeriesDataset(Dataset):
    """时间序列数据集"""

    def __init__(self,
                 data: pd.DataFrame,
                 seq_len: int = 60,
                 pred_len: int = 1,
                 target_col: str = 'target',
                 feature_cols: Optional[List[str]] = None,
                 scale: bool = True,
                 augment: bool = False):
        """
        初始化时间序列数据集

        参数:
            data: 数据DataFrame
            seq_len: 序列长度（输入窗口）
            pred_len: 预测长度（输出窗口）
            target_col: 目标列名
            feature_cols: 特征列名列表（None表示除target外的所有列）
            scale: 是否标准化
            augment: 是否数据增强
        """
        self.data = data.copy()
        self.seq_len = seq_len
        self.pred_len = pred_len
        self.target_col = target_col
        self.augment = augment

        # 确定特征列
        if feature_cols is None:
            # 排除target列和date相关列
            exclude_cols = [target_col, 'date', 'datetime', 'time', 'timestamp']
            self.feature_cols = [col for col in data.columns
                               if col not in exclude_cols and data[col].dtype in [np.float64, np.float32, np.int64, np.int32]]
        else:
            self.feature_cols = feature_cols

        # 提取特征和目标
        self.features = self.data[self.feature_cols].values
        self.targets = self.data[target_col].values

        # 标准化
        self.scaler_X = None
        self.scaler_y = None
        if scale:
            self.scaler_X = StandardScaler()
            self.scaler_y = StandardScaler()
            self.features = self.scaler_X.fit_transform(self.features)
            self.targets = self.scaler_y.fit_transform(self.targets.reshape(-1, 1)).flatten()

        # 创建样本索引
        self.indices = self._create_indices()

        logger.info("=" * 80)
        logger.info("初始化时间序列数据集")
        logger.info(f"数据点数: {len(self.data)}")
        logger.info(f"特征数: {len(self.feature_cols)}")
        logger.info(f"序列长度: {seq_len}")
        logger.info(f"预测长度: {pred_len}")
        logger.info(f"样本数: {len(self.indices)}")
        logger.info(f"标准化: {scale}")
        logger.info(f"数据增强: {augment}")
        logger.info("=" * 80)

    def _create_indices(self) -> List[int]:
        """创建有效的样本索引"""
        indices = []
        for i in range(len(self.features) - self.seq_len - self.pred_len + 1):
            indices.append(i)
        return indices

    def __len__(self) -> int:
        """返回数据集大小"""
        return len(self.indices)

    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, torch.Tensor]:
        """
        获取一个样本

        参数:
            idx: 样本索引

        返回:
            (X, y): 输入序列和目标值
        """
        start_idx = self.indices[idx]
        end_idx = start_idx + self.seq_len

        # 获取输入序列
        X = self.features[start_idx:end_idx].copy()

        # 获取目标值（预测未来pred_len步）
        target_idx = end_idx + self.pred_len - 1
        y = self.targets[target_idx]

        # 数据增强
        if self.augment and random.random() < 0.5:
            X = self._augment_data(X)

        # 转换为Tensor
        X = torch.FloatTensor(X)
        y = torch.FloatTensor([y])

        return X, y

    def _augment_data(self, X: np.ndarray) -> np.ndarray:
        """
        数据增强

        参数:
            X: 输入序列 [seq_len, n_features]

        返回:
            增强后的序列
        """
        # 随机选择增强方法
        aug_type = random.choice(['noise', 'scale', 'shift', 'none'])

        if aug_type == 'noise':
            # 添加高斯噪声
            noise = np.random.normal(0, 0.01, X.shape)
            X = X + noise

        elif aug_type == 'scale':
            # 随机缩放
            scale = np.random.uniform(0.95, 1.05)
            X = X * scale

        elif aug_type == 'shift':
            # 随机平移
            shift = np.random.uniform(-0.05, 0.05)
            X = X + shift

        return X

    def inverse_transform_target(self, y: np.ndarray) -> np.ndarray:
        """
        反标准化目标值

        参数:
            y: 标准化后的目标值

        返回:
            原始尺度的目标值
        """
        if self.scaler_y is not None:
            return self.scaler_y.inverse_transform(y.reshape(-1, 1)).flatten()
        return y


class StockDataset(TimeSeriesDataset):
    """股票数据集（继承自TimeSeriesDataset）"""

    def __init__(self,
                 data: pd.DataFrame,
                 seq_len: int = 60,
                 pred_len: int = 1,
                 target_col: str = 'return',
                 feature_cols: Optional[List[str]] = None,
                 scale: bool = True,
                 augment: bool = False,
                 classification: bool = False):
        """
        初始化股票数据集

        参数:
            data: 数据DataFrame
            seq_len: 序列长度
            pred_len: 预测长度
            target_col: 目标列名
            feature_cols: 特征列名列表
            scale: 是否标准化
            augment: 是否数据增强
            classification: 是否分类任务（涨跌预测）
        """
        super().__init__(data, seq_len, pred_len, target_col, feature_cols, scale, augment)
        self.classification = classification

    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, torch.Tensor]:
        """获取一个样本"""
        X, y = super().__getitem__(idx)

        # 如果是分类任务，转换为0/1标签
        if self.classification:
            y = torch.FloatTensor([1.0 if y.item() > 0 else 0.0])

        return X, y


def create_dataloaders(data: pd.DataFrame,
                      train_ratio: float = 0.7,
                      val_ratio: float = 0.15,
                      test_ratio: float = 0.15,
                      seq_len: int = 60,
                      pred_len: int = 1,
                      target_col: str = 'return',
                      feature_cols: Optional[List[str]] = None,
                      batch_size: int = 32,
                      scale: bool = True,
                      augment_train: bool = True,
                      classification: bool = False,
                      num_workers: int = 0) -> Tuple[DataLoader, DataLoader, DataLoader]:
    """
    创建训练、验证、测试数据加载器

    参数:
        data: 完整数据DataFrame
        train_ratio: 训练集比例
        val_ratio: 验证集比例
        test_ratio: 测试集比例
        seq_len: 序列长度
        pred_len: 预测长度
        target_col: 目标列名
        feature_cols: 特征列名列表
        batch_size: 批量大小
        scale: 是否标准化
        augment_train: 是否对训练集进行数据增强
        classification: 是否分类任务
        num_workers: 数据加载线程数

    返回:
        (train_loader, val_loader, test_loader)
    """
    # 计算分割点
    n = len(data)
    train_end = int(n * train_ratio)
    val_end = int(n * (train_ratio + val_ratio))

    # 分割数据（时间序列数据不能随机打乱）
    train_data = data.iloc[:train_end]
    val_data = data.iloc[train_end:val_end]
    test_data = data.iloc[val_end:]

    logger.info("=" * 80)
    logger.info("创建数据加载器")
    logger.info(f"训练集: {len(train_data)} 样本")
    logger.info(f"验证集: {len(val_data)} 样本")
    logger.info(f"测试集: {len(test_data)} 样本")
    logger.info(f"批量大小: {batch_size}")
    logger.info("=" * 80)

    # 创建数据集
    train_dataset = StockDataset(
        train_data, seq_len, pred_len, target_col, feature_cols,
        scale, augment_train, classification
    )

    val_dataset = StockDataset(
        val_data, seq_len, pred_len, target_col, feature_cols,
        scale, False, classification
    )

    test_dataset = StockDataset(
        test_data, seq_len, pred_len, target_col, feature_cols,
        scale, False, classification
    )

    # 创建数据加载器
    train_loader = DataLoader(
        train_dataset,
        batch_size=batch_size,
        shuffle=True,  # 训练集可以打乱
        num_workers=num_workers,
        pin_memory=True
    )

    val_loader = DataLoader(
        val_dataset,
        batch_size=batch_size,
        shuffle=False,
        num_workers=num_workers,
        pin_memory=True
    )

    test_loader = DataLoader(
        test_dataset,
        batch_size=batch_size,
        shuffle=False,
        num_workers=num_workers,
        pin_memory=True
    )

    return train_loader, val_loader, test_loader


def prepare_stock_data(data: pd.DataFrame,
                      price_col: str = 'close',
                      target_type: str = 'return') -> pd.DataFrame:
    """
    准备股票数据

    参数:
        data: 原始数据DataFrame
        price_col: 价格列名
        target_type: 目标类型 ('return'=收益率, 'price'=价格, 'direction'=涨跌方向)

    返回:
        处理后的DataFrame
    """
    df = data.copy()

    # 计算收益率
    if target_type == 'return':
        df['return'] = df[price_col].pct_change()
        df['target'] = df['return'].shift(-1)  # 预测下一期收益率

    elif target_type == 'price':
        df['target'] = df[price_col].shift(-1)  # 预测下一期价格

    elif target_type == 'direction':
        df['return'] = df[price_col].pct_change()
        df['target'] = (df['return'].shift(-1) > 0).astype(float)  # 预测涨跌方向

    # 删除缺失值
    df = df.dropna()

    return df


if __name__ == '__main__':
    # 测试数据集
    logging.basicConfig(level=logging.INFO)

    # 生成模拟数据
    np.random.seed(42)
    n_samples = 1000
    n_features = 121

    dates = pd.date_range('2020-01-01', periods=n_samples, freq='D')
    data = pd.DataFrame({
        'date': dates,
        'close': 100 + np.cumsum(np.random.randn(n_samples) * 0.5),
    })

    # 添加特征
    for i in range(n_features - 1):
        data[f'feature_{i}'] = np.random.randn(n_samples)

    # 准备数据
    data = prepare_stock_data(data, target_type='return')

    # 创建数据加载器
    train_loader, val_loader, test_loader = create_dataloaders(
        data,
        seq_len=60,
        batch_size=32,
        augment_train=True
    )

    # 测试数据加载
    print("\n测试数据加载:")
    for X, y in train_loader:
        print(f"输入形状: {X.shape}")
        print(f"目标形状: {y.shape}")
        print(f"输入范围: [{X.min():.4f}, {X.max():.4f}]")
        print(f"目标范围: [{y.min():.4f}, {y.max():.4f}]")
        break

    print(f"\n训练批次数: {len(train_loader)}")
    print(f"验证批次数: {len(val_loader)}")
    print(f"测试批次数: {len(test_loader)}")
