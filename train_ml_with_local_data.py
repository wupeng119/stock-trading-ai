"""
使用本地数据进行机器学习训练
整合483GB本地数据，训练更强大的模型
"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from pathlib import Path
import pandas as pd
import numpy as np
from datetime import datetime
import logging
import pickle
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
import warnings
warnings.filterwarnings('ignore')

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/ml_training_local_data.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class LocalDataMLTrainer:
    """使用本地数据的机器学习训练器"""

    def __init__(self):
        """初始化"""
        self.intraday_data_root = Path(r'D:\BaiduNetdiskDownload\A股分时数据\A股_分时数据_沪深')
        self.financial_data_root = Path(r'D:\BaiduNetdiskDownload\金融数据')

        self.models = {}
        self.scalers = {}
        self.model_dir = Path('data/ml_models')
        self.model_dir.mkdir(parents=True, exist_ok=True)

        logger.info("本地数据ML训练器初始化完成")

    def load_intraday_data(self, years=[2023, 2024], timeframe='60分钟', max_stocks=200):
        """
        加载分时数据用于训练

        参数:
            years: 年份列表
            timeframe: 时间周期
            max_stocks: 最大股票数量

        返回:
            DataFrame: 分时数据
        """
        logger.info(f"加载分时数据: {years}, {timeframe}, 最多{max_stocks}只股票")

        try:
            from fast_data_loader import FastDataLoader

            loader = FastDataLoader(str(self.intraday_data_root))

            data = loader.load_intraday_data_fast(
                timeframe=timeframe,
                years=years,
                max_stocks=max_stocks
            )

            if not data.empty:
                logger.info(f"✓ 加载成功: {len(data)} 条记录, {data['代码'].nunique()} 只股票")
                return data
            else:
                logger.warning("加载的数据为空")
                return pd.DataFrame()

        except Exception as e:
            logger.error(f"加载分时数据失败: {e}")
            import traceback
            traceback.print_exc()
            return pd.DataFrame()

    def extract_features(self, data):
        """
        从分时数据中提取特征

        参数:
            data: 分时数据

        返回:
            DataFrame: 特征数据
        """
        logger.info("提取特征...")

        features_list = []

        # 按股票分组处理
        for code, group in data.groupby('代码'):
            try:
                df = group.sort_values('时间').copy()

                if len(df) < 50:  # 数据太少跳过
                    continue

                # 计算技术指标
                df['ma5'] = df['收盘价'].rolling(window=5).mean()
                df['ma10'] = df['收盘价'].rolling(window=10).mean()
                df['ma20'] = df['收盘价'].rolling(window=20).mean()

                # RSI
                delta = df['收盘价'].diff()
                gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
                loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
                rs = gain / loss
                df['rsi'] = 100 - (100 / (1 + rs))

                # 成交量指标
                df['vol_ma5'] = df['成交量'].rolling(window=5).mean()
                df['volume_ratio'] = df['成交量'] / df['vol_ma5']

                # 价格变化
                df['price_change'] = df['收盘价'].pct_change()
                df['price_change_5'] = df['收盘价'].pct_change(periods=5)

                # 波动率
                df['volatility'] = df['price_change'].rolling(window=20).std()

                # 生成标签：未来5个周期的收益率
                df['future_return'] = df['收盘价'].shift(-5) / df['收盘价'] - 1
                df['label'] = (df['future_return'] > 0.02).astype(int)  # 涨幅>2%为1

                # 删除NaN
                df = df.dropna()

                if len(df) > 0:
                    features_list.append(df)

            except Exception as e:
                logger.warning(f"处理{code}失败: {e}")
                continue

        if features_list:
            all_features = pd.concat(features_list, ignore_index=True)
            logger.info(f"✓ 特征提取完成: {len(all_features)} 条样本")
            return all_features
        else:
            logger.warning("没有提取到特征")
            return pd.DataFrame()

    def train_models(self, features_df):
        """
        训练机器学习模型

        参数:
            features_df: 特征数据

        返回:
            dict: 训练结果
        """
        logger.info("=" * 80)
        logger.info("开始训练模型...")
        logger.info("=" * 80)

        # 准备特征和标签
        feature_columns = ['ma5', 'ma10', 'ma20', 'rsi', 'volume_ratio',
                          'price_change', 'price_change_5', 'volatility']

        X = features_df[feature_columns].values
        y = features_df['label'].values

        logger.info(f"训练数据: {len(X)} 个样本, {X.shape[1]} 个特征")
        logger.info(f"正样本: {sum(y==1)} ({sum(y==1)/len(y)*100:.1f}%)")
        logger.info(f"负样本: {sum(y==0)} ({sum(y==0)/len(y)*100:.1f}%)")

        # 划分训练集和测试集
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )

        logger.info(f"训练集: {len(X_train)} 样本")
        logger.info(f"测试集: {len(X_test)} 样本")

        # 特征标准化
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)

        self.scalers['main'] = scaler

        # 训练多个模型
        models_to_train = {
            'RandomForest': RandomForestClassifier(
                n_estimators=100,
                max_depth=10,
                random_state=42,
                n_jobs=-1
            ),
            'GradientBoosting': GradientBoostingClassifier(
                n_estimators=100,
                max_depth=5,
                random_state=42
            )
        }

        results = {}

        for model_name, model in models_to_train.items():
            logger.info(f"\n训练 {model_name}...")

            # 训练
            model.fit(X_train_scaled, y_train)

            # 预测
            y_pred_train = model.predict(X_train_scaled)
            y_pred_test = model.predict(X_test_scaled)

            # 评估
            train_acc = accuracy_score(y_train, y_pred_train)
            test_acc = accuracy_score(y_test, y_pred_test)
            precision = precision_score(y_test, y_pred_test)
            recall = recall_score(y_test, y_pred_test)
            f1 = f1_score(y_test, y_pred_test)

            logger.info(f"  训练集准确率: {train_acc:.4f}")
            logger.info(f"  测试集准确率: {test_acc:.4f}")
            logger.info(f"  精确率: {precision:.4f}")
            logger.info(f"  召回率: {recall:.4f}")
            logger.info(f"  F1分数: {f1:.4f}")

            # 保存模型
            self.models[model_name] = model

            results[model_name] = {
                'train_accuracy': train_acc,
                'test_accuracy': test_acc,
                'precision': precision,
                'recall': recall,
                'f1_score': f1
            }

        return results

    def save_models(self):
        """保存模型"""
        logger.info("\n保存模型...")

        # 保存模型
        for model_name, model in self.models.items():
            model_file = self.model_dir / f'{model_name}_local_data.pkl'
            with open(model_file, 'wb') as f:
                pickle.dump(model, f)
            logger.info(f"✓ 保存模型: {model_file}")

        # 保存scaler
        for scaler_name, scaler in self.scalers.items():
            scaler_file = self.model_dir / f'scaler_{scaler_name}_local_data.pkl'
            with open(scaler_file, 'wb') as f:
                pickle.dump(scaler, f)
            logger.info(f"✓ 保存scaler: {scaler_file}")

        logger.info("✓ 所有模型已保存")

    def run_training_pipeline(self, years=[2023, 2024], timeframe='60分钟', max_stocks=200):
        """
        运行完整的训练流程

        参数:
            years: 训练数据年份
            timeframe: 时间周期
            max_stocks: 最大股票数量
        """
        logger.info("=" * 80)
        logger.info("🚀 使用本地数据训练机器学习模型")
        logger.info("=" * 80)
        logger.info(f"训练参数:")
        logger.info(f"  年份: {years}")
        logger.info(f"  时间周期: {timeframe}")
        logger.info(f"  最大股票数: {max_stocks}")
        logger.info("=" * 80)

        # 1. 加载数据
        logger.info("\n[步骤1/4] 加载本地数据...")
        data = self.load_intraday_data(years=years, timeframe=timeframe, max_stocks=max_stocks)

        if data.empty:
            logger.error("✗ 数据加载失败，终止训练")
            return False

        # 2. 提取特征
        logger.info("\n[步骤2/4] 提取特征...")
        features_df = self.extract_features(data)

        if features_df.empty:
            logger.error("✗ 特征提取失败，终止训练")
            return False

        # 3. 训练模型
        logger.info("\n[步骤3/4] 训练模型...")
        results = self.train_models(features_df)

        # 4. 保存模型
        logger.info("\n[步骤4/4] 保存模型...")
        self.save_models()

        # 总结
        logger.info("\n" + "=" * 80)
        logger.info("✅ 训练完成！")
        logger.info("=" * 80)
        logger.info("\n模型性能总结:")
        for model_name, metrics in results.items():
            logger.info(f"\n{model_name}:")
            logger.info(f"  测试集准确率: {metrics['test_accuracy']:.4f}")
            logger.info(f"  精确率: {metrics['precision']:.4f}")
            logger.info(f"  召回率: {metrics['recall']:.4f}")
            logger.info(f"  F1分数: {metrics['f1_score']:.4f}")

        logger.info("\n" + "=" * 80)
        logger.info("模型已保存到: data/ml_models/")
        logger.info("=" * 80)

        return True

def main():
    """主函数"""
    print("\n" + "=" * 80)
    print("🤖 使用本地数据训练机器学习模型")
    print("=" * 80)
    print()

    # 创建训练器
    trainer = LocalDataMLTrainer()

    # 运行训练
    success = trainer.run_training_pipeline(
        years=[2023, 2024],  # 使用2023-2024年数据
        timeframe='60分钟',   # 使用60分钟数据（数据量适中）
        max_stocks=200        # 训练200只股票
    )

    if success:
        print("\n" + "=" * 80)
        print("✅ 训练成功！")
        print("=" * 80)
        print("\n下一步:")
        print("1. 模型已保存到 data/ml_models/")
        print("2. 可以在选股系统中使用这些模型")
        print("3. 运行: python stock_selector.py 测试新模型")
        print("=" * 80)
    else:
        print("\n" + "=" * 80)
        print("❌ 训练失败")
        print("=" * 80)

    return success

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
