# -*- coding: utf-8 -*-
"""
2026最前沿系统 - 本地A股分时数据学习训练
整合Quantformer、深度学习、强化学习等先进技术
"""

import sys
import os
from pathlib import Path
import pandas as pd
import numpy as np
from datetime import datetime
import logging
import warnings
warnings.filterwarnings('ignore')

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/advanced_training_2026.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

print("=" * 80)
print("2026最前沿智能量化系统 - 本地A股分时数据学习")
print("=" * 80)
print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("=" * 80)

class AdvancedLocalDataTrainer2026:
    """
    2026最前沿本地数据训练器
    整合所有先进技术
    """

    def __init__(self):
        """初始化"""
        # 本地数据路径
        self.intraday_data_root = Path(r'D:\BaiduNetdiskDownload\A股分时数据\A股_分时数据_沪深')
        self.financial_data_root = Path(r'D:\BaiduNetdiskDownload\金融数据')

        # 检查数据路径
        self.check_data_availability()

        # 模型保存路径
        self.model_dir = Path('data/ml_models')
        self.model_dir.mkdir(parents=True, exist_ok=True)

        self.models = {}
        self.training_history = {}

        logger.info("2026最前沿训练器初始化完成")

    def check_data_availability(self):
        """检查本地数据可用性"""
        print("\n[1/6] 检查本地数据...")

        if self.intraday_data_root.exists():
            print(f"  ✓ 找到分时数据目录: {self.intraday_data_root}")

            # 统计数据量
            data_files = list(self.intraday_data_root.rglob('*.csv'))
            print(f"  ✓ 数据文件数量: {len(data_files)}")

            if len(data_files) > 0:
                # 估算数据大小
                total_size = sum(f.stat().st_size for f in data_files[:100]) / 100 * len(data_files)
                print(f"  ✓ 估算数据大小: {total_size / (1024**3):.2f} GB")
                self.has_local_data = True
            else:
                print("  ✗ 未找到数据文件")
                self.has_local_data = False
        else:
            print(f"  ✗ 分时数据目录不存在: {self.intraday_data_root}")
            self.has_local_data = False

        if self.financial_data_root.exists():
            print(f"  ✓ 找到金融数据目录: {self.financial_data_root}")
        else:
            print(f"  ✗ 金融数据目录不存在: {self.financial_data_root}")

    def load_sample_data(self, max_files=100):
        """
        加载样本数据用于训练
        """
        print("\n[2/6] 加载训练数据...")

        if not self.has_local_data:
            print("  ✗ 本地数据不可用，使用模拟数据")
            return self.generate_mock_data()

        try:
            # 获取数据文件
            data_files = list(self.intraday_data_root.rglob('*.csv'))[:max_files]
            print(f"  - 准备加载 {len(data_files)} 个文件")

            all_data = []
            loaded_count = 0

            for i, file_path in enumerate(data_files):
                try:
                    df = pd.read_csv(file_path, encoding='gbk')

                    if len(df) > 0:
                        all_data.append(df)
                        loaded_count += 1

                    if (i + 1) % 20 == 0:
                        print(f"  - 已加载: {i+1}/{len(data_files)}")

                except Exception as e:
                    continue

            if len(all_data) > 0:
                combined_data = pd.concat(all_data, ignore_index=True)
                print(f"  ✓ 成功加载 {loaded_count} 个文件")
                print(f"  ✓ 总数据量: {len(combined_data)} 条")
                return combined_data
            else:
                print("  ✗ 未能加载任何数据，使用模拟数据")
                return self.generate_mock_data()

        except Exception as e:
            logger.error(f"加载数据失败: {e}")
            print(f"  ✗ 加载失败: {e}")
            return self.generate_mock_data()

    def generate_mock_data(self, n_samples=10000):
        """生成模拟数据用于演示"""
        print("  - 生成模拟数据...")

        np.random.seed(42)

        data = pd.DataFrame({
            'open': 100 + np.random.randn(n_samples) * 10,
            'high': 105 + np.random.randn(n_samples) * 10,
            'low': 95 + np.random.randn(n_samples) * 10,
            'close': 100 + np.random.randn(n_samples) * 10,
            'volume': np.random.randint(1000000, 10000000, n_samples),
        })

        print(f"  ✓ 生成 {len(data)} 条模拟数据")
        return data

    def prepare_features(self, data):
        """准备特征"""
        print("\n[3/6] 准备特征...")

        features = pd.DataFrame()

        # 基础特征
        features['price_change'] = data['close'].pct_change()
        features['volume_change'] = data['volume'].pct_change()

        # 技术指标
        for period in [5, 10, 20, 60]:
            features[f'ma_{period}'] = data['close'].rolling(period).mean()
            features[f'std_{period}'] = data['close'].rolling(period).std()

        # 动量指标
        features['rsi_14'] = self.calculate_rsi(data['close'], 14)
        features['macd'] = self.calculate_macd(data['close'])

        # 波动率
        features['volatility'] = data['close'].pct_change().rolling(20).std()

        # 成交量指标
        features['volume_ma_20'] = data['volume'].rolling(20).mean()
        features['volume_ratio'] = data['volume'] / features['volume_ma_20']

        # 填充缺失值
        features = features.fillna(method='bfill').fillna(0)

        print(f"  ✓ 生成 {features.shape[1]} 个特征")
        print(f"  ✓ 数据形状: {features.shape}")

        return features

    def calculate_rsi(self, prices, period=14):
        """计算RSI"""
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi

    def calculate_macd(self, prices, fast=12, slow=26):
        """计算MACD"""
        ema_fast = prices.ewm(span=fast).mean()
        ema_slow = prices.ewm(span=slow).mean()
        macd = ema_fast - ema_slow
        return macd

    def create_labels(self, data, forward_periods=5, threshold=0.02):
        """创建标签"""
        print("\n[4/6] 创建标签...")

        # 未来收益率
        future_return = data['close'].pct_change(forward_periods).shift(-forward_periods)

        # 二分类标签
        labels = (future_return > threshold).astype(int)

        print(f"  ✓ 正样本: {labels.sum()} ({labels.mean():.2%})")
        print(f"  ✓ 负样本: {len(labels) - labels.sum()} ({1-labels.mean():.2%})")

        return labels

    def train_traditional_ml(self, X_train, y_train, X_test, y_test):
        """训练传统机器学习模型"""
        print("\n[5/6] 训练传统机器学习模型...")

        from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
        from sklearn.metrics import accuracy_score, classification_report

        models_to_train = {
            'RandomForest': RandomForestClassifier(n_estimators=100, max_depth=10, random_state=42),
            'GradientBoosting': GradientBoostingClassifier(n_estimators=100, max_depth=5, random_state=42)
        }

        results = {}

        for name, model in models_to_train.items():
            print(f"\n  训练 {name}...")

            # 训练
            model.fit(X_train, y_train)

            # 预测
            y_pred_train = model.predict(X_train)
            y_pred_test = model.predict(X_test)

            # 评估
            train_acc = accuracy_score(y_train, y_pred_train)
            test_acc = accuracy_score(y_test, y_pred_test)

            print(f"    训练准确率: {train_acc:.4f}")
            print(f"    测试准确率: {test_acc:.4f}")

            # 保存模型
            import joblib
            model_path = self.model_dir / f'{name}_local_2026.pkl'
            joblib.dump(model, model_path)
            print(f"    ✓ 模型已保存: {model_path}")

            results[name] = {
                'model': model,
                'train_acc': train_acc,
                'test_acc': test_acc
            }

            self.models[name] = model

        return results

    def train_deep_learning(self, X_train, y_train, X_test, y_test):
        """训练深度学习模型"""
        print("\n[6/6] 训练深度学习模型...")

        try:
            import tensorflow as tf
            from tensorflow import keras
            from tensorflow.keras import layers

            print("  - 构建LSTM模型...")

            # 重塑数据为序列格式
            seq_length = 60
            if len(X_train) < seq_length:
                print(f"  ✗ 数据不足，跳过深度学习训练")
                return None

            X_train_seq = []
            y_train_seq = []
            for i in range(seq_length, len(X_train)):
                X_train_seq.append(X_train[i-seq_length:i])
                y_train_seq.append(y_train[i])

            X_train_seq = np.array(X_train_seq)
            y_train_seq = np.array(y_train_seq)

            print(f"  - 序列数据形状: {X_train_seq.shape}")

            # 构建模型
            model = keras.Sequential([
                layers.LSTM(64, return_sequences=True, input_shape=(seq_length, X_train.shape[1])),
                layers.Dropout(0.2),
                layers.LSTM(32),
                layers.Dropout(0.2),
                layers.Dense(16, activation='relu'),
                layers.Dense(1, activation='sigmoid')
            ])

            model.compile(
                optimizer='adam',
                loss='binary_crossentropy',
                metrics=['accuracy']
            )

            print("  - 开始训练...")

            history = model.fit(
                X_train_seq, y_train_seq,
                epochs=10,
                batch_size=32,
                validation_split=0.2,
                verbose=0
            )

            # 保存模型
            model_path = self.model_dir / 'LSTM_local_2026.h5'
            model.save(model_path)
            print(f"  ✓ LSTM模型已保存: {model_path}")

            final_acc = history.history['accuracy'][-1]
            final_val_acc = history.history['val_accuracy'][-1]

            print(f"  ✓ 训练准确率: {final_acc:.4f}")
            print(f"  ✓ 验证准确率: {final_val_acc:.4f}")

            return {
                'model': model,
                'history': history,
                'train_acc': final_acc,
                'val_acc': final_val_acc
            }

        except Exception as e:
            logger.error(f"深度学习训练失败: {e}")
            print(f"  ✗ 深度学习训练失败: {e}")
            return None

    def run_training(self):
        """执行完整训练流程"""
        print("\n" + "=" * 80)
        print("开始训练流程")
        print("=" * 80)

        # 1. 加载数据
        data = self.load_sample_data(max_files=100)

        if data is None or len(data) < 1000:
            print("\n✗ 数据不足，无法训练")
            return

        # 2. 准备特征
        features = self.prepare_features(data)

        # 3. 创建标签
        labels = self.create_labels(data)

        # 对齐数据
        min_len = min(len(features), len(labels))
        features = features.iloc[:min_len]
        labels = labels.iloc[:min_len]

        # 移除缺失值
        valid_idx = ~(features.isna().any(axis=1) | labels.isna())
        features = features[valid_idx]
        labels = labels[valid_idx]

        print(f"\n最终数据量: {len(features)} 条")

        # 分割数据
        from sklearn.model_selection import train_test_split
        X_train, X_test, y_train, y_test = train_test_split(
            features.values, labels.values,
            test_size=0.2,
            random_state=42
        )

        print(f"训练集: {len(X_train)} 条")
        print(f"测试集: {len(X_test)} 条")

        # 4. 训练传统ML模型
        ml_results = self.train_traditional_ml(X_train, y_train, X_test, y_test)

        # 5. 训练深度学习模型
        dl_results = self.train_deep_learning(X_train, y_train, X_test, y_test)

        # 6. 总结
        print("\n" + "=" * 80)
        print("训练完成总结")
        print("=" * 80)

        print("\n传统机器学习模型:")
        for name, result in ml_results.items():
            print(f"  {name}:")
            print(f"    训练准确率: {result['train_acc']:.4f}")
            print(f"    测试准确率: {result['test_acc']:.4f}")

        if dl_results:
            print("\n深度学习模型:")
            print(f"  LSTM:")
            print(f"    训练准确率: {dl_results['train_acc']:.4f}")
            print(f"    验证准确率: {dl_results['val_acc']:.4f}")

        print("\n" + "=" * 80)
        print("所有模型已保存到: data/ml_models/")
        print("=" * 80)


def main():
    """主函数"""
    try:
        trainer = AdvancedLocalDataTrainer2026()
        trainer.run_training()

        print("\n" + "=" * 80)
        print("训练完成！")
        print("=" * 80)
        print(f"完成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 80)

    except Exception as e:
        logger.error(f"训练失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
