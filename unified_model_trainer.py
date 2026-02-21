"""
统一模型训练器
Unified Model Trainer

功能：
1. 统一接口训练所有模型（DL + ML）
2. 并行训练加速
3. 模型保存和加载
"""

import os
import sys
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional
import logging
import pickle
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
import time

# 添加项目路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

logger = logging.getLogger(__name__)


class UnifiedModelTrainer:
    """统一模型训练器"""

    def __init__(self, config: Dict):
        """
        初始化训练器

        Args:
            config: 配置字典
        """
        self.config = config
        self.training_config = config.get('training', {})
        self.speed_priority = self.training_config.get('speed_priority', True)
        self.parallel_ml = self.training_config.get('parallel_ml', True)
        self.parallel_dl = self.training_config.get('parallel_dl', False)
        self.data_sampling_ratio = self.training_config.get('data_sampling_ratio', 0.7)
        self.batch_size = self.training_config.get('batch_size', 64)
        self.epochs_dl = self.training_config.get('epochs_dl', 30)
        self.early_stopping_patience = self.training_config.get('early_stopping_patience', 5)

        logger.info(f"统一模型训练器初始化完成")
        logger.info(f"  - 速度优先: {self.speed_priority}")
        logger.info(f"  - 并行训练ML: {self.parallel_ml}")
        logger.info(f"  - 数据采样率: {self.data_sampling_ratio}")

    def prepare_data(
        self,
        X: pd.DataFrame,
        y: pd.Series,
        test_size: float = 0.2,
        val_size: float = 0.1
    ) -> Tuple:
        """
        准备训练数据

        Args:
            X: 特征数据
            y: 标签数据
            test_size: 测试集比例
            val_size: 验证集比例

        Returns:
            (X_train, X_val, X_test, y_train, y_val, y_test)
        """
        from sklearn.model_selection import train_test_split

        # 速度优先：数据采样
        if self.speed_priority and self.data_sampling_ratio < 1.0:
            sample_size = int(len(X) * self.data_sampling_ratio)
            indices = np.random.choice(len(X), sample_size, replace=False)
            X = X.iloc[indices]
            y = y.iloc[indices]
            logger.info(f"数据采样: {len(X)} 样本 ({self.data_sampling_ratio:.0%})")

        # 划分数据集
        X_temp, X_test, y_temp, y_test = train_test_split(
            X, y, test_size=test_size, random_state=42, stratify=y
        )

        X_train, X_val, y_train, y_val = train_test_split(
            X_temp, y_temp, test_size=val_size/(1-test_size),
            random_state=42, stratify=y_temp
        )

        logger.info(f"数据划分完成:")
        logger.info(f"  - 训练集: {len(X_train)} 样本")
        logger.info(f"  - 验证集: {len(X_val)} 样本")
        logger.info(f"  - 测试集: {len(X_test)} 样本")

        return X_train, X_val, X_test, y_train, y_val, y_test

    def train_ml_model(
        self,
        model_name: str,
        X_train: pd.DataFrame,
        y_train: pd.Series,
        X_val: pd.DataFrame,
        y_val: pd.Series
    ) -> Tuple[object, Dict]:
        """
        训练机器学习模型

        Args:
            model_name: 模型名称 ('RandomForest' or 'GradientBoosting')
            X_train: 训练特征
            y_train: 训练标签
            X_val: 验证特征
            y_val: 验证标签

        Returns:
            (训练好的模型, 性能指标)
        """
        from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
        from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score

        logger.info(f"开始训练 {model_name}...")
        start_time = time.time()

        try:
            # 创建模型
            if model_name == 'RandomForest':
                model = RandomForestClassifier(
                    n_estimators=100,
                    max_depth=10,
                    random_state=42,
                    n_jobs=-1
                )
            elif model_name == 'GradientBoosting':
                model = GradientBoostingClassifier(
                    n_estimators=100,
                    max_depth=5,
                    learning_rate=0.1,
                    random_state=42
                )
            else:
                raise ValueError(f"未知的模型类型: {model_name}")

            # 训练模型
            model.fit(X_train, y_train)

            # 评估模型
            y_pred = model.predict(X_val)
            y_pred_proba = model.predict_proba(X_val)[:, 1]

            metrics = {
                'accuracy': float(accuracy_score(y_val, y_pred)),
                'precision': float(precision_score(y_val, y_pred, zero_division=0)),
                'recall': float(recall_score(y_val, y_pred, zero_division=0)),
                'f1': float(f1_score(y_val, y_pred, zero_division=0)),
                'auc': float(roc_auc_score(y_val, y_pred_proba))
            }

            training_time = time.time() - start_time
            logger.info(f"{model_name} 训练完成 ({training_time:.1f}秒)")
            logger.info(f"  - Accuracy: {metrics['accuracy']:.4f}")
            logger.info(f"  - AUC: {metrics['auc']:.4f}")

            return model, metrics

        except Exception as e:
            logger.error(f"{model_name} 训练失败: {e}")
            return None, {}

    def train_dl_model(
        self,
        model_name: str,
        X_train: pd.DataFrame,
        y_train: pd.Series,
        X_val: pd.DataFrame,
        y_val: pd.Series
    ) -> Tuple[object, Dict]:
        """
        训练深度学习模型

        Args:
            model_name: 模型名称 ('LSTM', 'Transformer', 'DNN')
            X_train: 训练特征
            y_train: 训练标签
            X_val: 验证特征
            y_val: 验证标签

        Returns:
            (训练好的模型, 性能指标)
        """
        logger.info(f"开始训练 {model_name}...")
        start_time = time.time()

        try:
            import tensorflow as tf
            from tensorflow import keras
            from tensorflow.keras import layers
            from sklearn.metrics import roc_auc_score

            # 转换为numpy数组
            X_train_np = X_train.values
            y_train_np = y_train.values
            X_val_np = X_val.values
            y_val_np = y_val.values

            input_dim = X_train_np.shape[1]

            # 创建模型
            if model_name == 'LSTM':
                # LSTM需要3D输入 (samples, timesteps, features)
                X_train_np = X_train_np.reshape((X_train_np.shape[0], 1, X_train_np.shape[1]))
                X_val_np = X_val_np.reshape((X_val_np.shape[0], 1, X_val_np.shape[1]))

                model = keras.Sequential([
                    layers.LSTM(64, input_shape=(1, input_dim), return_sequences=True),
                    layers.Dropout(0.3),
                    layers.LSTM(32),
                    layers.Dropout(0.3),
                    layers.Dense(16, activation='relu'),
                    layers.Dense(1, activation='sigmoid')
                ])

            elif model_name == 'Transformer':
                # Transformer需要3D输入
                X_train_np = X_train_np.reshape((X_train_np.shape[0], 1, X_train_np.shape[1]))
                X_val_np = X_val_np.reshape((X_val_np.shape[0], 1, X_val_np.shape[1]))

                inputs = layers.Input(shape=(1, input_dim))
                x = layers.MultiHeadAttention(num_heads=4, key_dim=input_dim)(inputs, inputs)
                x = layers.Dropout(0.3)(x)
                x = layers.LayerNormalization()(x)
                x = layers.Flatten()(x)
                x = layers.Dense(64, activation='relu')(x)
                x = layers.Dropout(0.3)(x)
                x = layers.Dense(32, activation='relu')(x)
                outputs = layers.Dense(1, activation='sigmoid')(x)
                model = keras.Model(inputs=inputs, outputs=outputs)

            elif model_name == 'DNN':
                model = keras.Sequential([
                    layers.Dense(128, activation='relu', input_shape=(input_dim,)),
                    layers.Dropout(0.3),
                    layers.Dense(64, activation='relu'),
                    layers.Dropout(0.3),
                    layers.Dense(32, activation='relu'),
                    layers.Dense(1, activation='sigmoid')
                ])

            else:
                raise ValueError(f"未知的模型类型: {model_name}")

            # 编译模型
            model.compile(
                optimizer='adam',
                loss='binary_crossentropy',
                metrics=['accuracy']
            )

            # 早停
            early_stopping = keras.callbacks.EarlyStopping(
                monitor='val_loss',
                patience=self.early_stopping_patience,
                restore_best_weights=True
            )

            # 训练模型
            history = model.fit(
                X_train_np, y_train_np,
                validation_data=(X_val_np, y_val_np),
                epochs=self.epochs_dl,
                batch_size=self.batch_size,
                callbacks=[early_stopping],
                verbose=0
            )

            # 评估模型
            y_pred_proba = model.predict(X_val_np, verbose=0).flatten()
            y_pred = (y_pred_proba > 0.5).astype(int)

            from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score

            metrics = {
                'accuracy': float(accuracy_score(y_val_np, y_pred)),
                'precision': float(precision_score(y_val_np, y_pred, zero_division=0)),
                'recall': float(recall_score(y_val_np, y_pred, zero_division=0)),
                'f1': float(f1_score(y_val_np, y_pred, zero_division=0)),
                'auc': float(roc_auc_score(y_val_np, y_pred_proba)),
                'loss': float(history.history['loss'][-1]),
                'val_loss': float(history.history['val_loss'][-1])
            }

            training_time = time.time() - start_time
            logger.info(f"{model_name} 训练完成 ({training_time:.1f}秒)")
            logger.info(f"  - Accuracy: {metrics['accuracy']:.4f}")
            logger.info(f"  - AUC: {metrics['auc']:.4f}")
            logger.info(f"  - Val Loss: {metrics['val_loss']:.4f}")

            return model, metrics

        except Exception as e:
            logger.error(f"{model_name} 训练失败: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return None, {}

    def train_all_models(
        self,
        X: pd.DataFrame,
        y: pd.Series
    ) -> Dict:
        """
        训练所有模型

        Args:
            X: 特征数据
            y: 标签数据

        Returns:
            所有模型和性能指标的字典
        """
        logger.info("="*60)
        logger.info("开始训练所有模型")
        logger.info("="*60)

        # 准备数据
        X_train, X_val, X_test, y_train, y_val, y_test = self.prepare_data(X, y)

        results = {
            'models': {},
            'metrics': {},
            'data': {
                'X_test': X_test,
                'y_test': y_test
            }
        }

        # 机器学习模型列表
        ml_models = ['RandomForest', 'GradientBoosting']

        # 深度学习模型列表
        dl_models = ['LSTM', 'Transformer', 'DNN']

        # 并行训练机器学习模型
        if self.parallel_ml:
            logger.info("并行训练机器学习模型...")
            with ThreadPoolExecutor(max_workers=len(ml_models)) as executor:
                future_to_model = {
                    executor.submit(
                        self.train_ml_model,
                        model_name,
                        X_train, y_train, X_val, y_val
                    ): model_name
                    for model_name in ml_models
                }

                for future in as_completed(future_to_model):
                    model_name = future_to_model[future]
                    try:
                        model, metrics = future.result()
                        if model is not None:
                            results['models'][model_name] = model
                            results['metrics'][model_name] = metrics
                    except Exception as e:
                        logger.error(f"{model_name} 训练异常: {e}")
        else:
            # 串行训练机器学习模型
            for model_name in ml_models:
                model, metrics = self.train_ml_model(
                    model_name, X_train, y_train, X_val, y_val
                )
                if model is not None:
                    results['models'][model_name] = model
                    results['metrics'][model_name] = metrics

        # 训练深度学习模型（通常串行，因为GPU资源限制）
        logger.info("训练深度学习模型...")
        for model_name in dl_models:
            model, metrics = self.train_dl_model(
                model_name, X_train, y_train, X_val, y_val
            )
            if model is not None:
                results['models'][model_name] = model
                results['metrics'][model_name] = metrics

        logger.info("="*60)
        logger.info(f"所有模型训练完成，成功训练 {len(results['models'])} 个模型")
        logger.info("="*60)

        return results

    def save_models(
        self,
        models: Dict,
        metrics: Dict,
        iteration: int,
        output_dir: str = "data/iterations"
    ):
        """
        保存模型

        Args:
            models: 模型字典
            metrics: 性能指标字典
            iteration: 迭代次数
            output_dir: 输出目录
        """
        iter_dir = os.path.join(output_dir, f"iter_{iteration:03d}")
        os.makedirs(iter_dir, exist_ok=True)

        logger.info(f"保存模型到 {iter_dir}...")

        # 保存机器学习模型
        for model_name, model in models.items():
            if model_name in ['RandomForest', 'GradientBoosting']:
                model_file = os.path.join(iter_dir, f"{model_name}.pkl")
                with open(model_file, 'wb') as f:
                    pickle.dump(model, f)
                logger.info(f"  - {model_name} 已保存")

        # 保存深度学习模型
        for model_name, model in models.items():
            if model_name in ['LSTM', 'Transformer', 'DNN']:
                model_file = os.path.join(iter_dir, f"{model_name}.h5")
                model.save(model_file)
                logger.info(f"  - {model_name} 已保存")

        # 保存性能指标
        info_file = os.path.join(iter_dir, "iteration_info.json")
        with open(info_file, 'w', encoding='utf-8') as f:
            json.dump({
                'iteration': iteration,
                'metrics': metrics,
                'num_models': len(models)
            }, f, indent=2, ensure_ascii=False)

        logger.info(f"迭代 {iteration} 的所有模型已保存")

    def load_models(
        self,
        iteration: int,
        input_dir: str = "data/iterations"
    ) -> Tuple[Dict, Dict]:
        """
        加载模型

        Args:
            iteration: 迭代次数
            input_dir: 输入目录

        Returns:
            (模型字典, 性能指标字典)
        """
        iter_dir = os.path.join(input_dir, f"iter_{iteration:03d}")

        if not os.path.exists(iter_dir):
            logger.error(f"迭代 {iteration} 的目录不存在: {iter_dir}")
            return {}, {}

        logger.info(f"从 {iter_dir} 加载模型...")

        models = {}
        metrics = {}

        # 加载性能指标
        info_file = os.path.join(iter_dir, "iteration_info.json")
        if os.path.exists(info_file):
            with open(info_file, 'r', encoding='utf-8') as f:
                info = json.load(f)
                metrics = info.get('metrics', {})

        # 加载机器学习模型
        for model_name in ['RandomForest', 'GradientBoosting']:
            model_file = os.path.join(iter_dir, f"{model_name}.pkl")
            if os.path.exists(model_file):
                with open(model_file, 'rb') as f:
                    models[model_name] = pickle.load(f)
                logger.info(f"  - {model_name} 已加载")

        # 加载深度学习模型
        try:
            import tensorflow as tf
            for model_name in ['LSTM', 'Transformer', 'DNN']:
                model_file = os.path.join(iter_dir, f"{model_name}.h5")
                if os.path.exists(model_file):
                    models[model_name] = tf.keras.models.load_model(model_file)
                    logger.info(f"  - {model_name} 已加载")
        except Exception as e:
            logger.error(f"加载深度学习模型失败: {e}")

        logger.info(f"成功加载 {len(models)} 个模型")

        return models, metrics


def test_unified_trainer():
    """测试统一训练器"""
    # 创建测试数据
    np.random.seed(42)
    n_samples = 1000
    n_features = 31

    X = pd.DataFrame(
        np.random.randn(n_samples, n_features),
        columns=[f"feature_{i}" for i in range(n_features)]
    )
    y = pd.Series(np.random.randint(0, 2, n_samples))

    # 配置
    config = {
        'training': {
            'speed_priority': True,
            'parallel_ml': True,
            'parallel_dl': False,
            'data_sampling_ratio': 0.7,
            'batch_size': 64,
            'epochs_dl': 10,
            'early_stopping_patience': 3
        }
    }

    # 创建训练器
    trainer = UnifiedModelTrainer(config)

    # 训练所有模型
    results = trainer.train_all_models(X, y)

    print(f"\n训练完成，成功训练 {len(results['models'])} 个模型")
    print("\n性能指标:")
    for model_name, metrics in results['metrics'].items():
        print(f"  {model_name}: Accuracy={metrics.get('accuracy', 0):.4f}, AUC={metrics.get('auc', 0):.4f}")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    test_unified_trainer()
