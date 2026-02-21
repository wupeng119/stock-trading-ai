"""
文件: src/training/hyperparameter_tuner.py
目标: 超参数自动调优
要求: 使用Optuna进行贝叶斯优化，支持早停
版本: v1.0
"""

import optuna
from optuna.trial import Trial
import torch
import torch.nn as nn
from torch.utils.data import DataLoader
import numpy as np
from typing import Dict, Optional, Callable
import logging
from pathlib import Path
import json

logger = logging.getLogger(__name__)


class HyperparameterTuner:
    """超参数调优器"""

    def __init__(self,
                 model_builder: Callable,
                 train_loader: DataLoader,
                 val_loader: DataLoader,
                 device: str = 'cpu',
                 n_trials: int = 50,
                 timeout: Optional[int] = None,
                 study_name: str = 'lstm_transformer_tuning'):
        """
        初始化超参数调优器

        参数:
            model_builder: 模型构建函数
            train_loader: 训练数据加载器
            val_loader: 验证数据加载器
            device: 设备 ('cpu' 或 'cuda')
            n_trials: 试验次数
            timeout: 超时时间（秒）
            study_name: 研究名称
        """
        self.model_builder = model_builder
        self.train_loader = train_loader
        self.val_loader = val_loader
        self.device = device
        self.n_trials = n_trials
        self.timeout = timeout
        self.study_name = study_name

        logger.info("=" * 80)
        logger.info("初始化超参数调优器")
        logger.info(f"试验次数: {n_trials}")
        logger.info(f"设备: {device}")
        logger.info("=" * 80)

    def objective(self, trial: Trial) -> float:
        """
        优化目标函数

        参数:
            trial: Optuna试验对象

        返回:
            验证损失
        """
        # 定义超参数搜索空间
        params = {
            # 模型参数
            'd_model': trial.suggest_categorical('d_model', [128, 256, 512]),
            'num_heads': trial.suggest_categorical('num_heads', [4, 8, 16]),
            'num_layers': trial.suggest_int('num_layers', 2, 6),
            'd_ff': trial.suggest_categorical('d_ff', [512, 1024, 2048]),
            'lstm_hidden_dim': trial.suggest_categorical('lstm_hidden_dim', [64, 128, 256]),
            'lstm_num_layers': trial.suggest_int('lstm_num_layers', 1, 3),
            'dropout': trial.suggest_float('dropout', 0.1, 0.5),

            # 训练参数
            'learning_rate': trial.suggest_loguniform('learning_rate', 1e-5, 1e-2),
            'weight_decay': trial.suggest_loguniform('weight_decay', 1e-6, 1e-3),
            'batch_size': trial.suggest_categorical('batch_size', [16, 32, 64]),
        }

        # 构建模型
        model = self.model_builder(params)
        model = model.to(self.device)

        # 定义优化器和损失函数
        optimizer = torch.optim.Adam(
            model.parameters(),
            lr=params['learning_rate'],
            weight_decay=params['weight_decay']
        )
        criterion = nn.MSELoss()

        # 训练模型（少量epoch用于快速评估）
        n_epochs = 10
        best_val_loss = float('inf')
        patience = 3
        patience_counter = 0

        for epoch in range(n_epochs):
            # 训练
            model.train()
            train_loss = 0.0
            for X, y in self.train_loader:
                X, y = X.to(self.device), y.to(self.device)

                optimizer.zero_grad()
                output = model(X)
                loss = criterion(output, y)
                loss.backward()
                optimizer.step()

                train_loss += loss.item()

            train_loss /= len(self.train_loader)

            # 验证
            model.eval()
            val_loss = 0.0
            with torch.no_grad():
                for X, y in self.val_loader:
                    X, y = X.to(self.device), y.to(self.device)
                    output = model(X)
                    loss = criterion(output, y)
                    val_loss += loss.item()

            val_loss /= len(self.val_loader)

            # 早停
            if val_loss < best_val_loss:
                best_val_loss = val_loss
                patience_counter = 0
            else:
                patience_counter += 1
                if patience_counter >= patience:
                    break

            # 报告中间结果
            trial.report(val_loss, epoch)

            # 处理剪枝
            if trial.should_prune():
                raise optuna.TrialPruned()

        return best_val_loss

    def tune(self) -> Dict:
        """
        执行超参数调优

        返回:
            最佳超参数字典
        """
        # 创建研究
        study = optuna.create_study(
            study_name=self.study_name,
            direction='minimize',
            pruner=optuna.pruners.MedianPruner(n_startup_trials=5, n_warmup_steps=3)
        )

        # 执行优化
        logger.info("开始超参数调优...")
        study.optimize(
            self.objective,
            n_trials=self.n_trials,
            timeout=self.timeout,
            show_progress_bar=True
        )

        # 获取最佳参数
        best_params = study.best_params
        best_value = study.best_value

        logger.info("=" * 80)
        logger.info("超参数调优完成")
        logger.info(f"最佳验证损失: {best_value:.6f}")
        logger.info("最佳超参数:")
        for key, value in best_params.items():
            logger.info(f"  {key}: {value}")
        logger.info("=" * 80)

        # 保存结果
        self._save_results(study, best_params, best_value)

        return best_params

    def _save_results(self, study: optuna.Study, best_params: Dict, best_value: float):
        """保存调优结果"""
        results_dir = Path('results/hyperparameter_tuning')
        results_dir.mkdir(parents=True, exist_ok=True)

        # 保存最佳参数
        with open(results_dir / 'best_params.json', 'w') as f:
            json.dump(best_params, f, indent=4)

        # 保存研究历史
        df = study.trials_dataframe()
        df.to_csv(results_dir / 'trials_history.csv', index=False)

        logger.info(f"调优结果已保存到: {results_dir}")


