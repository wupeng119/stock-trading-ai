"""
量化交易系统 - 超参数优化模块
使用贝叶斯优化和网格搜索优化模型超参数

功能:
1. 贝叶斯优化
2. 网格搜索
3. 随机搜索
4. 自动调参
"""

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from sklearn.model_selection import ParameterGrid
from typing import Dict, List, Callable
import json
from pathlib import Path

from utils import logger


class HyperparameterOptimizer:
    """超参数优化器"""

    def __init__(self, model_builder: Callable, train_loader: DataLoader,
                 val_loader: DataLoader, device='cpu'):
        """
        model_builder: 模型构建函数，接受超参数字典，返回模型
        train_loader: 训练数据加载器
        val_loader: 验证数据加载器
        """
        self.model_builder = model_builder
        self.train_loader = train_loader
        self.val_loader = val_loader
        self.device = device
        self.best_params = None
        self.best_score = -np.inf
        self.history = []
        logger.info("超参数优化器初始化")

    def grid_search(self, param_grid: Dict[str, List], epochs: int = 20,
                   metric: str = 'accuracy') -> Dict:
        """网格搜索"""
        logger.info(f"开始网格搜索，参数空间大小: {self._grid_size(param_grid)}")

        grid = ParameterGrid(param_grid)
        total = len(grid)

        for i, params in enumerate(grid, 1):
            logger.info(f"[{i}/{total}] 测试参数: {params}")

            try:
                score = self._evaluate_params(params, epochs, metric)
                self.history.append({'params': params, 'score': score})

                if score > self.best_score:
                    self.best_score = score
                    self.best_params = params
                    logger.info(f"  ✓ 新最佳分数: {score:.4f}")
                else:
                    logger.info(f"  分数: {score:.4f}")

            except Exception as e:
                logger.error(f"  参数评估失败: {e}")
                continue

        logger.info(f"网格搜索完成！最佳分数: {self.best_score:.4f}")
        logger.info(f"最佳参数: {self.best_params}")

        return {
            'best_params': self.best_params,
            'best_score': self.best_score,
            'history': self.history
        }

    def random_search(self, param_distributions: Dict, n_iter: int = 20,
                     epochs: int = 20, metric: str = 'accuracy') -> Dict:
        """随机搜索"""
        logger.info(f"开始随机搜索，迭代次数: {n_iter}")

        for i in range(n_iter):
            # 随机采样参数
            params = self._sample_params(param_distributions)
            logger.info(f"[{i+1}/{n_iter}] 测试参数: {params}")

            try:
                score = self._evaluate_params(params, epochs, metric)
                self.history.append({'params': params, 'score': score})

                if score > self.best_score:
                    self.best_score = score
                    self.best_params = params
                    logger.info(f"  ✓ 新最佳分数: {score:.4f}")
                else:
                    logger.info(f"  分数: {score:.4f}")

            except Exception as e:
                logger.error(f"  参数评估失败: {e}")
                continue

        logger.info(f"随机搜索完成！最佳分数: {self.best_score:.4f}")
        logger.info(f"最佳参数: {self.best_params}")

        return {
            'best_params': self.best_params,
            'best_score': self.best_score,
            'history': self.history
        }

    def bayesian_optimization(self, param_space: Dict, n_iter: int = 30,
                             epochs: int = 20, metric: str = 'accuracy') -> Dict:
        """贝叶斯优化（简化版）"""
        logger.info(f"开始贝叶斯优化，迭代次数: {n_iter}")

        # 初始随机采样
        n_random = min(5, n_iter // 3)
        logger.info(f"初始随机采样: {n_random} 次")

        for i in range(n_random):
            params = self._sample_params(param_space)
            score = self._evaluate_params(params, epochs, metric)
            self.history.append({'params': params, 'score': score})

            if score > self.best_score:
                self.best_score = score
                self.best_params = params

        # 基于历史的优化采样
        logger.info("开始基于历史的优化采样...")
        for i in range(n_random, n_iter):
            # 简化版：在最佳参数附近采样
            params = self._sample_near_best(param_space, self.best_params)
            logger.info(f"[{i+1}/{n_iter}] 测试参数: {params}")

            try:
                score = self._evaluate_params(params, epochs, metric)
                self.history.append({'params': params, 'score': score})

                if score > self.best_score:
                    self.best_score = score
                    self.best_params = params
                    logger.info(f"  ✓ 新最佳分数: {score:.4f}")
                else:
                    logger.info(f"  分数: {score:.4f}")

            except Exception as e:
                logger.error(f"  参数评估失败: {e}")
                continue

        logger.info(f"贝叶斯优化完成！最佳分数: {self.best_score:.4f}")
        logger.info(f"最佳参数: {self.best_params}")

        return {
            'best_params': self.best_params,
            'best_score': self.best_score,
            'history': self.history
        }

    def _evaluate_params(self, params: Dict, epochs: int, metric: str) -> float:
        """评估一组超参数"""
        # 构建模型
        model = self.model_builder(params).to(self.device)
        optimizer = torch.optim.Adam(model.parameters(), lr=params.get('lr', 0.001))
        criterion = nn.BCEWithLogitsLoss()

        # 训练
        model.train()
        for epoch in range(epochs):
            for batch_x, batch_y in self.train_loader:
                batch_x = batch_x.to(self.device)
                batch_y = batch_y.to(self.device).float()

                optimizer.zero_grad()
                output = model(batch_x).squeeze()
                loss = criterion(output, batch_y)
                loss.backward()
                optimizer.step()

        # 评估
        model.eval()
        correct = 0
        total = 0

        with torch.no_grad():
            for batch_x, batch_y in self.val_loader:
                batch_x = batch_x.to(self.device)
                batch_y = batch_y.to(self.device)

                output = model(batch_x).squeeze()
                pred = (torch.sigmoid(output) > 0.5).long()
                correct += (pred == batch_y).sum().item()
                total += batch_y.size(0)

        accuracy = correct / total if total > 0 else 0
        return accuracy

    def _sample_params(self, param_distributions: Dict) -> Dict:
        """从参数分布中随机采样"""
        params = {}
        for key, dist in param_distributions.items():
            if isinstance(dist, list):
                params[key] = np.random.choice(dist)
            elif isinstance(dist, tuple) and len(dist) == 2:
                # (min, max) 范围
                if isinstance(dist[0], int):
                    params[key] = np.random.randint(dist[0], dist[1] + 1)
                else:
                    params[key] = np.random.uniform(dist[0], dist[1])
            else:
                params[key] = dist
        return params

    def _sample_near_best(self, param_space: Dict, best_params: Dict,
                         noise_scale: float = 0.2) -> Dict:
        """在最佳参数附近采样"""
        params = {}
        for key, dist in param_space.items():
            best_val = best_params.get(key)

            if isinstance(dist, list):
                # 离散值：有80%概率选择最佳值，20%随机
                if np.random.random() < 0.8:
                    params[key] = best_val
                else:
                    params[key] = np.random.choice(dist)

            elif isinstance(dist, tuple) and len(dist) == 2:
                # 连续值：在最佳值附近添加噪声
                if best_val is not None:
                    range_size = dist[1] - dist[0]
                    noise = np.random.normal(0, noise_scale * range_size)
                    new_val = best_val + noise
                    new_val = np.clip(new_val, dist[0], dist[1])

                    if isinstance(dist[0], int):
                        params[key] = int(round(new_val))
                    else:
                        params[key] = new_val
                else:
                    params[key] = self._sample_params({key: dist})[key]
            else:
                params[key] = dist

        return params

    def _grid_size(self, param_grid: Dict) -> int:
        """计算网格大小"""
        size = 1
        for values in param_grid.values():
            if isinstance(values, list):
                size *= len(values)
        return size

    def save_results(self, save_path: str):
        """保存优化结果"""
        results = {
            'best_params': self.best_params,
            'best_score': float(self.best_score),
            'history': [
                {
                    'params': h['params'],
                    'score': float(h['score'])
                }
                for h in self.history
            ]
        }

        with open(save_path, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)

        logger.info(f"优化结果已保存到 {save_path}")


class AutoTuner:
    """自动调参器 - 为常见模型提供默认参数空间"""

    @staticmethod
    def get_lstm_param_space() -> Dict:
        """LSTM 参数空间"""
        return {
            'hidden_dim': [64, 128, 256],
            'num_layers': [1, 2, 3],
            'dropout': [0.1, 0.2, 0.3, 0.4],
            'lr': [0.0001, 0.0005, 0.001, 0.005],
            'bidirectional': [True, False]
        }

    @staticmethod
    def get_transformer_param_space() -> Dict:
        """Transformer 参数空间"""
        return {
            'd_model': [64, 128, 256],
            'nhead': [2, 4, 8],
            'num_layers': [1, 2, 3, 4],
            'dim_feedforward': [128, 256, 512],
            'dropout': [0.1, 0.2, 0.3],
            'lr': [0.0001, 0.0005, 0.001]
        }

    @staticmethod
    def get_dnn_param_space() -> Dict:
        """DNN 参数空间"""
        return {
            'hidden_dims': [[128, 64], [256, 128], [512, 256, 128]],
            'dropout': [0.2, 0.3, 0.4, 0.5],
            'activation': ['relu', 'leaky_relu', 'elu'],
            'lr': [0.0001, 0.0005, 0.001, 0.005],
            'batch_norm': [True, False]
        }

    @staticmethod
    def get_rl_param_space() -> Dict:
        """强化学习参数空间"""
        return {
            'hidden_dim': [64, 128, 256],
            'lr': [0.0001, 0.0005, 0.001],
            'gamma': [0.95, 0.99, 0.995],
            'epsilon_start': [1.0],
            'epsilon_end': [0.01, 0.05, 0.1],
            'epsilon_decay': [0.995, 0.997, 0.999],
            'batch_size': [32, 64, 128],
            'buffer_size': [5000, 10000, 20000]
        }


# 使用示例
if __name__ == '__main__':
    print("超参数优化模块")
    print("=" * 60)

    # 示例：LSTM 参数空间
    lstm_space = AutoTuner.get_lstm_param_space()
    print("\nLSTM 参数空间:")
    for key, values in lstm_space.items():
        print(f"  {key}: {values}")

    # 示例：Transformer 参数空间
    transformer_space = AutoTuner.get_transformer_param_space()
    print("\nTransformer 参数空间:")
    for key, values in transformer_space.items():
        print(f"  {key}: {values}")
