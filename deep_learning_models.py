"""
深度学习模型模块
包含: LSTM, Transformer, 神经网络
用于股票价格预测和趋势分析
"""

import numpy as np
import pandas as pd
import logging
from pathlib import Path
import pickle
import json
from datetime import datetime

# 深度学习框架 - 自动适配
TENSORFLOW_AVAILABLE = False
PYTORCH_AVAILABLE = False

try:
    import tensorflow as tf
    from tensorflow import keras
    from tensorflow.keras import layers, models, callbacks
    from tensorflow.keras.models import Sequential, Model
    from tensorflow.keras.layers import (
        LSTM, Dense, Dropout, Input,
        MultiHeadAttention, LayerNormalization,
        GlobalAveragePooling1D, Embedding
    )
    from tensorflow.keras.optimizers import Adam
    from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint, ReduceLROnPlateau
    TENSORFLOW_AVAILABLE = True
    print(f"✓ TensorFlow 可用: {tf.__version__}")
except ImportError:
    print("ℹ TensorFlow 未安装，尝试使用 PyTorch...")

try:
    import torch
    import torch.nn as nn
    PYTORCH_AVAILABLE = True
    print(f"✓ PyTorch 可用: {torch.__version__}")
except ImportError:
    pass

if not TENSORFLOW_AVAILABLE and not PYTORCH_AVAILABLE:
    print("=" * 60)
    print("警告: 未检测到深度学习框架")
    print("=" * 60)
    print("请安装以下之一:")
    print("  1. PyTorch (推荐): pip install torch")
    print("  2. TensorFlow (需要 Python 3.9-3.12): pip install tensorflow")
    print("\n运行修复脚本: python fix_tensorflow_env.py")
    print("=" * 60)

from sklearn.preprocessing import MinMaxScaler
from sklearn.model_selection import train_test_split

logger = logging.getLogger(__name__)


