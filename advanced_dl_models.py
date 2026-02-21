"""
量化交易系统 - 高级深度学习模型
包含：GRU、TCN（时序卷积网络）等先进模型
"""

import numpy as np
import pandas as pd
import logging
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# 配置日志
logger = logging.getLogger(__name__)

# 尝试导入深度学习库
try:
    import tensorflow as tf
    from tensorflow import keras
    from tensorflow.keras import layers, Model
    from tensorflow.keras.callbacks import EarlyStopping, ReduceLROnPlateau
    TF_AVAILABLE = True
except ImportError:
    TF_AVAILABLE = False
    logger.warning("TensorFlow未安装，深度学习模型不可用")


class GRUPredictor:
    """GRU门控循环单元预测模型"""

    def __init__(self, sequence_length=20, n_features=10, hidden_units=[64, 32]):
        """
        初始化GRU模型

        参数:
            sequence_length: 输入序列长度
            n_features: 特征数量
            hidden_units: 隐藏层单元数列表
        """
        self.sequence_length = sequence_length
        self.n_features = n_features
        self.hidden_units = hidden_units
        self.model = None
        self.history = None

        if TF_AVAILABLE:
            self._build_model()
            logger.info(f"GRU模型初始化完成: seq_len={sequence_length}, features={n_features}")
        else:
            logger.error("TensorFlow未安装，无法创建GRU模型")

    def _build_model(self):
        """构建GRU模型"""
        inputs = keras.Input(shape=(self.sequence_length, self.n_features))

        x = inputs
        for i, units in enumerate(self.hidden_units):
            return_sequences = i < len(self.hidden_units) - 1
            x = layers.GRU(
                units,
                return_sequences=return_sequences,
                dropout=0.2,
                recurrent_dropout=0.2,
                name=f'gru_{i}'
            )(x)
            x = layers.BatchNormalization()(x)

        # 输出层
        x = layers.Dense(32, activation='relu')(x)
        x = layers.Dropout(0.3)(x)
        outputs = layers.Dense(1, activation='sigmoid', name='output')(x)

        self.model = Model(inputs, outputs, name='GRU_Predictor')
        self.model.compile(
            optimizer=keras.optimizers.Adam(learning_rate=0.001),
            loss='binary_crossentropy',
            metrics=['accuracy', keras.metrics.AUC(name='auc')]
        )

    def train(self, X_train, y_train, X_val=None, y_val=None, epochs=50, batch_size=32):
        """
        训练模型

        参数:
            X_train: 训练数据
            y_train: 训练标签
            X_val: 验证数据
            y_val: 验证标签
            epochs: 训练轮数
            batch_size: 批次大小

        返回:
            训练历史
        """
        if not TF_AVAILABLE or self.model is None:
            logger.error("模型未初始化")
            return None

        callbacks = [
            EarlyStopping(monitor='val_loss', patience=10, restore_best_weights=True),
            ReduceLROnPlateau(monitor='val_loss', factor=0.5, patience=5, min_lr=1e-6)
        ]

        validation_data = (X_val, y_val) if X_val is not None else None

        self.history = self.model.fit(
            X_train, y_train,
            validation_data=validation_data,
            epochs=epochs,
            batch_size=batch_size,
            callbacks=callbacks,
            verbose=1
        )

        logger.info(f"GRU模型训练完成，最终准确率: {self.history.history['accuracy'][-1]:.4f}")
        return self.history

    def predict(self, X):
        """预测"""
        if not TF_AVAILABLE or self.model is None:
            return None
        return self.model.predict(X, verbose=0)

    def predict_proba(self, X):
        """预测概率"""
        return self.predict(X)

    def save(self, filepath):
        """保存模型"""
        if self.model:
            self.model.save(filepath)
            logger.info(f"GRU模型已保存: {filepath}")

    def load(self, filepath):
        """加载模型"""
        if TF_AVAILABLE:
            self.model = keras.models.load_model(filepath)
            logger.info(f"GRU模型已加载: {filepath}")


