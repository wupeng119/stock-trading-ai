"""
优化的深度学习训练模块
解决内存问题，支持增量训练
"""

import sys
import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'

import numpy as np
import pandas as pd
from pathlib import Path
import logging
from datetime import datetime
import pickle
import gc

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class OptimizedDeepLearning:
    """优化的深度学习训练器 - 解决内存问题"""

    def __init__(self, data_path: str = None, model_dir: str = None):
        self.data_path = Path(data_path or 'data/cleaned/cleaned_stocks.parquet')
        self.model_dir = Path(model_dir or 'data/models')
        self.model_dir.mkdir(parents=True, exist_ok=True)

        self.scaler = None
        self.model = None
        self.history = None

        # 特征列
        self.feature_cols = [
            '开盘价', '最高价', '最低价', '收盘价', '成交量(手)', '成交额(元)',
            '换手率(%)', '涨幅(%)', '振幅%',
            '均线_5日', '均线_10日', '均线_20日', '均线_60日',
            'RSI_6日指标', 'RSI_12日指标', 'RSI_24日指标',
            'BOLL_中轨', 'BOLL_上轨', 'BOLL_下轨'
        ]

        logger.info(f"优化深度学习训练器初始化")

    def load_data_chunked(self, chunk_size: int = 50000) -> tuple:
        """分块加载数据，减少内存占用"""
        logger.info(f"分块加载数据，块大小: {chunk_size}")

        if not self.data_path.exists():
            raise FileNotFoundError(f"数据文件不存在: {self.data_path}")

        # 读取数据
        df = pd.read_parquet(self.data_path)
        logger.info(f"原始数据: {len(df)} 条")

        # 随机采样
        if len(df) > chunk_size:
            df = df.sample(n=chunk_size, random_state=42)
            logger.info(f"采样后: {len(df)} 条")

        # 排序
        df = df.sort_values(['股票代码', '日期']).reset_index(drop=True)

        return df

    def prepare_features(self, df: pd.DataFrame) -> tuple:
        """准备特征和标签"""
        logger.info("准备特征...")

        # 选择可用特征
        available_cols = [c for c in self.feature_cols if c in df.columns]
        logger.info(f"可用特征: {len(available_cols)}")

        # 添加技术特征
        df = self._add_features(df)

        # 创建标签：次日涨幅>1%为1，否则为0
        df['next_return'] = df.groupby('股票代码')['收盘价'].shift(-1) / df['收盘价'] - 1
        df['label'] = (df['next_return'] > 0.01).astype(int)  # 涨幅>1%

        # 选择特征列
        feature_cols = available_cols + ['MA5_ratio', 'MA10_ratio', 'momentum', 'vol_ratio']
        feature_cols = [c for c in feature_cols if c in df.columns]

        # 删除缺失值
        df = df.dropna(subset=feature_cols + ['label'])

        X = df[feature_cols].values.astype(np.float32)
        y = df['label'].values.astype(np.float32)

        # 处理无穷值
        X = np.nan_to_num(X, nan=0, posinf=0, neginf=0)

        logger.info(f"特征矩阵: {X.shape}, 正样本比例: {y.mean():.2%}")

        return X, y

    def _add_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """添加额外特征"""
        # 均线比率
        if '均线_5日' in df.columns:
            df['MA5_ratio'] = (df['收盘价'] / df['均线_5日'] - 1).astype(np.float32)
        if '均线_10日' in df.columns:
            df['MA10_ratio'] = (df['收盘价'] / df['均线_10日'] - 1).astype(np.float32)

        # 动量
        df['momentum'] = df.groupby('股票代码')['收盘价'].pct_change(5).astype(np.float32)

        # 成交量比率
        df['vol_ma5'] = df.groupby('股票代码')['成交量(手)'].transform(
            lambda x: x.rolling(5, min_periods=1).mean()
        )
        df['vol_ratio'] = (df['成交量(手)'] / df['vol_ma5']).astype(np.float32)

        return df

    def build_lstm_model(self, input_shape: tuple):
        """构建LSTM模型"""
        import tensorflow as tf
        from tensorflow.keras.models import Sequential
        from tensorflow.keras.layers import LSTM, Dense, Dropout, BatchNormalization
        from tensorflow.keras.optimizers import Adam

        model = Sequential([
            LSTM(64, return_sequences=True, input_shape=input_shape),
            Dropout(0.2),
            LSTM(32, return_sequences=False),
            Dropout(0.2),
            Dense(16, activation='relu'),
            BatchNormalization(),
            Dense(1, activation='sigmoid')
        ])

        model.compile(
            optimizer=Adam(learning_rate=0.001),
            loss='binary_crossentropy',
            metrics=['accuracy']
        )

        logger.info(f"LSTM模型参数: {model.count_params():,}")
        return model

    def build_transformer_model(self, input_shape: tuple):
        """构建简化的Transformer模型"""
        import tensorflow as tf
        from tensorflow.keras.models import Model
        from tensorflow.keras.layers import (
            Input, Dense, Dropout, LayerNormalization,
            MultiHeadAttention, GlobalAveragePooling1D
        )
        from tensorflow.keras.optimizers import Adam

        inputs = Input(shape=input_shape)

        # 多头注意力
        x = MultiHeadAttention(num_heads=4, key_dim=input_shape[-1])(inputs, inputs)
        x = Dropout(0.1)(x)
        x = LayerNormalization()(x + inputs)

        # 前馈网络
        ffn = Dense(64, activation='relu')(x)
        ffn = Dropout(0.1)(ffn)
        ffn = Dense(input_shape[-1])(ffn)
        x = LayerNormalization()(x + ffn)

        # 输出
        x = GlobalAveragePooling1D()(x)
        x = Dense(32, activation='relu')(x)
        x = Dropout(0.2)(x)
        outputs = Dense(1, activation='sigmoid')(x)

        model = Model(inputs, outputs)
        model.compile(
            optimizer=Adam(learning_rate=0.001),
            loss='binary_crossentropy',
            metrics=['accuracy']
        )

        logger.info(f"Transformer模型参数: {model.count_params():,}")
        return model

    def create_sequences(self, X: np.ndarray, y: np.ndarray, seq_len: int = 20) -> tuple:
        """创建时间序列数据"""
        X_seq, y_seq = [], []

        for i in range(len(X) - seq_len):
            X_seq.append(X[i:i+seq_len])
            y_seq.append(y[i+seq_len])

        return np.array(X_seq, dtype=np.float32), np.array(y_seq, dtype=np.float32)

    def train(self, model_type: str = 'lstm', epochs: int = 20, batch_size: int = 128):
        """训练模型"""
        logger.info(f"开始训练 {model_type.upper()} 模型...")

        # 加载数据
        df = self.load_data_chunked(chunk_size=50000)
        X, y = self.prepare_features(df)

        # 释放内存
        del df
        gc.collect()

        # 标准化
        from sklearn.preprocessing import StandardScaler
        self.scaler = StandardScaler()
        X = self.scaler.fit_transform(X)

        # 创建序列
        seq_len = 20
        X_seq, y_seq = self.create_sequences(X, y, seq_len)
        logger.info(f"序列数据: {X_seq.shape}")

        # 释放内存
        del X, y
        gc.collect()

        # 划分数据
        split_idx = int(len(X_seq) * 0.8)
        X_train, X_val = X_seq[:split_idx], X_seq[split_idx:]
        y_train, y_val = y_seq[:split_idx], y_seq[split_idx:]

        logger.info(f"训练集: {len(X_train)}, 验证集: {len(X_val)}")

        # 构建模型
        input_shape = (X_train.shape[1], X_train.shape[2])
        if model_type == 'lstm':
            self.model = self.build_lstm_model(input_shape)
        else:
            self.model = self.build_transformer_model(input_shape)

        # 回调
        from tensorflow.keras.callbacks import EarlyStopping, ReduceLROnPlateau
        callbacks = [
            EarlyStopping(patience=5, restore_best_weights=True, verbose=1),
            ReduceLROnPlateau(factor=0.5, patience=3, verbose=1)
        ]

        # 训练
        self.history = self.model.fit(
            X_train, y_train,
            validation_data=(X_val, y_val),
            epochs=epochs,
            batch_size=batch_size,
            callbacks=callbacks,
            verbose=1
        )

        # 评估
        val_loss, val_acc = self.model.evaluate(X_val, y_val, verbose=0)
        logger.info(f"验证集 - Loss: {val_loss:.4f}, Accuracy: {val_acc:.4f}")

        # 保存模型
        self.save_model(model_type)

        return self.history

    def save_model(self, model_type: str):
        """保存模型"""
        # 保存Keras模型
        model_path = self.model_dir / f'{model_type}_model.keras'
        self.model.save(model_path)
        logger.info(f"模型已保存: {model_path}")

        # 保存scaler
        scaler_path = self.model_dir / f'{model_type}_scaler.pkl'
        with open(scaler_path, 'wb') as f:
            pickle.dump(self.scaler, f)
        logger.info(f"Scaler已保存: {scaler_path}")

    def load_model(self, model_type: str):
        """加载模型"""
        import tensorflow as tf

        model_path = self.model_dir / f'{model_type}_model.keras'
        scaler_path = self.model_dir / f'{model_type}_scaler.pkl'

        if model_path.exists():
            self.model = tf.keras.models.load_model(model_path)
            logger.info(f"模型已加载: {model_path}")

        if scaler_path.exists():
            with open(scaler_path, 'rb') as f:
                self.scaler = pickle.load(f)
            logger.info(f"Scaler已加载: {scaler_path}")


def main():
    """主函数"""
    print("\n" + "=" * 60)
    print("优化的深度学习训练")
    print("=" * 60)

    trainer = OptimizedDeepLearning(
        data_path='C:/Users/55155/quant_trading_pdf/data/cleaned/cleaned_stocks.parquet'
    )

    # 训练LSTM
    print("\n--- 训练LSTM模型 ---")
    trainer.train(model_type='lstm', epochs=20, batch_size=128)

    # 训练Transformer
    print("\n--- 训练Transformer模型 ---")
    trainer.train(model_type='transformer', epochs=20, batch_size=128)

    print("\n" + "=" * 60)
    print("训练完成!")
    print("=" * 60)


if __name__ == '__main__':
    main()