class DeepLearningModels:
    """深度学习模型集合"""

    def __init__(self, sequence_length=60, n_features=31):
        """
        初始化深度学习模型

        参数:
            sequence_length: 时间序列长度（默认60天）
            n_features: 特征数量（默认31个）
        """
        if not TENSORFLOW_AVAILABLE:
            raise ImportError("TensorFlow未安装，无法使用深度学习模型")

        self.sequence_length = sequence_length
        self.n_features = n_features
        self.models = {}
        self.scalers = {}
        self.history = {}

        # 模型保存路径
        self.model_dir = Path('data/dl_models')
        self.model_dir.mkdir(exist_ok=True, parents=True)

        logger.info("=" * 80)
        logger.info("深度学习模型初始化")
        logger.info("=" * 80)
        logger.info(f"序列长度: {sequence_length}")
        logger.info(f"特征数量: {n_features}")
        logger.info(f"TensorFlow版本: {tf.__version__}")

    def build_lstm_model(self, units=[128, 64], dropout=0.2):
        """
        构建LSTM模型

        参数:
            units: LSTM层单元数列表
            dropout: Dropout比率

        返回:
            编译好的LSTM模型
        """
        logger.info("构建LSTM模型...")

        model = Sequential(name='LSTM_Model')

        # 第一层LSTM
        model.add(LSTM(
            units=units[0],
            return_sequences=True,
            input_shape=(self.sequence_length, self.n_features),
            name='lstm_1'
        ))
        model.add(Dropout(dropout, name='dropout_1'))

        # 第二层LSTM
        if len(units) > 1:
            model.add(LSTM(
                units=units[1],
                return_sequences=False,
                name='lstm_2'
            ))
            model.add(Dropout(dropout, name='dropout_2'))

        # 全连接层
        model.add(Dense(32, activation='relu', name='dense_1'))
        model.add(Dropout(dropout, name='dropout_3'))

        # 输出层（二分类：涨/跌）
        model.add(Dense(1, activation='sigmoid', name='output'))

        # 编译模型
        model.compile(
            optimizer=Adam(learning_rate=0.001),
            loss='binary_crossentropy',
            metrics=['accuracy', 'AUC']
        )

        logger.info(f"LSTM模型构建完成")
        logger.info(f"  - LSTM层: {len(units)}层")
        logger.info(f"  - 单元数: {units}")
        logger.info(f"  - Dropout: {dropout}")
        logger.info(f"  - 总参数: {model.count_params():,}")

        return model

    def build_transformer_model(self, num_heads=4, ff_dim=128, num_blocks=2, dropout=0.1):
        """
        构建Transformer模型

        参数:
            num_heads: 注意力头数
            ff_dim: 前馈网络维度
            num_blocks: Transformer块数量
            dropout: Dropout比率

        返回:
            编译好的Transformer模型
        """
        logger.info("构建Transformer模型...")

        # 输入层
        inputs = Input(shape=(self.sequence_length, self.n_features), name='input')
        x = inputs

        # Transformer块
        for i in range(num_blocks):
            # 多头注意力
            attention_output = MultiHeadAttention(
                num_heads=num_heads,
                key_dim=self.n_features,
                dropout=dropout,
                name=f'attention_{i+1}'
            )(x, x)

            # 残差连接和层归一化
            x = LayerNormalization(epsilon=1e-6, name=f'norm_1_{i+1}')(x + attention_output)

            # 前馈网络
            ffn = Sequential([
                Dense(ff_dim, activation='relu', name=f'ffn_1_{i+1}'),
                Dropout(dropout, name=f'ffn_dropout_{i+1}'),
                Dense(self.n_features, name=f'ffn_2_{i+1}')
            ], name=f'ffn_{i+1}')

            ffn_output = ffn(x)

            # 残差连接和层归一化
            x = LayerNormalization(epsilon=1e-6, name=f'norm_2_{i+1}')(x + ffn_output)

        # 全局平均池化
        x = GlobalAveragePooling1D(name='global_pool')(x)

        # 全连接层
        x = Dense(64, activation='relu', name='dense_1')(x)
        x = Dropout(dropout, name='dropout_final')(x)

        # 输出层
        outputs = Dense(1, activation='sigmoid', name='output')(x)

        # 创建模型
        model = Model(inputs=inputs, outputs=outputs, name='Transformer_Model')

        # 编译模型
        model.compile(
            optimizer=Adam(learning_rate=0.001),
            loss='binary_crossentropy',
            metrics=['accuracy', 'AUC']
        )

        logger.info(f"Transformer模型构建完成")
        logger.info(f"  - 注意力头数: {num_heads}")
        logger.info(f"  - Transformer块: {num_blocks}")
        logger.info(f"  - 前馈维度: {ff_dim}")
        logger.info(f"  - 总参数: {model.count_params():,}")

        return model

    def build_dnn_model(self, hidden_layers=[256, 128, 64], dropout=0.3):
        """
        构建深度神经网络（DNN）模型

        参数:
            hidden_layers: 隐藏层单元数列表
            dropout: Dropout比率

        返回:
            编译好的DNN模型
        """
        logger.info("构建DNN模型...")

        model = Sequential(name='DNN_Model')

        # 输入层（展平时间序列）
        model.add(Input(shape=(self.sequence_length, self.n_features)))
        model.add(layers.Flatten(name='flatten'))

        # 隐藏层
        for i, units in enumerate(hidden_layers):
            model.add(Dense(
                units=units,
                activation='relu',
                kernel_regularizer=keras.regularizers.l2(0.001),
                name=f'dense_{i+1}'
            ))
            model.add(Dropout(dropout, name=f'dropout_{i+1}'))
            model.add(LayerNormalization(name=f'norm_{i+1}'))

        # 输出层
        model.add(Dense(1, activation='sigmoid', name='output'))

        # 编译模型
        model.compile(
            optimizer=Adam(learning_rate=0.001),
            loss='binary_crossentropy',
            metrics=['accuracy', 'AUC']
        )

        logger.info(f"DNN模型构建完成")
        logger.info(f"  - 隐藏层: {len(hidden_layers)}层")
        logger.info(f"  - 单元数: {hidden_layers}")
        logger.info(f"  - Dropout: {dropout}")
        logger.info(f"  - 总参数: {model.count_params():,}")

        return model

    def prepare_sequences(self, X, y):
        """
        准备时间序列数据

        参数:
            X: 特征数据 (n_samples, n_features)
            y: 标签数据 (n_samples,)

        返回:
            X_seq: 序列特征 (n_samples, sequence_length, n_features)
            y_seq: 对应标签 (n_samples,)
        """
        X_seq = []
        y_seq = []

        for i in range(len(X) - self.sequence_length):
            X_seq.append(X[i:i + self.sequence_length])
            y_seq.append(y[i + self.sequence_length])

        return np.array(X_seq), np.array(y_seq)

    def train_model(self, model_name, X_train, y_train, X_val=None, y_val=None,
                   epochs=50, batch_size=32, verbose=1):
        """
        训练深度学习模型

        参数:
            model_name: 模型名称 ('lstm', 'transformer', 'dnn')
            X_train: 训练特征
            y_train: 训练标签
            X_val: 验证特征（可选）
            y_val: 验证标签（可选）
            epochs: 训练轮数
            batch_size: 批次大小
            verbose: 日志详细程度

        返回:
            训练历史
        """
        # 类型检查：确保model_name是字符串
        if not isinstance(model_name, str):
            raise TypeError(f"model_name必须是字符串，但收到了 {type(model_name)}")

        logger.info(f"开始训练 {model_name.upper()} 模型...")

        # 获取或构建模型
        if model_name not in self.models:
            if model_name == 'lstm':
                self.models[model_name] = self.build_lstm_model()
            elif model_name == 'transformer':
                self.models[model_name] = self.build_transformer_model()
            elif model_name == 'dnn':
                self.models[model_name] = self.build_dnn_model()
            else:
                raise ValueError(f"未知模型: {model_name}")

        model = self.models[model_name]

        # 准备序列数据
        X_train_seq, y_train_seq = self.prepare_sequences(X_train, y_train)
        logger.info(f"训练数据形状: {X_train_seq.shape}")

        validation_data = None
        if X_val is not None and y_val is not None:
            X_val_seq, y_val_seq = self.prepare_sequences(X_val, y_val)
            validation_data = (X_val_seq, y_val_seq)
            logger.info(f"验证数据形状: {X_val_seq.shape}")

        # 回调函数
        callbacks_list = [
            # 早停
            EarlyStopping(
                monitor='val_loss' if validation_data else 'loss',
                patience=10,
                restore_best_weights=True,
                verbose=1
            ),
            # 学习率衰减
            ReduceLROnPlateau(
                monitor='val_loss' if validation_data else 'loss',
                factor=0.5,
                patience=5,
                min_lr=1e-7,
                verbose=1
            ),
            # 模型检查点
            ModelCheckpoint(
                filepath=str(self.model_dir / f'{model_name}_best.h5'),
                monitor='val_loss' if validation_data else 'loss',
                save_best_only=True,
                verbose=1
            )
        ]

        # 训练模型
        history = model.fit(
            X_train_seq, y_train_seq,
            validation_data=validation_data,
            epochs=epochs,
            batch_size=batch_size,
            callbacks=callbacks_list,
            verbose=verbose
        )

        # 保存训练历史
        self.history[model_name] = history.history

        model_name_str = str(model_name) if not isinstance(model_name, str) else model_name
        logger.info(f"{model_name_str.upper()} 模型训练完成")
        logger.info(f"  - 最终训练损失: {history.history['loss'][-1]:.4f}")
        logger.info(f"  - 最终训练准确率: {history.history['accuracy'][-1]:.4f}")
        if validation_data:
            logger.info(f"  - 最终验证损失: {history.history['val_loss'][-1]:.4f}")
            logger.info(f"  - 最终验证准确率: {history.history['val_accuracy'][-1]:.4f}")

        return history

    def predict(self, model_name, X):
        """
        使用模型进行预测

        参数:
            model_name: 模型名称
            X: 特征数据

        返回:
            预测结果
        """
        if model_name not in self.models:
            raise ValueError(f"模型 {model_name} 未训练")

        model = self.models[model_name]

        # 准备序列数据
        X_seq, _ = self.prepare_sequences(X, np.zeros(len(X)))

        # 预测
        predictions = model.predict(X_seq, verbose=0)

        return predictions

    def evaluate(self, model_name, X_test, y_test):
        """
        评估模型性能

        参数:
            model_name: 模型名称
            X_test: 测试特征
            y_test: 测试标签

        返回:
            评估指标字典
        """
        if model_name not in self.models:
            raise ValueError(f"模型 {model_name} 未训练")

        model = self.models[model_name]

        # 准备序列数据
        X_test_seq, y_test_seq = self.prepare_sequences(X_test, y_test)

        # 评估
        results = model.evaluate(X_test_seq, y_test_seq, verbose=0)

        metrics = {
            'loss': results[0],
            'accuracy': results[1],
            'auc': results[2] if len(results) > 2 else None
        }

        model_name_str = str(model_name) if not isinstance(model_name, str) else model_name
        logger.info(f"{model_name_str.upper()} 模型评估结果:")
        logger.info(f"  - 损失: {metrics['loss']:.4f}")
        logger.info(f"  - 准确率: {metrics['accuracy']:.4f}")
        if metrics['auc']:
            logger.info(f"  - AUC: {metrics['auc']:.4f}")

        return metrics

    def save_models(self):
        """保存所有模型"""
        logger.info("保存深度学习模型...")

        for name, model in self.models.items():
            # 保存模型
            model_path = self.model_dir / f'{name}_model.h5'
            model.save(model_path)
            logger.info(f"  - {name}: {model_path}")

        # 保存训练历史
        history_path = self.model_dir / 'training_history.json'
        with open(history_path, 'w', encoding='utf-8') as f:
            # 转换numpy类型为Python类型
            history_serializable = {}
            for name, hist in self.history.items():
                history_serializable[name] = {
                    k: [float(v) for v in vals]
                    for k, vals in hist.items()
                }
            json.dump(history_serializable, f, indent=2)

        logger.info(f"模型保存完成: {self.model_dir}")

    def load_models(self):
        """加载所有模型"""
        logger.info("加载深度学习模型...")

        # 优先加载.keras格式，如果不存在则尝试.h5格式
        model_files = {
            'lstm': [self.model_dir / 'lstm_model.keras', self.model_dir / 'lstm_model.h5'],
            'transformer': [self.model_dir / 'transformer_model.keras', self.model_dir / 'transformer_model.h5'],
            'dnn': [self.model_dir / 'dnn_model.keras', self.model_dir / 'dnn_model.h5']
        }

        for name, paths in model_files.items():
            loaded = False
            for path in paths:
                if path.exists() and not loaded:
                    try:
                        # 对于 Transformer 模型，使用 compile=False 避免编译问题
                        if name == 'transformer':
                            self.models[name] = keras.models.load_model(path, compile=False)
                            # 手动编译模型
                            self.models[name].compile(
                                optimizer=Adam(learning_rate=0.001),
                                loss='binary_crossentropy',
                                metrics=['accuracy', tf.keras.metrics.AUC(name='AUC')]
                            )
                        else:
                            self.models[name] = keras.models.load_model(path)
                        logger.info(f"  - {name}: 加载成功")
                        loaded = True
                        break
                    except Exception as e:
                        logger.warning(f"  - {name}: 从 {path.name} 加载失败 - {e}")

            if not loaded:
                logger.warning(f"  - {name}: 所有格式加载失败")

        # 加载训练历史
        history_path = self.model_dir / 'training_history.json'
        if history_path.exists():
            with open(history_path, 'r', encoding='utf-8') as f:
                self.history = json.load(f)

        logger.info(f"已加载 {len(self.models)} 个模型")

    def get_model_summary(self, model_name):
        """
        获取模型摘要

        参数:
            model_name: 模型名称

        返回:
            模型摘要字符串
        """
        if model_name not in self.models:
            return f"模型 {model_name} 不存在"

        model = self.models[model_name]

        # 获取摘要
        summary_lines = []
        model.summary(print_fn=lambda x: summary_lines.append(x))

        return '\n'.join(summary_lines)

    def plot_training_history(self, model_name, save_path=None):
        """
        绘制训练历史

        参数:
            model_name: 模型名称
            save_path: 保存路径（可选）
        """
        if model_name not in self.history:
            logger.warning(f"模型 {model_name} 没有训练历史")
            return

        try:
            import matplotlib.pyplot as plt

            history = self.history[model_name]

            fig, axes = plt.subplots(1, 2, figsize=(15, 5))

            # 损失曲线
            axes[0].plot(history['loss'], label='训练损失')
            if 'val_loss' in history:
                axes[0].plot(history['val_loss'], label='验证损失')
            model_name_str = str(model_name) if not isinstance(model_name, str) else model_name
            axes[0].set_title(f'{model_name_str.upper()} - 损失曲线')
            axes[0].set_xlabel('Epoch')
            axes[0].set_ylabel('Loss')
            axes[0].legend()
            axes[0].grid(True)

            # 准确率曲线
            axes[1].plot(history['accuracy'], label='训练准确率')
            if 'val_accuracy' in history:
                axes[1].plot(history['val_accuracy'], label='验证准确率')
            axes[1].set_title(f'{model_name_str.upper()} - 准确率曲线')
            axes[1].set_xlabel('Epoch')
            axes[1].set_ylabel('Accuracy')
            axes[1].legend()
            axes[1].grid(True)

            plt.tight_layout()

            if save_path:
                plt.savefig(save_path, dpi=300, bbox_inches='tight')
                logger.info(f"训练历史图表已保存: {save_path}")
            else:
                plt.show()

        except ImportError:
            logger.warning("matplotlib未安装，无法绘制图表")