class TCNBlock(layers.Layer):
    """TCN时序卷积块"""

    def __init__(self, filters, kernel_size, dilation_rate, dropout_rate=0.2, **kwargs):
        super(TCNBlock, self).__init__(**kwargs)
        self.filters = filters
        self.kernel_size = kernel_size
        self.dilation_rate = dilation_rate
        self.dropout_rate = dropout_rate

    def build(self, input_shape):
        self.conv1 = layers.Conv1D(
            self.filters, self.kernel_size,
            dilation_rate=self.dilation_rate,
            padding='causal',
            activation='relu'
        )
        self.conv2 = layers.Conv1D(
            self.filters, self.kernel_size,
            dilation_rate=self.dilation_rate,
            padding='causal',
            activation='relu'
        )
        self.dropout1 = layers.Dropout(self.dropout_rate)
        self.dropout2 = layers.Dropout(self.dropout_rate)
        self.bn1 = layers.BatchNormalization()
        self.bn2 = layers.BatchNormalization()

        # 残差连接
        if input_shape[-1] != self.filters:
            self.residual_conv = layers.Conv1D(self.filters, 1, padding='same')
        else:
            self.residual_conv = None

    def call(self, inputs, training=False):
        x = self.conv1(inputs)
        x = self.bn1(x, training=training)
        x = self.dropout1(x, training=training)

        x = self.conv2(x)
        x = self.bn2(x, training=training)
        x = self.dropout2(x, training=training)

        # 残差连接
        if self.residual_conv:
            residual = self.residual_conv(inputs)
        else:
            residual = inputs

        return layers.add([x, residual])


class TCNPredictor:
    """TCN时序卷积网络预测模型"""

    def __init__(self, sequence_length=20, n_features=10, num_filters=64, kernel_size=3, num_layers=4):
        """
        初始化TCN模型

        参数:
            sequence_length: 输入序列长度
            n_features: 特征数量
            num_filters: 卷积核数量
            kernel_size: 卷积核大小
            num_layers: TCN层数
        """
        self.sequence_length = sequence_length
        self.n_features = n_features
        self.num_filters = num_filters
        self.kernel_size = kernel_size
        self.num_layers = num_layers
        self.model = None
        self.history = None

        if TF_AVAILABLE:
            self._build_model()
            logger.info(f"TCN模型初始化完成: seq_len={sequence_length}, layers={num_layers}")
        else:
            logger.error("TensorFlow未安装，无法创建TCN模型")

    def _build_model(self):
        """构建TCN模型"""
        inputs = keras.Input(shape=(self.sequence_length, self.n_features))

        x = inputs
        for i in range(self.num_layers):
            dilation_rate = 2 ** i
            x = TCNBlock(
                filters=self.num_filters,
                kernel_size=self.kernel_size,
                dilation_rate=dilation_rate,
                dropout_rate=0.2,
                name=f'tcn_block_{i}'
            )(x)

        # 全局池化
        x = layers.GlobalAveragePooling1D()(x)

        # 全连接层
        x = layers.Dense(64, activation='relu')(x)
        x = layers.Dropout(0.3)(x)
        x = layers.Dense(32, activation='relu')(x)
        outputs = layers.Dense(1, activation='sigmoid', name='output')(x)

        self.model = Model(inputs, outputs, name='TCN_Predictor')
        self.model.compile(
            optimizer=keras.optimizers.Adam(learning_rate=0.001),
            loss='binary_crossentropy',
            metrics=['accuracy', keras.metrics.AUC(name='auc')]
        )

    def train(self, X_train, y_train, X_val=None, y_val=None, epochs=50, batch_size=32):
        """训练模型"""
        if not TF_AVAILABLE or self.model is None:
            logger.error("模型未初始化")
            return None

        callbacks = [
            EarlyStopping(monitor='val_loss', patience=10, restore_best_weights=True),
            ReduceLROnPlateau(monitor='val_loss', factor=0.5, patience=5, min_lr=1e-6)
        ]

        validation_data = (X_val, y_val) if X_val is not None else None

        self.history = self.model.fit(
            X_train, y_train,
            validation_data=validation_data,
            epochs=epochs,
            batch_size=batch_size,
            callbacks=callbacks,
            verbose=1
        )

        logger.info(f"TCN模型训练完成，最终准确率: {self.history.history['accuracy'][-1]:.4f}")
        return self.history

    def predict(self, X):
        """预测"""
        if not TF_AVAILABLE or self.model is None:
            return None
        return self.model.predict(X, verbose=0)

    def predict_proba(self, X):
        """预测概率"""
        return self.predict(X)

    def save(self, filepath):
        """保存模型"""
        if self.model:
            self.model.save(filepath)
            logger.info(f"TCN模型已保存: {filepath}")

    def load(self, filepath):
        """加载模型"""
        if TF_AVAILABLE:
            self.model = keras.models.load_model(filepath, custom_objects={'TCNBlock': TCNBlock})
            logger.info(f"TCN模型已加载: {filepath}")