class EarlyStopping:
    """早停策略"""

    def __init__(self,
                 patience: int = 10,
                 min_delta: float = 0.0,
                 mode: str = 'min'):
        """
        初始化早停

        参数:
            patience: 容忍轮数
            min_delta: 最小改进量
            mode: 'min'表示越小越好，'max'表示越大越好
        """
        self.patience = patience
        self.min_delta = min_delta
        self.mode = mode
        self.counter = 0
        self.best_score = None
        self.early_stop = False

    def __call__(self, score: float) -> bool:
        """
        检查是否应该早停

        参数:
            score: 当前分数

        返回:
            是否应该早停
        """
        if self.best_score is None:
            self.best_score = score
            return False

        if self.mode == 'min':
            improved = score < (self.best_score - self.min_delta)
        else:
            improved = score > (self.best_score + self.min_delta)

        if improved:
            self.best_score = score
            self.counter = 0
        else:
            self.counter += 1
            if self.counter >= self.patience:
                self.early_stop = True
                logger.info(f"早停触发！已等待{self.patience}轮无改进")
                return True

        return False


class LearningRateScheduler:
    """学习率调度器"""

    def __init__(self,
                 optimizer: torch.optim.Optimizer,
                 mode: str = 'min',
                 factor: float = 0.5,
                 patience: int = 5,
                 min_lr: float = 1e-6):
        """
        初始化学习率调度器

        参数:
            optimizer: 优化器
            mode: 'min'表示越小越好，'max'表示越大越好
            factor: 学习率衰减因子
            patience: 容忍轮数
            min_lr: 最小学习率
        """
        self.optimizer = optimizer
        self.mode = mode
        self.factor = factor
        self.patience = patience
        self.min_lr = min_lr
        self.counter = 0
        self.best_score = None

    def step(self, score: float):
        """
        更新学习率

        参数:
            score: 当前分数
        """
        if self.best_score is None:
            self.best_score = score
            return

        if self.mode == 'min':
            improved = score < self.best_score
        else:
            improved = score > self.best_score

        if improved:
            self.best_score = score
            self.counter = 0
        else:
            self.counter += 1
            if self.counter >= self.patience:
                self._reduce_lr()
                self.counter = 0

    def _reduce_lr(self):
        """降低学习率"""
        for param_group in self.optimizer.param_groups:
            old_lr = param_group['lr']
            new_lr = max(old_lr * self.factor, self.min_lr)
            param_group['lr'] = new_lr
            if new_lr < old_lr:
                logger.info(f"学习率降低: {old_lr:.6f} -> {new_lr:.6f}")


def suggest_hyperparameters(trial: Trial) -> Dict:
    """
    建议超参数（用于Optuna）

    参数:
        trial: Optuna试验对象

    返回:
        超参数字典
    """
    return {
        # 模型架构
        'd_model': trial.suggest_categorical('d_model', [128, 256, 512]),
        'num_heads': trial.suggest_categorical('num_heads', [4, 8, 16]),
        'num_layers': trial.suggest_int('num_layers', 2, 6),
        'd_ff': trial.suggest_categorical('d_ff', [512, 1024, 2048]),
        'lstm_hidden_dim': trial.suggest_categorical('lstm_hidden_dim', [64, 128, 256]),
        'lstm_num_layers': trial.suggest_int('lstm_num_layers', 1, 3),
        'dropout': trial.suggest_float('dropout', 0.1, 0.5),

        # 训练参数
        'learning_rate': trial.suggest_loguniform('learning_rate', 1e-5, 1e-2),
        'weight_decay': trial.suggest_loguniform('weight_decay', 1e-6, 1e-3),
        'batch_size': trial.suggest_categorical('batch_size', [16, 32, 64]),

        # 优化器
        'optimizer': trial.suggest_categorical('optimizer', ['adam', 'adamw', 'sgd']),
        'momentum': trial.suggest_float('momentum', 0.8, 0.99) if trial.params.get('optimizer') == 'sgd' else 0.9,
    }


if __name__ == '__main__':
    # 测试超参数调优
    logging.basicConfig(level=logging.INFO)

    print("超参数调优模块测试")
    print("=" * 80)

    # 测试早停
    print("\n测试早停:")
    early_stopping = EarlyStopping(patience=3, min_delta=0.01)

    scores = [1.0, 0.9, 0.85, 0.84, 0.83, 0.82, 0.81]
    for i, score in enumerate(scores):
        should_stop = early_stopping(score)
        print(f"Epoch {i+1}: score={score:.2f}, counter={early_stopping.counter}, stop={should_stop}")
        if should_stop:
            break

    print("\n早停测试完成")
