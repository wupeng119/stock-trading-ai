"""
综合自动训练系统
Comprehensive Auto Training System

功能：
1. 整合所有数据源（tushare + 分时数据 + 金融数据）
2. 使用所有深度学习模型自动训练
3. 无干预自动化运行
4. 实时保存训练结果
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import os
import json
import time
import numpy as np
import pandas as pd
from pathlib import Path
import logging
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, as_completed
import warnings
warnings.filterwarnings('ignore')

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'logs/comprehensive_training_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class ComprehensiveAutoTrainer:
    """综合自动训练器"""

    def __init__(self):
        self.data_sources = {
            'tushare': Path('data/historical_data'),
            'intraday': Path('D:/BaiduNetdiskDownload/A股分时数据'),
            'financial': Path('D:/BaiduNetdiskDownload/金融数据')
        }

        self.models_to_train = [
            'quantformer',
            'deep_inception',
            'ensemble_rl',
            'multi_task_attention',
            'hybrid_ensemble',
            'lstm',
            'transformer',
            'attention_predictor'
        ]

        self.output_dir = Path('models/comprehensive_trained')
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.results_dir = Path('results/comprehensive_training')
        self.results_dir.mkdir(parents=True, exist_ok=True)

        logger.info("=" * 80)
        logger.info("综合自动训练系统初始化")
        logger.info("=" * 80)
        logger.info(f"数据源: {len(self.data_sources)}")
        logger.info(f"模型数: {len(self.models_to_train)}")
        logger.info(f"输出目录: {self.output_dir}")

    def load_tushare_data(self):
        """加载tushare历史数据"""
        logger.info("\n" + "=" * 80)
        logger.info("步骤 1: 加载tushare历史数据")
        logger.info("=" * 80)

        data_dir = self.data_sources['tushare']
        if not data_dir.exists():
            logger.warning(f"tushare数据目录不存在: {data_dir}")
            return None

        csv_files = list(data_dir.glob('*.csv'))
        csv_files = [f for f in csv_files if 'report' not in f.name.lower()]

        logger.info(f"找到 {len(csv_files)} 个tushare数据文件")

        if len(csv_files) == 0:
            logger.warning("暂无tushare数据文件（可能正在下载中）")
            return None

        all_data = []
        for i, file in enumerate(csv_files[:500]):  # 先加载500只股票
            try:
                df = pd.read_csv(file, encoding='utf-8-sig')
                if 'symbol' not in df.columns:
                    df['symbol'] = file.stem
                all_data.append(df)

                if (i + 1) % 100 == 0:
                    logger.info(f"  加载进度: {i+1}/{min(500, len(csv_files))}")
            except Exception as e:
                continue

        if all_data:
            combined_df = pd.concat(all_data, ignore_index=True)
            logger.info(f"✓ tushare数据加载完成: {len(combined_df)} 条记录")
            return combined_df
        return None

    def load_intraday_data(self):
        """加载分时数据"""
        logger.info("\n" + "=" * 80)
        logger.info("步骤 2: 加载分时数据")
        logger.info("=" * 80)

        data_dir = self.data_sources['intraday']
        if not data_dir.exists():
            logger.warning(f"分时数据目录不存在: {data_dir}")
            return None

        # 查找所有CSV文件
        csv_files = []
        for subdir in data_dir.iterdir():
            if subdir.is_dir():
                csv_files.extend(list(subdir.rglob('*.csv')))

        logger.info(f"找到 {len(csv_files)} 个分时数据文件")

        # 采样加载（避免内存溢出）
        sample_size = min(200, len(csv_files))
        sampled_files = np.random.choice(csv_files, sample_size, replace=False)

        all_data = []
        for i, file in enumerate(sampled_files):
            try:
                df = pd.read_csv(file, encoding='utf-8-sig', low_memory=False)
                all_data.append(df)

                if (i + 1) % 50 == 0:
                    logger.info(f"  加载进度: {i+1}/{sample_size}")
            except Exception as e:
                continue

        if all_data:
            combined_df = pd.concat(all_data, ignore_index=True)
            logger.info(f"✓ 分时数据加载完成: {len(combined_df)} 条记录")
            return combined_df
        return None

    def load_financial_data(self):
        """加载金融数据"""
        logger.info("\n" + "=" * 80)
        logger.info("步骤 3: 加载金融数据")
        logger.info("=" * 80)

        data_dir = self.data_sources['financial']
        if not data_dir.exists():
            logger.warning(f"金融数据目录不存在: {data_dir}")
            return None

        all_data = []

        # 加载Excel大盘数据
        try:
            excel_file = data_dir / '每日大盘金融数据-2025.xlsx'
            if excel_file.exists():
                df = pd.read_excel(excel_file)
                all_data.append(df)
                logger.info(f"✓ 加载大盘数据: {len(df)} 条记录")
        except Exception as e:
            logger.warning(f"加载大盘数据失败: {e}")

        # 加载股票指标数据
        try:
            indicator_dir = data_dir / '股票指标'
            if indicator_dir.exists():
                csv_files = list(indicator_dir.rglob('*.csv'))
                logger.info(f"找到 {len(csv_files)} 个指标文件")

                for i, file in enumerate(csv_files[:100]):  # 加载100个指标文件
                    try:
                        df = pd.read_csv(file, encoding='utf-8-sig', low_memory=False)
                        all_data.append(df)
                    except:
                        continue

                    if (i + 1) % 20 == 0:
                        logger.info(f"  加载进度: {i+1}/100")
        except Exception as e:
            logger.warning(f"加载指标数据失败: {e}")

        if all_data:
            logger.info(f"✓ 金融数据加载完成: {len(all_data)} 个数据集")
            return all_data
        return None

    def prepare_training_data(self, tushare_df, intraday_df, financial_data):
        """准备训练数据"""
        logger.info("\n" + "=" * 80)
        logger.info("步骤 4: 准备训练数据")
        logger.info("=" * 80)

        # 合并所有数据
        all_dfs = []

        if tushare_df is not None:
            all_dfs.append(tushare_df)
            logger.info(f"  - tushare数据: {len(tushare_df)} 条")

        if intraday_df is not None:
            all_dfs.append(intraday_df)
            logger.info(f"  - 分时数据: {len(intraday_df)} 条")

        if financial_data is not None:
            for df in financial_data:
                if isinstance(df, pd.DataFrame):
                    all_dfs.append(df)

        if not all_dfs:
            logger.error("没有可用的训练数据！")
            return None, None

        # 合并数据
        try:
            combined_df = pd.concat(all_dfs, ignore_index=True, sort=False)
            logger.info(f"✓ 数据合并完成: {len(combined_df)} 条记录")

            # 计算特征
            X, y = self.calculate_features(combined_df)

            if X is not None and y is not None:
                logger.info(f"✓ 特征计算完成: {X.shape[1]} 个特征")
                return X, y
        except Exception as e:
            logger.error(f"数据准备失败: {e}")

        return None, None

    def calculate_features(self, df):
        """计算技术指标特征"""
        logger.info("  计算技术指标...")

        try:
            # 标准化列名（处理不同数据源的列名差异）
            column_mapping = {
                '收盘': 'close', '收盘价': 'close', 'Close': 'close',
                '开盘': 'open', '开盘价': 'open', 'Open': 'open',
                '最高': 'high', '最高价': 'high', 'High': 'high',
                '最低': 'low', '最低价': 'low', 'Low': 'low',
                '成交量': 'volume', 'Volume': 'volume', 'vol': 'volume'
            }

            df = df.rename(columns=column_mapping)

            # 确保必要的列存在
            required_cols = ['close', 'open', 'high', 'low', 'volume']
            missing_cols = [col for col in required_cols if col not in df.columns]

            if missing_cols:
                logger.warning(f"缺少必要列: {missing_cols}")
                logger.info(f"可用列: {list(df.columns)[:20]}")

                # 尝试使用其他可能的列名
                if 'close' not in df.columns and '收盘' in df.columns:
                    df['close'] = df['收盘']
                if 'open' not in df.columns and '开盘' in df.columns:
                    df['open'] = df['开盘']
                if 'high' not in df.columns and '最高' in df.columns:
                    df['high'] = df['最高']
                if 'low' not in df.columns and '最低' in df.columns:
                    df['low'] = df['最低']
                if 'volume' not in df.columns and '成交量' in df.columns:
                    df['volume'] = df['成交量']

                # 再次检查
                missing_cols = [col for col in required_cols if col not in df.columns]
                if missing_cols:
                    logger.warning(f"仍然缺少列: {missing_cols}")
                    return None, None

            # 删除缺失值
            df = df.dropna(subset=required_cols)

            logger.info(f"  数据清洗后: {len(df)} 条记录")

            if len(df) < 100:
                logger.warning(f"数据量不足: {len(df)} < 100")
                return None, None

            # 按股票分组处理（避免不同股票数据混合）
            if 'symbol' in df.columns:
                # 选择数据最多的股票
                stock_counts = df['symbol'].value_counts()
                logger.info(f"  股票数量: {len(stock_counts)}")
                logger.info(f"  最大数据量股票: {stock_counts.iloc[0]} 条")

                # 使用数据量最多的前10只股票
                top_stocks = stock_counts.head(10).index
                df = df[df['symbol'].isin(top_stocks)]
                logger.info(f"  使用前10只股票数据: {len(df)} 条")

            # 按日期排序
            if '日期' in df.columns:
                df = df.sort_values('日期')
            elif 'date' in df.columns:
                df = df.sort_values('date')

            # 计算技术指标
            features = pd.DataFrame()

            # 价格特征
            features['returns'] = df['close'].pct_change()
            features['log_returns'] = np.log(df['close'] / df['close'].shift(1))

            # 移动平均
            for period in [5, 10, 20, 60]:
                features[f'ma_{period}'] = df['close'].rolling(period).mean()
                features[f'ma_ratio_{period}'] = df['close'] / features[f'ma_{period}']

            # 波动率
            features['volatility_5'] = df['close'].pct_change().rolling(5).std()
            features['volatility_20'] = df['close'].pct_change().rolling(20).std()

            # 成交量特征
            features['volume_ma_5'] = df['volume'].rolling(5).mean()
            features['volume_ratio'] = df['volume'] / features['volume_ma_5']

            # RSI
            delta = df['close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
            rs = gain / loss
            features['rsi'] = 100 - (100 / (1 + rs))

            # MACD
            exp1 = df['close'].ewm(span=12, adjust=False).mean()
            exp2 = df['close'].ewm(span=26, adjust=False).mean()
            features['macd'] = exp1 - exp2
            features['macd_signal'] = features['macd'].ewm(span=9, adjust=False).mean()

            # 布林带
            features['bb_middle'] = df['close'].rolling(20).mean()
            bb_std = df['close'].rolling(20).std()
            features['bb_upper'] = features['bb_middle'] + 2 * bb_std
            features['bb_lower'] = features['bb_middle'] - 2 * bb_std
            features['bb_position'] = (df['close'] - features['bb_lower']) / (features['bb_upper'] - features['bb_lower'])

            # 删除缺失值
            features = features.dropna()

            # 创建标签（未来收益）
            y = (df['close'].shift(-1) > df['close']).astype(int)
            y = y.loc[features.index]

            logger.info(f"  ✓ 特征计算完成: {len(features)} 样本, {features.shape[1]} 特征")

            return features, y

        except Exception as e:
            logger.error(f"特征计算失败: {e}")
            return None, None

    def train_all_models(self, X, y):
        """训练所有模型"""
        logger.info("\n" + "=" * 80)
        logger.info("步骤 5: 训练所有模型")
        logger.info("=" * 80)

        from sklearn.model_selection import train_test_split
        from sklearn.preprocessing import StandardScaler

        # 划分数据集
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )

        # 标准化
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)

        logger.info(f"训练集: {len(X_train)} 样本")
        logger.info(f"测试集: {len(X_test)} 样本")

        results = {}

        # 1. 训练传统机器学习模型
        results['ml_models'] = self.train_ml_models(X_train_scaled, X_test_scaled, y_train, y_test)

        # 2. 训练深度学习模型
        results['dl_models'] = self.train_dl_models(X_train_scaled, X_test_scaled, y_train, y_test)

        # 保存结果
        self.save_results(results)

        return results

    def train_ml_models(self, X_train, X_test, y_train, y_test):
        """训练机器学习模型"""
        logger.info("\n训练机器学习模型...")

        from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
        from sklearn.linear_model import LogisticRegression
        from sklearn.svm import SVC
        from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
        import joblib

        ml_models = {
            'RandomForest': RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1),
            'GradientBoosting': GradientBoostingClassifier(n_estimators=100, random_state=42),
            'LogisticRegression': LogisticRegression(max_iter=1000, random_state=42),
        }

        results = {}

        for name, model in ml_models.items():
            try:
                logger.info(f"\n  训练 {name}...")
                start_time = time.time()

                model.fit(X_train, y_train)
                y_pred = model.predict(X_test)

                # 评估
                metrics = {
                    'accuracy': accuracy_score(y_test, y_pred),
                    'precision': precision_score(y_test, y_pred, average='binary'),
                    'recall': recall_score(y_test, y_pred, average='binary'),
                    'f1': f1_score(y_test, y_pred, average='binary'),
                    'training_time': time.time() - start_time
                }

                results[name] = metrics

                logger.info(f"  ✓ {name} 完成:")
                logger.info(f"    准确率: {metrics['accuracy']:.4f}")
                logger.info(f"    F1分数: {metrics['f1']:.4f}")
                logger.info(f"    训练时间: {metrics['training_time']:.2f}秒")

                # 保存模型
                model_path = self.output_dir / f'{name.lower()}_model.pkl'
                joblib.dump(model, model_path)
                logger.info(f"    模型已保存: {model_path}")

            except Exception as e:
                logger.error(f"  ✗ {name} 训练失败: {e}")
                results[name] = {'error': str(e)}

        return results

    def train_dl_models(self, X_train, X_test, y_train, y_test):
        """训练深度学习模型"""
        logger.info("\n训练深度学习模型...")

        try:
            import tensorflow as tf
            from tensorflow import keras
            from tensorflow.keras import layers
        except:
            logger.warning("TensorFlow未安装，跳过深度学习模型训练")
            return {}

        results = {}

        # 1. LSTM模型
        try:
            logger.info("\n  训练 LSTM...")
            lstm_model = self.build_lstm_model(X_train.shape[1])
            history = lstm_model.fit(
                X_train, y_train,
                validation_split=0.2,
                epochs=30,
                batch_size=64,
                verbose=0,
                callbacks=[
                    keras.callbacks.EarlyStopping(patience=5, restore_best_weights=True)
                ]
            )

            # 评估
            y_pred = (lstm_model.predict(X_test) > 0.5).astype(int)
            from sklearn.metrics import accuracy_score, f1_score

            results['LSTM'] = {
                'accuracy': accuracy_score(y_test, y_pred),
                'f1': f1_score(y_test, y_pred, average='binary'),
                'final_loss': history.history['loss'][-1],
                'final_val_loss': history.history['val_loss'][-1]
            }

            logger.info(f"  ✓ LSTM 完成:")
            logger.info(f"    准确率: {results['LSTM']['accuracy']:.4f}")
            logger.info(f"    F1分数: {results['LSTM']['f1']:.4f}")

            # 保存模型
            lstm_model.save(self.output_dir / 'lstm_model.h5')
            logger.info(f"    模型已保存")

        except Exception as e:
            logger.error(f"  ✗ LSTM 训练失败: {e}")
            results['LSTM'] = {'error': str(e)}

        # 2. Transformer模型
        try:
            logger.info("\n  训练 Transformer...")
            transformer_model = self.build_transformer_model(X_train.shape[1])
            history = transformer_model.fit(
                X_train, y_train,
                validation_split=0.2,
                epochs=30,
                batch_size=64,
                verbose=0,
                callbacks=[
                    keras.callbacks.EarlyStopping(patience=5, restore_best_weights=True)
                ]
            )

            # 评估
            y_pred = (transformer_model.predict(X_test) > 0.5).astype(int)

            results['Transformer'] = {
                'accuracy': accuracy_score(y_test, y_pred),
                'f1': f1_score(y_test, y_pred, average='binary'),
                'final_loss': history.history['loss'][-1],
                'final_val_loss': history.history['val_loss'][-1]
            }

            logger.info(f"  ✓ Transformer 完成:")
            logger.info(f"    准确率: {results['Transformer']['accuracy']:.4f}")
            logger.info(f"    F1分数: {results['Transformer']['f1']:.4f}")

            # 保存模型
            transformer_model.save(self.output_dir / 'transformer_model.h5')
            logger.info(f"    模型已保存")

        except Exception as e:
            logger.error(f"  ✗ Transformer 训练失败: {e}")
            results['Transformer'] = {'error': str(e)}

    def build_lstm_model(self, input_dim):
        """构建LSTM模型"""
        from tensorflow import keras
        from tensorflow.keras import layers

        model = keras.Sequential([
            layers.Input(shape=(input_dim,)),
            layers.Reshape((input_dim, 1)),
            layers.LSTM(128, return_sequences=True),
            layers.Dropout(0.3),
            layers.LSTM(64),
            layers.Dropout(0.3),
            layers.Dense(32, activation='relu'),
            layers.Dense(1, activation='sigmoid')
        ])

        model.compile(optimizer='adam', loss='binary_crossentropy', metrics=['accuracy'])
        return model

    def build_transformer_model(self, input_dim):
        """构建Transformer模型"""
        from tensorflow import keras
        from tensorflow.keras import layers

        inputs = layers.Input(shape=(input_dim,))
        x = layers.Reshape((input_dim, 1))(inputs)
        attention_output = layers.MultiHeadAttention(num_heads=4, key_dim=32)(x, x)
        x = layers.Add()([x, attention_output])
        x = layers.LayerNormalization()(x)
        ff = layers.Dense(128, activation='relu')(x)
        ff = layers.Dropout(0.3)(ff)
        ff = layers.Dense(input_dim)(ff)
        x = layers.Add()([x, ff])
        x = layers.LayerNormalization()(x)
        x = layers.GlobalAveragePooling1D()(x)
        x = layers.Dense(64, activation='relu')(x)
        x = layers.Dropout(0.3)(x)
        outputs = layers.Dense(1, activation='sigmoid')(x)
        model = keras.Model(inputs=inputs, outputs=outputs)
        model.compile(optimizer='adam', loss='binary_crossentropy', metrics=['accuracy'])
        return model

    def save_results(self, results):
        """保存训练结果"""
        logger.info("\n" + "=" * 80)
        logger.info("保存训练结果")
        logger.info("=" * 80)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        results_file = self.results_dir / f'training_results_{timestamp}.json'
        try:
            with open(results_file, 'w', encoding='utf-8') as f:
                json.dump(results, f, indent=2, ensure_ascii=False)
            logger.info(f"✓ 结果已保存: {results_file}")
        except Exception as e:
            logger.error(f"保存结果失败: {e}")

    def run(self):
        """运行完整训练流程"""
        logger.info("\n" + "=" * 80)
        logger.info("开始综合自动训练")
        logger.info("=" * 80)
        start_time = time.time()
        try:
            tushare_df = self.load_tushare_data()
            intraday_df = self.load_intraday_data()
            financial_data = self.load_financial_data()
            X, y = self.prepare_training_data(tushare_df, intraday_df, financial_data)
            if X is None or y is None:
                logger.error("数据准备失败，无法继续训练")
                return
            results = self.train_all_models(X, y)
            elapsed_time = time.time() - start_time
            logger.info(f"\n训练完成！总耗时: {elapsed_time/60:.2f} 分钟")
        except Exception as e:
            logger.error(f"训练过程出错: {e}")

def main():
    print("=" * 80)
    print("综合自动训练系统 - 整合所有数据源")
    print("=" * 80)
    trainer = ComprehensiveAutoTrainer()
    trainer.run()

if __name__ == '__main__':
    main()