class BiLSTMAttention:
    """双向LSTM + 注意力机制模型"""

    def __init__(self, sequence_length=20, n_features=10, lstm_units=64):
        """
        初始化BiLSTM-Attention模型

        参数:
            sequence_length: 输入序列长度
            n_features: 特征数量
            lstm_units: LSTM单元数
        """
        self.sequence_length = sequence_length
        self.n_features = n_features
        self.lstm_units = lstm_units
        self.model = None
        self.history = None

        if TF_AVAILABLE:
            self._build_model()
            logger.info(f"BiLSTM-Attention模型初始化完成")
        else:
            logger.error("TensorFlow未安装")

    def _build_model(self):
        """构建模型"""
        inputs = keras.Input(shape=(self.sequence_length, self.n_features))

        # 双向LSTM
        x = layers.Bidirectional(
            layers.LSTM(self.lstm_units, return_sequences=True, dropout=0.2)
        )(inputs)

        # 注意力机制
        attention = layers.Dense(1, activation='tanh')(x)
        attention = layers.Flatten()(attention)
        attention = layers.Activation('softmax')(attention)
        attention = layers.RepeatVector(self.lstm_units * 2)(attention)
        attention = layers.Permute([2, 1])(attention)

        # 应用注意力权重
        x = layers.Multiply()([x, attention])
        x = layers.Lambda(lambda x: tf.reduce_sum(x, axis=1))(x)

        # 全连接层
        x = layers.Dense(64, activation='relu')(x)
        x = layers.Dropout(0.3)(x)
        outputs = layers.Dense(1, activation='sigmoid')(x)

        self.model = Model(inputs, outputs, name='BiLSTM_Attention')
        self.model.compile(
            optimizer=keras.optimizers.Adam(learning_rate=0.001),
            loss='binary_crossentropy',
            metrics=['accuracy', keras.metrics.AUC(name='auc')]
        )

    def train(self, X_train, y_train, X_val=None, y_val=None, epochs=50, batch_size=32):
        """训练模型"""
        if not TF_AVAILABLE or self.model is None:
            return None

        callbacks = [
            EarlyStopping(monitor='val_loss', patience=10, restore_best_weights=True),
            ReduceLROnPlateau(monitor='val_loss', factor=0.5, patience=5, min_lr=1e-6)
        ]

        validation_data = (X_val, y_val) if X_val is not None else None

        self.history = self.model.fit(
            X_train, y_train,
            validation_data=validation_data,
            epochs=epochs,
            batch_size=batch_size,
            callbacks=callbacks,
            verbose=1
        )
        return self.history

    def predict(self, X):
        """预测"""
        if not TF_AVAILABLE or self.model is None:
            return None
        return self.model.predict(X, verbose=0)

    def save(self, filepath):
        """保存模型"""
        if self.model:
            self.model.save(filepath)

    def load(self, filepath):
        """加载模型"""
        if TF_AVAILABLE:
            self.model = keras.models.load_model(filepath)


