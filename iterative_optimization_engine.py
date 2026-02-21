"""
迭代优化引擎
Iterative Optimization Engine

功能：
1. 协调所有训练和优化流程
2. 管理迭代循环（7x24小时持续运行）
3. 记录优化历史
4. 后台服务管理
"""

import os
import sys
import time
import json
import logging
import shutil
import tarfile
from datetime import datetime
from typing import Dict, List, Tuple, Optional
import pandas as pd
import numpy as np

# 添加项目路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from unified_model_trainer import UnifiedModelTrainer
from intelligent_feature_optimizer import IntelligentFeatureOptimizer

logger = logging.getLogger(__name__)


class IterativeOptimizationEngine:
    """迭代优化引擎"""

    def __init__(self, config_path: str = "config/iterative_optimization_config.json"):
        """
        初始化引擎

        Args:
            config_path: 配置文件路径
        """
        # 加载配置
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = json.load(f)

        # 初始化组件
        self.trainer = UnifiedModelTrainer(self.config)
        self.optimizer = IntelligentFeatureOptimizer(self.config)

        # 运行模式
        self.mode = self.config.get('mode', 'continuous')
        self.continuous_settings = self.config.get('continuous_settings', {})
        self.iteration_interval_hours = self.continuous_settings.get('iteration_interval_hours', 6)
        self.auto_restart_on_error = self.continuous_settings.get('auto_restart_on_error', True)
        self.error_retry_delay_minutes = self.continuous_settings.get('error_retry_delay_minutes', 60)

        # 存储设置
        self.storage_config = self.config.get('storage', {})
        self.save_all_iterations = self.storage_config.get('save_all_iterations', True)
        self.compress_old_models = self.storage_config.get('compress_old_models', True)
        self.compress_after_iterations = self.storage_config.get('compress_after_iterations', 5)

        # 目录
        self.iterations_dir = "data/iterations"
        self.history_dir = "data/optimization_history"
        self.reports_dir = "reports"

        # 创建目录
        os.makedirs(self.iterations_dir, exist_ok=True)
        os.makedirs(self.history_dir, exist_ok=True)
        os.makedirs(self.reports_dir, exist_ok=True)

        # 状态
        self.current_iteration = 0
        self.best_performance = 0.0
        self.best_iteration = 0
        self.optimization_history = []
        self.last_iteration_time = 0

        # 停止信号文件
        self.stop_signal_file = "data/stop_signal.txt"

        logger.info("="*60)
        logger.info("迭代优化引擎初始化完成")
        logger.info(f"  - 运行模式: {self.mode}")
        logger.info(f"  - 迭代间隔: {self.iteration_interval_hours} 小时")
        logger.info(f"  - 自动重启: {self.auto_restart_on_error}")
        logger.info("="*60)

    def load_data(self) -> Tuple[pd.DataFrame, pd.Series, List[str]]:
        """
        加载数据和特征

        Returns:
            (特征数据, 标签数据, 特征名称列表)
        """
        logger.info("加载数据...")

        try:
            # 尝试加载现有的特征数据
            feature_file = os.path.join(self.history_dir, "current_features.csv")
            if os.path.exists(feature_file):
                logger.info(f"从 {feature_file} 加载特征数据")
                df = pd.read_csv(feature_file)
                feature_names = [col for col in df.columns if col != 'label']
                X = df[feature_names]
                y = df['label']
                logger.info(f"加载完成: {len(X)} 样本, {len(feature_names)} 特征")
                return X, y, feature_names

            # 如果没有现有数据，使用fast_data_loader加载
            logger.info("使用FastDataLoader加载本地数据...")
            from fast_data_loader import FastDataLoader

            loader = FastDataLoader()
            df = loader.load_sample_data(sample_size=10000)  # 加载样本数据

            # 提取特征
            logger.info("提取31个特征...")
            from src.feature_engine.feature_fusion import FeatureFusion

            fusion = FeatureFusion()
            X, y = fusion.extract_features(df)

            feature_names = X.columns.tolist()

            # 保存特征数据
            df_save = X.copy()
            df_save['label'] = y
            df_save.to_csv(feature_file, index=False)
            logger.info(f"特征数据已保存到 {feature_file}")

            logger.info(f"数据加载完成: {len(X)} 样本, {len(feature_names)} 特征")
            return X, y, feature_names

        except Exception as e:
            logger.error(f"数据加载失败: {e}")
            # 返回模拟数据用于测试
            logger.warning("使用模拟数据进行测试...")
            np.random.seed(42)
            n_samples = 5000
            n_features = 31

            X = pd.DataFrame(
                np.random.randn(n_samples, n_features),
                columns=[f"feature_{i}" for i in range(n_features)]
            )
            y = pd.Series(np.random.randint(0, 2, n_samples), name='label')
            feature_names = X.columns.tolist()

            return X, y, feature_names

    def evaluate_models(self, metrics: Dict) -> float:
        """
        评估模型性能

        Args:
            metrics: 所有模型的性能指标

        Returns:
            平均性能分数
        """
        if not metrics:
            return 0.0

        # 计算平均准确率
        accuracies = [m.get('accuracy', 0) for m in metrics.values()]
        avg_accuracy = np.mean(accuracies) if accuracies else 0.0

        # 计算平均AUC
        aucs = [m.get('auc', 0) for m in metrics.values()]
        avg_auc = np.mean(aucs) if aucs else 0.0

        # 综合分数（准确率和AUC的平均）
        performance = (avg_accuracy + avg_auc) / 2

        logger.info(f"模型评估结果:")
        logger.info(f"  - 平均准确率: {avg_accuracy:.4f}")
        logger.info(f"  - 平均AUC: {avg_auc:.4f}")
        logger.info(f"  - 综合性能: {performance:.4f}")

        return performance

    def save_iteration_models(
        self,
        models: Dict,
        metrics: Dict,
        iteration: int
    ):
        """
        保存迭代模型

        Args:
            models: 模型字典
            metrics: 性能指标字典
            iteration: 迭代次数
        """
        if not self.save_all_iterations:
            return

        self.trainer.save_models(models, metrics, iteration, self.iterations_dir)

    def mark_as_best_iteration(self, iteration: int):
        """
        标记最佳迭代

        Args:
            iteration: 迭代次数
        """
        best_file = os.path.join(self.iterations_dir, "best_iteration.txt")
        with open(best_file, 'w') as f:
            f.write(str(iteration))

        logger.info(f"迭代 {iteration} 已标记为最佳迭代")

    def compress_old_models(self, iteration: int):
        """
        压缩旧模型

        Args:
            iteration: 要压缩的迭代次数
        """
        if not self.compress_old_models:
            return

        iter_dir = os.path.join(self.iterations_dir, f"iter_{iteration:03d}")
        if not os.path.exists(iter_dir):
            return

        # 检查是否已压缩
        tar_file = f"{iter_dir}.tar.gz"
        if os.path.exists(tar_file):
            return

        try:
            logger.info(f"压缩迭代 {iteration} 的模型...")

            # 创建压缩文件
            with tarfile.open(tar_file, "w:gz") as tar:
                tar.add(iter_dir, arcname=os.path.basename(iter_dir))

            # 删除原目录
            shutil.rmtree(iter_dir)

            logger.info(f"迭代 {iteration} 的模型已压缩: {tar_file}")

        except Exception as e:
            logger.error(f"压缩失败: {e}")

    def save_iteration_history(
        self,
        iteration: int,
        performance: float,
        features: List[str],
        metrics: Dict
    ):
        """
        保存迭代历史

        Args:
            iteration: 迭代次数
            performance: 性能分数
            features: 特征列表
            metrics: 性能指标
        """
        # 保存到历史列表
        history_entry = {
            'iteration': iteration,
            'timestamp': datetime.now().isoformat(),
            'performance': performance,
            'num_features': len(features),
            'metrics': metrics
        }
        self.optimization_history.append(history_entry)

        # 保存性能指标
        performance_file = os.path.join(
            self.history_dir,
            f"iteration_{iteration:03d}_performance.json"
        )
        with open(performance_file, 'w', encoding='utf-8') as f:
            json.dump(history_entry, f, indent=2, ensure_ascii=False)

        # 保存特征列表
        features_file = os.path.join(
            self.history_dir,
            f"iteration_{iteration:03d}_features.json"
        )
        with open(features_file, 'w', encoding='utf-8') as f:
            json.dump({
                'iteration': iteration,
                'num_features': len(features),
                'features': features
            }, f, indent=2, ensure_ascii=False)

        # 更新摘要
        self.save_optimization_summary()

        logger.info(f"迭代 {iteration} 的历史已保存")

    def save_optimization_summary(self):
        """保存优化摘要"""
        summary = {
            'total_iterations': len(self.optimization_history),
            'best_iteration': self.best_iteration,
            'best_performance': self.best_performance,
            'current_iteration': self.current_iteration,
            'history': self.optimization_history
        }

        summary_file = os.path.join(self.history_dir, "optimization_summary.json")
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)

    def generate_report(self, iteration: int, metrics: Dict, features: List[str]):
        """
        生成迭代报告

        Args:
            iteration: 迭代次数
            metrics: 性能指标
            features: 特征列表
        """
        report_file = os.path.join(self.reports_dir, f"iteration_{iteration:03d}_report.md")

        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(f"# 迭代 {iteration} 报告\n\n")
            f.write(f"**时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            f.write(f"## 特征信息\n\n")
            f.write(f"- 特征数量: {len(features)}\n")
            f.write(f"- 特征列表: {', '.join(features[:10])}...\n\n")
            f.write(f"## 模型性能\n\n")

            for model_name, model_metrics in metrics.items():
                f.write(f"### {model_name}\n\n")
                for metric_name, value in model_metrics.items():
                    f.write(f"- {metric_name}: {value:.4f}\n")
                f.write("\n")

        logger.info(f"报告已生成: {report_file}")

    def check_stop_signal(self) -> bool:
        """
        检查停止信号

        Returns:
            是否应该停止
        """
        return os.path.exists(self.stop_signal_file)

    def remove_stop_signal(self):
        """移除停止信号"""
        if os.path.exists(self.stop_signal_file):
            os.remove(self.stop_signal_file)
