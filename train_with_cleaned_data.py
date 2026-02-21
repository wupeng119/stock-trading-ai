"""
使用清洗后的数据训练深度学习模型
数据源：data/cleaned/cleaned_stocks.parquet
模型：LSTM + Transformer 混合架构
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import pandas as pd
import numpy as np
from pathlib import Path
import logging
from datetime import datetime
from sklearn.preprocessing import MinMaxScaler, StandardScaler
from sklearn.model_selection import train_test_split
import warnings
warnings.filterwarnings('ignore')

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class CleanedDataTrainer:
    """使用清洗后数据的训练器"""

    # 特征列（从原始数据中提取）
    FEATURE_COLS = [
        '开盘价', '最高价', '最低价', '收盘价', '成交量(手)', '成交额(元)',
        '换手率(%)', '涨幅(%)', '振幅%',
        '均线_5日', '均线_10日', '均线_20日', '均线_60日', '均线_120日', '均线_250日',
        'RSI_6日指标', 'RSI_12日指标', 'RSI_24日指标',
        'BOLL_中轨', 'BOLL_上轨', 'BOLL_下轨'
    ]

    def __init__(self, data_path: str = None):
        """
        初始化训练器

        参数:
            data_path: 清洗后数据路径
        """
        # 使用绝对路径
        default_path = Path(__file__).parent / 'data' / 'cleaned' / 'cleaned_stocks.parquet'
        self.data_path = Path(data_path) if data_path else default_path
        self.model_dir = Path('data/models')
        self.model_dir.mkdir(parents=True, exist_ok=True)

        self.scaler = StandardScaler()
        self.data = None
        self.X_train = None
        self.X_val = None
        self.X_test = None
        self.y_train = None
        self.y_val = None
        self.y_test = None

        logger.info(f"训练器初始化完成")
        logger.info(f"数据路径: {self.data_path}")

    def load_data(self) -> pd.DataFrame:
        """加载清洗后的数据"""
        logger.info("加载清洗后的数据...")

        if not self.data_path.exists():
            raise FileNotFoundError(f"数据文件不存在: {self.data_path}")

        self.data = pd.read_parquet(self.data_path)
        logger.info(f"加载完成: {len(self.data)} 条记录, {self.data['股票代码'].nunique()} 只股票")

        return self.data

    def prepare_features(self, data: pd.DataFrame = None) -> tuple:
        """
        准备特征和标签

        返回:
            X: 特征矩阵
            y: 标签（次日涨跌）
        """
        if data is None:
            data = self.data

        if data is None:
            raise ValueError("请先加载数据")

        logger.info("准备特征和标签...")

        # 确保日期排序
        data = data.sort_values(['股票代码', '日期']).reset_index(drop=True)

        # 选择可用的特征列
        available_features = [col for col in self.FEATURE_COLS if col in data.columns]
        logger.info(f"可用特征: {len(available_features)} 个")

        # 添加额外的技术指标
        data = self._add_technical_features(data)

        # 更新特征列表
        extra_features = ['MA5_ratio', 'MA10_ratio', 'MA20_ratio', 'price_momentum',
                         'volume_ratio', 'price_range', 'close_position']
        available_features.extend([f for f in extra_features if f in data.columns])

        # 创建标签：次日涨跌（1=涨，0=跌）
        data['next_return'] = data.groupby('股票代码')['收盘价'].shift(-1) / data['收盘价'] - 1
        data['label'] = (data['next_return'] > 0).astype(int)

        # 删除缺失值
        data = data.dropna(subset=available_features + ['label'])

        # 提取特征和标签
        X = data[available_features].values
        y = data['label'].values

        logger.info(f"特征矩阵形状: {X.shape}")
        logger.info(f"正样本比例: {y.mean():.2%}")

        return X, y, data

    def _add_technical_features(self, data: pd.DataFrame) -> pd.DataFrame:
        """添加额外的技术指标"""
        logger.info("计算额外技术指标...")

        # 价格相对均线位置
        if '均线_5日' in data.columns:
            data['MA5_ratio'] = data['收盘价'] / data['均线_5日'] - 1
        if '均线_10日' in data.columns:
            data['MA10_ratio'] = data['收盘价'] / data['均线_10日'] - 1
        if '均线_20日' in data.columns:
            data['MA20_ratio'] = data['收盘价'] / data['均线_20日'] - 1

        # 价格动量
        data['price_momentum'] = data.groupby('股票代码')['收盘价'].pct_change(5)

        # 成交量比率
        data['volume_ma5'] = data.groupby('股票代码')['成交量(手)'].transform(
            lambda x: x.rolling(5, min_periods=1).mean()
        )
        data['volume_ratio'] = data['成交量(手)'] / data['volume_ma5']

        # 价格区间位置
        data['price_range'] = (data['收盘价'] - data['最低价']) / (data['最高价'] - data['最低价'] + 1e-8)

        # 收盘价在当日区间的位置
        data['close_position'] = (data['收盘价'] - data['开盘价']) / (data['最高价'] - data['最低价'] + 1e-8)

        return data

    def split_data(self, X, y, test_size=0.2, val_size=0.1, max_samples=100000):
        """
        划分训练集、验证集、测试集

        参数:
            test_size: 测试集比例
            val_size: 验证集比例
            max_samples: 最大样本数（防止内存溢出）
        """
        logger.info("划分数据集...")

        # 如果数据量太大，进行采样
        if len(X) > max_samples:
            logger.info(f"数据量过大({len(X)})，采样至 {max_samples} 条")
            indices = np.random.choice(len(X), max_samples, replace=False)
            indices = np.sort(indices)  # 保持时间顺序
            X = X[indices]
            y = y[indices]

        # 先分出测试集
        X_temp, self.X_test, y_temp, self.y_test = train_test_split(
            X, y, test_size=test_size, random_state=42, shuffle=False
        )

        # 再分出验证集
        val_ratio = val_size / (1 - test_size)
        self.X_train, self.X_val, self.y_train, self.y_val = train_test_split(
            X_temp, y_temp, test_size=val_ratio, random_state=42, shuffle=False
        )

        logger.info(f"训练集: {len(self.X_train)} 样本")
        logger.info(f"验证集: {len(self.X_val)} 样本")
        logger.info(f"测试集: {len(self.X_test)} 样本")

    def scale_features(self):
        """标准化特征"""
        logger.info("标准化特征...")

        # 处理无穷值和NaN
        self.X_train = np.nan_to_num(self.X_train, nan=0, posinf=0, neginf=0)
        self.X_val = np.nan_to_num(self.X_val, nan=0, posinf=0, neginf=0)
        self.X_test = np.nan_to_num(self.X_test, nan=0, posinf=0, neginf=0)

        # 拟合并转换
        self.X_train = self.scaler.fit_transform(self.X_train)
        self.X_val = self.scaler.transform(self.X_val)
        self.X_test = self.scaler.transform(self.X_test)

        logger.info("特征标准化完成")

    def train_deep_learning(self, model_type='lstm', epochs=50, batch_size=64):
        """
        训练深度学习模型

        参数:
            model_type: 模型类型 ('lstm', 'transformer', 'hybrid')
            epochs: 训练轮数
            batch_size: 批次大小
        """
        logger.info(f"开始训练 {model_type.upper()} 模型...")

        try:
            from deep_learning_models import DeepLearningModels, TENSORFLOW_AVAILABLE

            if not TENSORFLOW_AVAILABLE:
                logger.error("TensorFlow未安装，无法训练深度学习模型")
                return None

            # 初始化模型
            n_features = self.X_train.shape[1]
            dl_models = DeepLearningModels(sequence_length=60, n_features=n_features)

            # 训练模型
            if model_type == 'hybrid':
                # 训练LSTM和Transformer，然后集成
                logger.info("训练混合模型...")

                # LSTM
                history_lstm = dl_models.train_model(
                    'lstm',
                    self.X_train, self.y_train,
                    self.X_val, self.y_val,
                    epochs=epochs,
                    batch_size=batch_size
                )

                # Transformer
                history_transformer = dl_models.train_model(
                    'transformer',
                    self.X_train, self.y_train,
                    self.X_val, self.y_val,
                    epochs=epochs,
                    batch_size=batch_size
                )

                # 保存模型
                dl_models.save_model('lstm')
                dl_models.save_model('transformer')

                return {'lstm': history_lstm, 'transformer': history_transformer}

            else:
                history = dl_models.train_model(
                    model_type,
                    self.X_train, self.y_train,
                    self.X_val, self.y_val,
                    epochs=epochs,
                    batch_size=batch_size
                )

                # 保存模型
                dl_models.save_model(model_type)

                return history

        except ImportError as e:
            logger.error(f"导入深度学习模块失败: {e}")
            return None

    def train_sklearn_models(self):
        """训练sklearn模型作为基线"""
        logger.info("训练sklearn基线模型...")

        from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
        from sklearn.linear_model import LogisticRegression
        from sklearn.metrics import accuracy_score, classification_report, roc_auc_score

        results = {}

        # 随机森林
        logger.info("训练随机森林...")
        rf = RandomForestClassifier(n_estimators=100, max_depth=10, random_state=42, n_jobs=-1)
        rf.fit(self.X_train, self.y_train)
        rf_pred = rf.predict(self.X_test)
        rf_prob = rf.predict_proba(self.X_test)[:, 1]
        results['RandomForest'] = {
            'accuracy': accuracy_score(self.y_test, rf_pred),
            'auc': roc_auc_score(self.y_test, rf_prob),
            'model': rf
        }
        logger.info(f"随机森林 - 准确率: {results['RandomForest']['accuracy']:.4f}, AUC: {results['RandomForest']['auc']:.4f}")

        # 梯度提升
        logger.info("训练梯度提升...")
        gb = GradientBoostingClassifier(n_estimators=100, max_depth=5, random_state=42)
        gb.fit(self.X_train, self.y_train)
        gb_pred = gb.predict(self.X_test)
        gb_prob = gb.predict_proba(self.X_test)[:, 1]
        results['GradientBoosting'] = {
            'accuracy': accuracy_score(self.y_test, gb_pred),
            'auc': roc_auc_score(self.y_test, gb_prob),
            'model': gb
        }
        logger.info(f"梯度提升 - 准确率: {results['GradientBoosting']['accuracy']:.4f}, AUC: {results['GradientBoosting']['auc']:.4f}")

        # 逻辑回归
        logger.info("训练逻辑回归...")
        lr = LogisticRegression(max_iter=1000, random_state=42)
        lr.fit(self.X_train, self.y_train)
        lr_pred = lr.predict(self.X_test)
        lr_prob = lr.predict_proba(self.X_test)[:, 1]
        results['LogisticRegression'] = {
            'accuracy': accuracy_score(self.y_test, lr_pred),
            'auc': roc_auc_score(self.y_test, lr_prob),
            'model': lr
        }
        logger.info(f"逻辑回归 - 准确率: {results['LogisticRegression']['accuracy']:.4f}, AUC: {results['LogisticRegression']['auc']:.4f}")

        # 保存最佳模型
        best_model_name = max(results, key=lambda x: results[x]['auc'])
        best_model = results[best_model_name]['model']

        import pickle
        model_path = self.model_dir / 'best_sklearn_model.pkl'
        with open(model_path, 'wb') as f:
            pickle.dump({
                'model': best_model,
                'scaler': self.scaler,
                'model_name': best_model_name,
                'metrics': results[best_model_name]
            }, f)
        logger.info(f"最佳模型 {best_model_name} 已保存: {model_path}")

        return results

    def run_full_training(self, use_deep_learning=True, epochs=30):
        """
        运行完整训练流程

        参数:
            use_deep_learning: 是否使用深度学习
            epochs: 深度学习训练轮数
        """
        print("\n" + "=" * 60)
        print("🚀 开始训练流程")
        print("=" * 60)

        # 1. 加载数据
        self.load_data()

        # 2. 准备特征
        X, y, _ = self.prepare_features()

        # 3. 划分数据
        self.split_data(X, y)

        # 4. 标准化
        self.scale_features()

        # 5. 训练sklearn基线模型
        print("\n" + "-" * 40)
        print("训练sklearn基线模型")
        print("-" * 40)
        sklearn_results = self.train_sklearn_models()

        # 6. 训练深度学习模型
        dl_results = None
        if use_deep_learning:
            print("\n" + "-" * 40)
            print("训练深度学习模型")
            print("-" * 40)
            dl_results = self.train_deep_learning(model_type='lstm', epochs=epochs)

        # 7. 输出结果
        print("\n" + "=" * 60)
        print("📊 训练结果汇总")
        print("=" * 60)

        print("\n【sklearn模型】")
        for name, result in sklearn_results.items():
            print(f"  {name}: 准确率={result['accuracy']:.4f}, AUC={result['auc']:.4f}")

        if dl_results:
            print("\n【深度学习模型】")
            print("  训练完成，模型已保存")

        print("\n" + "=" * 60)
        print("✅ 训练完成!")
        print("=" * 60)

        return sklearn_results, dl_results


def main():
    """主函数"""
    print("\n" + "=" * 60)
    print("📊 使用清洗后数据训练模型")
    print("=" * 60)

    # 创建训练器
    trainer = CleanedDataTrainer()

    # 检查数据文件
    if not trainer.data_path.exists():
        print(f"\n❌ 数据文件不存在: {trainer.data_path}")
        print("请先运行 data_cleaner.py 生成清洗后的数据")
        return

    # 询问是否使用深度学习
    print("\n是否训练深度学习模型？(需要TensorFlow)")
    print("输入 y 训练深度学习，其他仅训练sklearn模型: ", end='')

    try:
        choice = input().strip().lower()
        use_dl = (choice == 'y')
    except:
        use_dl = False

    # 运行训练
    trainer.run_full_training(use_deep_learning=use_dl, epochs=30)


if __name__ == '__main__':
    main()
