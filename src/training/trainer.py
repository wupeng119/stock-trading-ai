"""
文件: src/training/trainer.py
目标: 完整训练流程
要求: 支持训练、验证、模型保存、日志记录
版本: v1.0
"""

import torch
import torch.nn as nn
from torch.utils.data import DataLoader
import numpy as np
from pathlib import Path
import logging
from typing import Dict, Optional, Tuple
import json
from datetime import datetime
from tqdm import tqdm

if __name__ == '__main__':
    # 测试训练器
    import sys
    sys.path.append('C:\\Users\\55155\\quant_trading_pdf')
    from src.training.hyperparameter_tuner import EarlyStopping, LearningRateScheduler
else:
    from .hyperparameter_tuner import EarlyStopping, LearningRateScheduler

logger = logging.getLogger(__name__)


class Trainer:
    """模型训练器"""

    def __init__(self,
                 model: nn.Module,
                 train_loader: DataLoader,
                 val_loader: DataLoader,
                 test_loader: Optional[DataLoader] = None,
                 criterion: Optional[nn.Module] = None,
                 optimizer: Optional[torch.optim.Optimizer] = None,
                 device: str = 'cpu',
                 save_dir: str = 'checkpoints',
                 log_dir: str = 'logs'):
        """
        初始化训练器

        参数:
            model: 模型
            train_loader: 训练数据加载器
            val_loader: 验证数据加载器
            test_loader: 测试数据加载器
            criterion: 损失函数
            optimizer: 优化器
            device: 设备
            save_dir: 模型保存目录
            log_dir: 日志目录
        """
        self.model = model.to(device)
        self.train_loader = train_loader
        self.val_loader = val_loader
        self.test_loader = test_loader
        self.device = device

        # 损失函数
        self.criterion = criterion if criterion else nn.MSELoss()

        # 优化器
        self.optimizer = optimizer if optimizer else torch.optim.Adam(
            model.parameters(), lr=0.001
        )

        # 目录
        self.save_dir = Path(save_dir)
        self.save_dir.mkdir(parents=True, exist_ok=True)
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)

        # 训练历史
        self.history = {
            'train_loss': [],
            'val_loss': [],
            'train_acc': [],
            'val_acc': [],
            'learning_rate': []
        }

        # 最佳模型
        self.best_val_loss = float('inf')
        self.best_epoch = 0

        logger.info("=" * 80)
        logger.info("初始化训练器")
        logger.info(f"设备: {device}")
        logger.info(f"训练批次: {len(train_loader)}")
        logger.info(f"验证批次: {len(val_loader)}")
        logger.info(f"模型参数: {sum(p.numel() for p in model.parameters()):,}")
        logger.info("=" * 80)

    def train_epoch(self, epoch: int) -> Tuple[float, float]:
        """
        训练一个epoch

        参数:
            epoch: 当前epoch

        返回:
            (平均损失, 平均准确率)
        """
        self.model.train()
        total_loss = 0.0
        total_correct = 0
        total_samples = 0

        pbar = tqdm(self.train_loader, desc=f"Epoch {epoch} [Train]")
        for batch_idx, (X, y) in enumerate(pbar):
            X, y = X.to(self.device), y.to(self.device)

            # 前向传播
            self.optimizer.zero_grad()
            output = self.model(X)
            loss = self.criterion(output, y)

            # 反向传播
            loss.backward()
            self.optimizer.step()

            # 统计
            total_loss += loss.item()

            # 计算准确率（回归任务用方向准确率）
            pred_direction = (output > 0).float()
            true_direction = (y > 0).float()
            correct = (pred_direction == true_direction).sum().item()
            total_correct += correct
            total_samples += y.size(0)

            # 更新进度条
            pbar.set_postfix({
                'loss': f'{loss.item():.4f}',
                'acc': f'{correct/y.size(0):.4f}'
            })

        avg_loss = total_loss / len(self.train_loader)
        avg_acc = total_correct / total_samples

        return avg_loss, avg_acc

    def validate(self, epoch: int) -> Tuple[float, float]:
        """
        验证模型

        参数:
            epoch: 当前epoch

        返回:
            (平均损失, 平均准确率)
        """
        self.model.eval()
        total_loss = 0.0
        total_correct = 0
        total_samples = 0

        with torch.no_grad():
            pbar = tqdm(self.val_loader, desc=f"Epoch {epoch} [Val]")
            for X, y in pbar:
                X, y = X.to(self.device), y.to(self.device)

                # 前向传播
                output = self.model(X)
                loss = self.criterion(output, y)

                # 统计
                total_loss += loss.item()

                # 计算准确率
                pred_direction = (output > 0).float()
                true_direction = (y > 0).float()
                correct = (pred_direction == true_direction).sum().item()
                total_correct += correct
                total_samples += y.size(0)

                # 更新进度条
                pbar.set_postfix({
                    'loss': f'{loss.item():.4f}',
                    'acc': f'{correct/y.size(0):.4f}'
                })

        avg_loss = total_loss / len(self.val_loader)
        avg_acc = total_correct / total_samples

        return avg_loss, avg_acc

    def test(self) -> Tuple[float, float]:
        """
        测试模型

        返回:
            (平均损失, 平均准确率)
        """
        if self.test_loader is None:
            logger.warning("测试数据加载器未提供")
            return 0.0, 0.0

        self.model.eval()
        total_loss = 0.0
        total_correct = 0
        total_samples = 0

        with torch.no_grad():
            pbar = tqdm(self.test_loader, desc="Testing")
            for X, y in pbar:
                X, y = X.to(self.device), y.to(self.device)

                # 前向传播
                output = self.model(X)
                loss = self.criterion(output, y)

                # 统计
                total_loss += loss.item()

                # 计算准确率
                pred_direction = (output > 0).float()
                true_direction = (y > 0).float()
                correct = (pred_direction == true_direction).sum().item()
                total_correct += correct
                total_samples += y.size(0)

                # 更新进度条
                pbar.set_postfix({
                    'loss': f'{loss.item():.4f}',
                    'acc': f'{correct/y.size(0):.4f}'
                })

        avg_loss = total_loss / len(self.test_loader)
        avg_acc = total_correct / total_samples

        return avg_loss, avg_acc

    def train(self,
              n_epochs: int,
              early_stopping: Optional[EarlyStopping] = None,
              lr_scheduler: Optional[LearningRateScheduler] = None,
              save_best: bool = True,
              save_every: int = 0) -> Dict:
        """
        训练模型

        参数:
            n_epochs: 训练轮数
            early_stopping: 早停策略
            lr_scheduler: 学习率调度器
            save_best: 是否保存最佳模型
            save_every: 每隔多少epoch保存一次（0表示不保存）

        返回:
            训练历史
        """
        logger.info("=" * 80)
        logger.info("开始训练")
        logger.info(f"训练轮数: {n_epochs}")
        logger.info(f"早停: {early_stopping is not None}")
        logger.info(f"学习率调度: {lr_scheduler is not None}")
        logger.info("=" * 80)

        for epoch in range(1, n_epochs + 1):
            # 训练
            train_loss, train_acc = self.train_epoch(epoch)

            # 验证
            val_loss, val_acc = self.validate(epoch)

            # 记录历史
            self.history['train_loss'].append(train_loss)
            self.history['val_loss'].append(val_loss)
            self.history['train_acc'].append(train_acc)
            self.history['val_acc'].append(val_acc)
            self.history['learning_rate'].append(
                self.optimizer.param_groups[0]['lr']
            )

            # 打印信息
            logger.info(
                f"Epoch {epoch}/{n_epochs} - "
                f"Train Loss: {train_loss:.4f}, Train Acc: {train_acc:.4f} - "
                f"Val Loss: {val_loss:.4f}, Val Acc: {val_acc:.4f}"
            )

            # 保存最佳模型
            if save_best and val_loss < self.best_val_loss:
                self.best_val_loss = val_loss
                self.best_epoch = epoch
                self.save_checkpoint('best_model.pth', epoch, val_loss, val_acc)
                logger.info(f"保存最佳模型 (Val Loss: {val_loss:.4f})")

            # 定期保存
            if save_every > 0 and epoch % save_every == 0:
                self.save_checkpoint(f'checkpoint_epoch_{epoch}.pth', epoch, val_loss, val_acc)

            # 学习率调度
            if lr_scheduler:
                lr_scheduler.step(val_loss)

            # 早停
            if early_stopping:
                if early_stopping(val_loss):
                    logger.info(f"早停触发，停止训练")
                    break

        # 保存训练历史
        self.save_history()

        logger.info("=" * 80)
        logger.info("训练完成")
        logger.info(f"最佳Epoch: {self.best_epoch}")
        logger.info(f"最佳验证损失: {self.best_val_loss:.4f}")
        logger.info("=" * 80)

        return self.history

    def save_checkpoint(self, filename: str, epoch: int, val_loss: float, val_acc: float):
        """保存检查点"""
        checkpoint = {
            'epoch': epoch,
            'model_state_dict': self.model.state_dict(),
            'optimizer_state_dict': self.optimizer.state_dict(),
            'val_loss': val_loss,
            'val_acc': val_acc,
            'history': self.history
        }

        save_path = self.save_dir / filename
        torch.save(checkpoint, save_path)
        logger.info(f"检查点已保存: {save_path}")

    def load_checkpoint(self, filename: str) -> Dict:
        """加载检查点"""
        load_path = self.save_dir / filename

        if not load_path.exists():
            raise FileNotFoundError(f"检查点不存在: {load_path}")

        checkpoint = torch.load(load_path, map_location=self.device, weights_only=True)

        self.model.load_state_dict(checkpoint['model_state_dict'])
        self.optimizer.load_state_dict(checkpoint['optimizer_state_dict'])
        self.history = checkpoint.get('history', self.history)

        logger.info(f"检查点已加载: {load_path}")
        logger.info(f"Epoch: {checkpoint['epoch']}, Val Loss: {checkpoint['val_loss']:.4f}")

        return checkpoint

    def save_history(self):
        """保存训练历史"""
        history_path = self.log_dir / 'training_history.json'

        with open(history_path, 'w') as f:
            json.dump(self.history, f, indent=4)

        logger.info(f"训练历史已保存: {history_path}")

    def load_history(self):
        """加载训练历史"""
        history_path = self.log_dir / 'training_history.json'

        if not history_path.exists():
            logger.warning(f"训练历史不存在: {history_path}")
            return

        with open(history_path, 'r') as f:
            self.history = json.load(f)

        logger.info(f"训练历史已加载: {history_path}")

    def get_summary(self) -> Dict:
        """获取训练摘要"""
        if not self.history['train_loss']:
            return {}

        summary = {
            'total_epochs': len(self.history['train_loss']),
            'best_epoch': self.best_epoch,
            'best_val_loss': self.best_val_loss,
            'final_train_loss': self.history['train_loss'][-1],
            'final_val_loss': self.history['val_loss'][-1],
            'final_train_acc': self.history['train_acc'][-1],
            'final_val_acc': self.history['val_acc'][-1],
            'best_val_acc': max(self.history['val_acc']) if self.history['val_acc'] else 0.0
        }

        return summary