def create_ensemble_model(models_dict, weights=None):
    """
    创建集成模型

    参数:
        models_dict: 模型字典 {name: model}
        weights: 权重列表（可选）

    返回:
        集成预测函数
    """
    if weights is None:
        weights = [1.0 / len(models_dict)] * len(models_dict)

    def ensemble_predict(X):
        """集成预测"""
        predictions = []

        for (name, model), weight in zip(models_dict.items(), weights):
            pred = model.predict(X, verbose=0)
            predictions.append(pred * weight)

        # 加权平均
        ensemble_pred = np.sum(predictions, axis=0)

        return ensemble_pred

    return ensemble_predict


# 使用示例
if __name__ == '__main__':
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )

    print("=" * 80)
    print("深度学习模型测试")
    print("=" * 80)

    if not TENSORFLOW_AVAILABLE:
        print("错误: TensorFlow未安装")
        print("安装命令: pip install tensorflow")
        exit(1)

    # 创建模型管理器
    dl_models = DeepLearningModels(sequence_length=60, n_features=31)

    # 生成模拟数据
    print("\n生成模拟数据...")
    n_samples = 1000
    X = np.random.randn(n_samples, 31)
    y = np.random.randint(0, 2, n_samples)

    # 划分数据集
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    # 训练LSTM模型
    print("\n" + "=" * 80)
    print("训练LSTM模型")
    print("=" * 80)
    dl_models.train_model('lstm', X_train, y_train, X_test, y_test, epochs=10, batch_size=32)

    # 训练Transformer模型
    print("\n" + "=" * 80)
    print("训练Transformer模型")
    print("=" * 80)
    dl_models.train_model('transformer', X_train, y_train, X_test, y_test, epochs=10, batch_size=32)

    # 训练DNN模型
    print("\n" + "=" * 80)
    print("训练DNN模型")
    print("=" * 80)
    dl_models.train_model('dnn', X_train, y_train, X_test, y_test, epochs=10, batch_size=32)

    # 评估所有模型
    print("\n" + "=" * 80)
    print("模型评估")
    print("=" * 80)
    for model_name in ['lstm', 'transformer', 'dnn']:
        dl_models.evaluate(model_name, X_test, y_test)

    # 保存模型
    print("\n保存模型...")
    dl_models.save_models()

    print("\n" + "=" * 80)
    print("测试完成！")
    print("=" * 80)