class EnsembleDeepModel:
    """集成深度学习模型"""

    def __init__(self, sequence_length=20, n_features=10):
        """
        初始化集成模型

        参数:
            sequence_length: 输入序列长度
            n_features: 特征数量
        """
        self.sequence_length = sequence_length
        self.n_features = n_features
        self.models = {}
        self.weights = {}

        if TF_AVAILABLE:
            self._init_models()
            logger.info("集成深度学习模型初始化完成")
        else:
            logger.error("TensorFlow未安装")

    def _init_models(self):
        """初始化子模型"""
        self.models['gru'] = GRUPredictor(self.sequence_length, self.n_features)
        self.models['tcn'] = TCNPredictor(self.sequence_length, self.n_features)
        self.models['bilstm'] = BiLSTMAttention(self.sequence_length, self.n_features)

        # 默认权重
        self.weights = {'gru': 0.35, 'tcn': 0.35, 'bilstm': 0.30}

    def train_all(self, X_train, y_train, X_val=None, y_val=None, epochs=50, batch_size=32):
        """训练所有子模型"""
        histories = {}
        for name, model in self.models.items():
            logger.info(f"训练 {name} 模型...")
            histories[name] = model.train(X_train, y_train, X_val, y_val, epochs, batch_size)
        return histories

    def predict(self, X):
        """集成预测"""
        predictions = {}
        for name, model in self.models.items():
            pred = model.predict(X)
            if pred is not None:
                predictions[name] = pred

        if not predictions:
            return None

        # 加权平均
        ensemble_pred = np.zeros_like(list(predictions.values())[0])
        total_weight = 0
        for name, pred in predictions.items():
            weight = self.weights.get(name, 1.0 / len(predictions))
            ensemble_pred += pred * weight
            total_weight += weight

        return ensemble_pred / total_weight

    def update_weights(self, val_scores):
        """
        根据验证集表现更新权重

        参数:
            val_scores: 各模型验证集得分字典
        """
        total_score = sum(val_scores.values())
        if total_score > 0:
            for name in self.weights:
                if name in val_scores:
                    self.weights[name] = val_scores[name] / total_score
        logger.info(f"更新模型权重: {self.weights}")


# ==================== 测试代码 ====================
if __name__ == '__main__':
    print("=" * 60)
    print("高级深度学习模型测试")
    print("=" * 60)

    if TF_AVAILABLE:
        print(f"\nTensorFlow版本: {tf.__version__}")

        # 生成测试数据
        np.random.seed(42)
        X_test = np.random.randn(100, 20, 10)
        y_test = np.random.randint(0, 2, 100)

        # 测试GRU模型
        print("\n1. GRU模型")
        gru = GRUPredictor(sequence_length=20, n_features=10)
        print(f"   模型参数量: {gru.model.count_params():,}")

        # 测试TCN模型
        print("\n2. TCN模型")
        tcn = TCNPredictor(sequence_length=20, n_features=10)
        print(f"   模型参数量: {tcn.model.count_params():,}")

        # 测试BiLSTM-Attention模型
        print("\n3. BiLSTM-Attention模型")
        bilstm = BiLSTMAttention(sequence_length=20, n_features=10)
        print(f"   模型参数量: {bilstm.model.count_params():,}")

        # 测试集成模型
        print("\n4. 集成深度学习模型")
        ensemble = EnsembleDeepModel(sequence_length=20, n_features=10)
        print(f"   子模型数量: {len(ensemble.models)}")
        print(f"   模型权重: {ensemble.weights}")

        print("\n✓ 所有深度学习模型加载成功")
    else:
        print("\n⚠ TensorFlow未安装，请运行: pip install tensorflow")
        print("  深度学习模型功能不可用")