def create_trainer(model: nn.Module,
                  train_loader: DataLoader,
                  val_loader: DataLoader,
                  test_loader: Optional[DataLoader] = None,
                  learning_rate: float = 0.001,
                  weight_decay: float = 1e-5,
                  device: str = 'cpu') -> Trainer:
    """
    创建训练器

    参数:
        model: 模型
        train_loader: 训练数据加载器
        val_loader: 验证数据加载器
        test_loader: 测试数据加载器
        learning_rate: 学习率
        weight_decay: 权重衰减
        device: 设备

    返回:
        训练器实例
    """
    # 损失函数
    criterion = nn.MSELoss()

    # 优化器
    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=learning_rate,
        weight_decay=weight_decay
    )

    # 创建训练器
    trainer = Trainer(
        model=model,
        train_loader=train_loader,
        val_loader=val_loader,
        test_loader=test_loader,
        criterion=criterion,
        optimizer=optimizer,
        device=device
    )

    return trainer


if __name__ == '__main__':
    # 测试训练器
    logging.basicConfig(level=logging.INFO)

    print("训练器模块测试")
    print("=" * 80)

    # 创建简单模型
    model = nn.Sequential(
        nn.Linear(10, 64),
        nn.ReLU(),
        nn.Linear(64, 1)
    )

    # 创建模拟数据
    from torch.utils.data import TensorDataset

    X_train = torch.randn(100, 10)
    y_train = torch.randn(100, 1)
    X_val = torch.randn(20, 10)
    y_val = torch.randn(20, 1)

    train_dataset = TensorDataset(X_train, y_train)
    val_dataset = TensorDataset(X_val, y_val)

    train_loader = DataLoader(train_dataset, batch_size=16, shuffle=True)
    val_loader = DataLoader(val_dataset, batch_size=16)

    # 创建训练器
    trainer = create_trainer(model, train_loader, val_loader)

    # 训练
    early_stopping = EarlyStopping(patience=3)
    history = trainer.train(n_epochs=5, early_stopping=early_stopping)

    # 打印摘要
    summary = trainer.get_summary()
    print("\n训练摘要:")
    for key, value in summary.items():
        print(f"  {key}: {value}")

    print("\n训练器测试完成")
