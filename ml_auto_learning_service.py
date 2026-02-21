"""
机器学习自主学习后台服务
独立运行，不受代码修改和交互影响
"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import time
import schedule
import logging
from pathlib import Path
from datetime import datetime
import pickle
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
import warnings
warnings.filterwarnings('ignore')

# 配置日志
log_dir = Path('logs')
log_dir.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_dir / 'ml_auto_learning.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class AutoLearningService:
    """自主学习服务"""

    def __init__(self):
        """初始化"""
        self.data_root = Path(r'D:\BaiduNetdiskDownload\A股分时数据\A股_分时数据_沪深')
        self.model_dir = Path('data/ml_models')
        self.model_dir.mkdir(parents=True, exist_ok=True)

        self.cache_dir = Path('data/intraday_cache')
        self.cache_dir.mkdir(parents=True, exist_ok=True)

        self.status_file = Path('data/ml_auto_learning_status.json')

        self.models = {}
        self.scaler = None

        # 学习配置
        self.config = {
            'timeframe': '60分钟',
            'years': [2023, 2024],
            'max_stocks': 200,
            'retrain_interval_hours': 24,  # 每24小时重新训练
            'incremental_update_hours': 6,  # 每6小时增量更新
        }

        logger.info("=" * 80)
        logger.info("🤖 机器学习自主学习服务初始化")
        logger.info("=" * 80)
        logger.info(f"数据源: {self.data_root}")
        logger.info(f"模型目录: {self.model_dir}")
        logger.info(f"重训练间隔: {self.config['retrain_interval_hours']}小时")
        logger.info(f"增量更新间隔: {self.config['incremental_update_hours']}小时")
        logger.info("=" * 80)

    def load_intraday_data(self):
        """加载分时数据"""
        try:
            from fast_data_loader import FastDataLoader

            logger.info(f"加载分时数据: {self.config['years']}, {self.config['timeframe']}")

            loader = FastDataLoader(str(self.data_root))
            data = loader.load_intraday_data_fast(
                timeframe=self.config['timeframe'],
                years=self.config['years'],
                max_stocks=self.config['max_stocks']
            )

            if not data.empty:
                logger.info(f"✓ 数据加载成功: {len(data)} 条记录, {data['代码'].nunique()} 只股票")
                return data
            else:
                logger.warning("加载的数据为空")
                return pd.DataFrame()

        except Exception as e:
            logger.error(f"加载数据失败: {e}")
            import traceback
            traceback.print_exc()
            return pd.DataFrame()

    def extract_features(self, data):
        """提取特征"""
        logger.info("提取特征...")

        features_list = []

        for code, group in data.groupby('代码'):
            try:
                df = group.sort_values('时间').copy()

                if len(df) < 50:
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

                # 生成标签
                df['future_return'] = df['收盘价'].shift(-5) / df['收盘价'] - 1
                df['label'] = (df['future_return'] > 0.02).astype(int)

                df = df.dropna()

                if len(df) > 0:
                    features_list.append(df)

            except Exception as e:
                continue

        if features_list:
            all_features = pd.concat(features_list, ignore_index=True)
            logger.info(f"✓ 特征提取完成: {len(all_features)} 条样本")
            return all_features
        else:
            logger.warning("没有提取到特征")
            return pd.DataFrame()

    def train_models(self, features_df):
        """训练模型"""
        logger.info("=" * 80)
        logger.info("开始训练模型...")
        logger.info("=" * 80)

        feature_columns = ['ma5', 'ma10', 'ma20', 'rsi', 'volume_ratio',
                          'price_change', 'price_change_5', 'volatility']

        X = features_df[feature_columns].values
        y = features_df['label'].values

        logger.info(f"训练数据: {len(X)} 个样本, {X.shape[1]} 个特征")
        logger.info(f"正样本: {sum(y==1)} ({sum(y==1)/len(y)*100:.1f}%)")

        # 划分训练集和测试集
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )

        # 特征标准化
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)

        self.scaler = scaler

        # 训练模型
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
            logger.info(f"训练 {model_name}...")

            model.fit(X_train_scaled, y_train)

            y_pred_test = model.predict(X_test_scaled)

            test_acc = accuracy_score(y_test, y_pred_test)
            precision = precision_score(y_test, y_pred_test, zero_division=0)
            recall = recall_score(y_test, y_pred_test, zero_division=0)
            f1 = f1_score(y_test, y_pred_test, zero_division=0)

            logger.info(f"  测试集准确率: {test_acc:.4f}")
            logger.info(f"  精确率: {precision:.4f}")
            logger.info(f"  召回率: {recall:.4f}")
            logger.info(f"  F1分数: {f1:.4f}")

            self.models[model_name] = model

            results[model_name] = {
                'test_accuracy': test_acc,
                'precision': precision,
                'recall': recall,
                'f1_score': f1
            }

        return results

    def save_models(self):
        """保存模型"""
        logger.info("保存模型...")

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

        for model_name, model in self.models.items():
            model_file = self.model_dir / f'{model_name}_local_data.pkl'
            with open(model_file, 'wb') as f:
                pickle.dump(model, f)
            logger.info(f"✓ 保存模型: {model_file}")

        if self.scaler:
            scaler_file = self.model_dir / 'scaler_main_local_data.pkl'
            with open(scaler_file, 'wb') as f:
                pickle.dump(self.scaler, f)
            logger.info(f"✓ 保存scaler: {scaler_file}")

        logger.info("✓ 所有模型已保存")

    def update_status(self, status_info):
        """更新状态文件"""
        try:
            import json
            with open(self.status_file, 'w', encoding='utf-8') as f:
                json.dump(status_info, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"更新状态文件失败: {e}")

    def full_retrain(self):
        """完整重新训练"""
        logger.info("\n" + "=" * 80)
        logger.info("🔄 开始完整重新训练")
        logger.info("=" * 80)

        start_time = datetime.now()

        try:
            # 1. 加载数据
            data = self.load_intraday_data()
            if data.empty:
                logger.error("数据加载失败，跳过本次训练")
                return False

            # 2. 提取特征
            features_df = self.extract_features(data)
            if features_df.empty:
                logger.error("特征提取失败，跳过本次训练")
                return False

            # 3. 训练模型
            results = self.train_models(features_df)

            # 4. 保存模型
            self.save_models()

            # 5. 更新状态
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()

            status_info = {
                'last_train_time': end_time.strftime('%Y-%m-%d %H:%M:%S'),
                'train_duration_seconds': duration,
                'train_samples': len(features_df),
                'models': results,
                'status': 'success'
            }

            self.update_status(status_info)

            logger.info("=" * 80)
            logger.info(f"✅ 训练完成！耗时: {duration:.1f}秒")
            logger.info("=" * 80)

            return True

        except Exception as e:
            logger.error(f"训练失败: {e}")
            import traceback
            traceback.print_exc()

            status_info = {
                'last_train_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'status': 'failed',
                'error': str(e)
            }
            self.update_status(status_info)

            return False

    def incremental_update(self):
        """增量更新（快速更新）"""
        logger.info("\n" + "=" * 80)
        logger.info("⚡ 开始增量更新")
        logger.info("=" * 80)

        # 增量更新逻辑（可以只更新最近的数据）
        # 这里简化为完整训练，实际可以优化
        return self.full_retrain()

    def run_once(self):
        """运行一次训练"""
        logger.info("\n" + "🚀 执行一次训练...")
        return self.full_retrain()

    def start_service(self):
        """启动后台服务"""
        logger.info("\n" + "=" * 80)
        logger.info("🚀 启动机器学习自主学习服务")
        logger.info("=" * 80)

        # 立即执行一次训练
        logger.info("执行初始训练...")
        self.full_retrain()

        # 设置定时任务
        schedule.every(self.config['retrain_interval_hours']).hours.do(self.full_retrain)
        schedule.every(self.config['incremental_update_hours']).hours.do(self.incremental_update)

        logger.info("\n" + "=" * 80)
        logger.info("✅ 服务已启动，进入自主学习循环")
        logger.info("=" * 80)
        logger.info(f"完整重训练: 每{self.config['retrain_interval_hours']}小时")
        logger.info(f"增量更新: 每{self.config['incremental_update_hours']}小时")
        logger.info("按 Ctrl+C 停止服务")
        logger.info("=" * 80)

        # 持续运行
        try:
            while True:
                schedule.run_pending()
                time.sleep(60)  # 每分钟检查一次
        except KeyboardInterrupt:
            logger.info("\n" + "=" * 80)
            logger.info("⏹️  服务已停止")
            logger.info("=" * 80)

def main():
    """主函数"""
    print("\n" + "=" * 80)
    print("🤖 机器学习自主学习服务")
    print("=" * 80)
    print()
    print("功能:")
    print("  - 自动加载本地483GB数据")
    print("  - 定期重新训练模型")
    print("  - 增量更新优化")
    print("  - 独立运行，不受交互影响")
    print()
    print("=" * 80)

    service = AutoLearningService()

    import sys
    if len(sys.argv) > 1 and sys.argv[1] == '--once':
        # 只运行一次
        print("\n模式: 运行一次训练")
        service.run_once()
    else:
        # 持续运行
        print("\n模式: 持续自主学习")
        service.start_service()

if __name__ == '__main__':
    main()
