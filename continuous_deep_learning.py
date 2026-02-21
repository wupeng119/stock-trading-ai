"""
持续深度学习系统
整合所有数据源，使用7个模型进行自动无干预的反复学习、分析、优化
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import os
import json
import numpy as np
import pandas as pd
from pathlib import Path
import logging
from datetime import datetime, timedelta
import time
import glob

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/continuous_learning.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class ContinuousDeepLearning:
    """持续深度学习系统"""

    def __init__(self):
        """初始化"""
        # 初始化微信通知器
        try:
            from wechat_notifier import WeChatNotifier
            self.wechat = WeChatNotifier()
            logger.info("微信通知器初始化成功")
        except Exception as e:
            logger.warning(f"微信通知器初始化失败: {e}")
            self.wechat = None

        self.data_sources = {
            'historical': Path('data/historical_data'),
            'intraday_huhu': Path('D:/BaiduNetdiskDownload/A股分时数据/A股_分时数据_沪深'),
            'intraday_master': Path('D:/BaiduNetdiskDownload/A股分时数据/A股_分时数据_复盘大师'),
            'intraday_beijing': Path('D:/BaiduNetdiskDownload/A股分时数据/A股_分时数据_京市'),
            'intraday_bond': Path('D:/BaiduNetdiskDownload/A股分时数据/A股_分时数据_可转债'),
            'intraday_index': Path('D:/BaiduNetdiskDownload/A股分时数据/A股_分时数据_指数'),
            'intraday_sector': Path('D:/BaiduNetdiskDownload/A股分时数据/通达信板块_分时数据'),
            'stock_data': Path('D:/BaiduNetdiskDownload/金融数据/A股全股票交易数据'),
            'index_data': Path('D:/BaiduNetdiskDownload/金融数据/A股指数'),
            'indicators': Path('D:/BaiduNetdiskDownload/金融数据/股票指标')
        }

        self.models_dir = Path('data/models')
        self.dl_models_dir = Path('data/dl_models')
        self.training_log = Path('logs/training_history.json')

        # 创建必要目录
        Path('logs').mkdir(exist_ok=True)
        self.models_dir.mkdir(exist_ok=True, parents=True)
        self.dl_models_dir.mkdir(exist_ok=True, parents=True)

        self.iteration = 0
        self.training_history = []

    def load_all_data(self):
        """加载所有数据源"""
        logger.info("=" * 80)
        logger.info("加载所有数据源")
        logger.info("=" * 80)

        all_data = []

        for source_name, source_path in self.data_sources.items():
            if not source_path.exists():
                logger.warning(f"数据源不存在: {source_name} - {source_path}")
                continue

            logger.info(f"加载数据源: {source_name}")

            try:
                # 查找所有CSV文件
                csv_files = list(source_path.glob('**/*.csv'))
                logger.info(f"  找到 {len(csv_files)} 个CSV文件")

                for csv_file in csv_files[:100]:  # 每次处理100个文件
                    try:
                        df = pd.read_csv(csv_file, encoding='utf-8')
                        if len(df) > 0:
                            df['source'] = source_name
                            df['file'] = csv_file.name
                            all_data.append(df)
                    except Exception as e:
                        logger.debug(f"  读取文件失败 {csv_file.name}: {e}")

            except Exception as e:
                logger.error(f"加载数据源失败 {source_name}: {e}")

        if len(all_data) == 0:
            logger.warning("没有加载到任何数据")
            return None

        # 合并所有数据
        combined_df = pd.concat(all_data, ignore_index=True)
        logger.info(f"总数据量: {len(combined_df)} 条记录")
        logger.info(f"数据源数量: {combined_df['source'].nunique()}")

        return combined_df

    def prepare_training_data(self, df):
        """准备训练数据"""
        logger.info("准备训练数据...")

        # 提取数值特征
        numeric_columns = df.select_dtypes(include=[np.number]).columns.tolist()

        if len(numeric_columns) < 5:
            logger.warning("数值特征太少，使用模拟数据")
            return self.generate_mock_data()

        # 删除缺失值
        df_clean = df[numeric_columns].dropna()

        if len(df_clean) < 1000:
            logger.warning(f"数据量不足 ({len(df_clean)}条)，使用模拟数据补充")
            return self.generate_mock_data()

        # 准备特征和标签
        X = df_clean.iloc[:, :-1].values
        y = (df_clean.iloc[:, -1] > df_clean.iloc[:, -1].median()).astype(int).values

        logger.info(f"训练数据: {X.shape}")
        logger.info(f"标签分布: 正={np.sum(y)}, 负={len(y)-np.sum(y)}")

        return X, y

    def generate_mock_data(self, n_samples=10000, n_features=15):
        """生成模拟数据"""
        logger.info(f"生成模拟数据: {n_samples}条, {n_features}特征")

        X = np.random.randn(n_samples, n_features)
        y = (X[:, 0] + X[:, 1] > 0).astype(int)

        return X, y

    def train_ml_models(self, X, y):
        """训练机器学习模型"""
        logger.info("=" * 80)
        logger.info("训练机器学习模型")
        logger.info("=" * 80)

        from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier, AdaBoostClassifier
        from sklearn.model_selection import train_test_split
        from sklearn.metrics import accuracy_score, roc_auc_score
        import pickle

        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

        models = {
            'RandomForest': RandomForestClassifier(n_estimators=100, random_state=42),
            'GradientBoosting': GradientBoostingClassifier(n_estimators=100, random_state=42),
            'AdaBoost': AdaBoostClassifier(n_estimators=100, random_state=42)
        }

        results = {}

        for name, model in models.items():
            logger.info(f"训练 {name}...")
            model.fit(X_train, y_train)

            y_pred = model.predict(X_test)
            y_proba = model.predict_proba(X_test)[:, 1]

            acc = accuracy_score(y_test, y_pred)
            auc = roc_auc_score(y_test, y_proba)

            logger.info(f"  准确率: {acc:.4f}")
            logger.info(f"  AUC: {auc:.4f}")

            # 保存模型
            model_path = self.models_dir / f'{name.lower()}_model.pkl'
            with open(model_path, 'wb') as f:
                pickle.dump(model, f)
            logger.info(f"  模型已保存: {model_path}")

            results[name] = {'accuracy': acc, 'auc': auc}

        return results

    def train_dl_models(self, X, y):
        """训练深度学习模型"""
        logger.info("=" * 80)
        logger.info("训练深度学习模型")
        logger.info("=" * 80)

        try:
            from deep_learning_models import DeepLearningModels

            # 准备序列数据
            sequence_length = min(60, len(X) // 100)
            n_features = X.shape[1]

            # 重塑数据为序列格式
            n_sequences = len(X) - sequence_length
            X_seq = np.array([X[i:i+sequence_length] for i in range(n_sequences)])
            y_seq = y[sequence_length:]

            logger.info(f"序列数据: {X_seq.shape}")

            # 初始化深度学习模型
            dl_models = DeepLearningModels(
                sequence_length=sequence_length,
                n_features=n_features
            )

            results = {}

            # 训练LSTM
            logger.info("训练 LSTM...")
            history = dl_models.train_model('lstm', X, y, epochs=10, batch_size=32)
            results['LSTM'] = {
                'loss': float(history.history['loss'][-1]),
                'accuracy': float(history.history['accuracy'][-1])
            }

            # 训练Transformer
            logger.info("训练 Transformer...")
            history = dl_models.train_model('transformer', X, y, epochs=10, batch_size=32)
            results['Transformer'] = {
                'loss': float(history.history['loss'][-1]),
                'accuracy': float(history.history['accuracy'][-1])
            }

            # 训练DNN
            logger.info("训练 DNN...")
            history = dl_models.train_model('dnn', X, y, epochs=10, batch_size=32)
            results['DNN'] = {
                'loss': float(history.history['loss'][-1]),
                'accuracy': float(history.history['accuracy'][-1])
            }

            # 保存所有模型
            dl_models.save_models()

            return results

        except Exception as e:
            logger.error(f"深度学习训练失败: {e}")
            return {}

    def run_iteration(self):
        """运行一次训练迭代"""
        self.iteration += 1

        logger.info("")
        logger.info("=" * 80)
        logger.info(f"开始第 {self.iteration} 次训练迭代")
        logger.info(f"时间: {datetime.now()}")
        logger.info("=" * 80)

        start_time = time.time()

        # 加载数据
        df = self.load_all_data()

        # 准备训练数据
        if df is not None:
            X, y = self.prepare_training_data(df)
        else:
            X, y = self.generate_mock_data()

        # 训练机器学习模型
        ml_results = self.train_ml_models(X, y)

        # 训练深度学习模型
        dl_results = self.train_dl_models(X, y)

        # 记录结果
        iteration_result = {
            'iteration': self.iteration,
            'timestamp': datetime.now().isoformat(),
            'duration': time.time() - start_time,
            'data_size': len(X),
            'ml_results': ml_results,
            'dl_results': dl_results
        }

        self.training_history.append(iteration_result)

        # 保存训练历史
        with open(self.training_log, 'w', encoding='utf-8') as f:
            json.dump(self.training_history, f, indent=2, ensure_ascii=False)

        logger.info("=" * 80)
        logger.info(f"第 {self.iteration} 次迭代完成")
        logger.info(f"耗时: {iteration_result['duration']:.2f} 秒")
        logger.info("=" * 80)

        # 训练完成后推送股票推荐
        self.send_stock_recommendation()

    def run_continuous(self, interval_minutes=30):
        """持续运行"""
        logger.info("=" * 80)
        logger.info("启动持续深度学习系统")
        logger.info("=" * 80)
        logger.info(f"训练间隔: {interval_minutes} 分钟")
        logger.info("按 Ctrl+C 停止")
        logger.info("")

        try:
            while True:
                self.run_iteration()

                logger.info(f"等待 {interval_minutes} 分钟后开始下一次训练...")
                time.sleep(interval_minutes * 60)

        except KeyboardInterrupt:
            logger.info("")
            logger.info("=" * 80)
            logger.info("用户停止训练")
            logger.info(f"总迭代次数: {self.iteration}")
            logger.info("=" * 80)

    def send_stock_recommendation(self):
        """发送股票推荐到微信"""
        if not self.wechat or not self.wechat.enabled:
            logger.info("微信通知未启用，跳过股票推荐推送")
            return

        try:
            logger.info("生成股票推荐...")

            from short_term_recommender import ShortTermStockRecommender

            # 创建推荐器
            recommender = ShortTermStockRecommender()

            # 推荐最优股票
            top_stocks = recommender.recommend_top_stock(top_n=1)

            if len(top_stocks) > 0:
                stock_code, stock_name, score, predictions = top_stocks[0]

                # 格式化推荐信息
                title, message = recommender.format_recommendation(
                    stock_code, stock_name, score, predictions
                )

                # 发送微信通知
                success = self.wechat.send(title, message, level='INFO')

                if success:
                    logger.info(f"✓ 股票推荐已发送: {stock_name} ({stock_code}) - 得分: {score:.2%}")
                else:
                    logger.warning("股票推荐发送失败")
            else:
                logger.warning("未能生成股票推荐")

        except Exception as e:
            logger.error(f"股票推荐发送失败: {e}")
            import traceback
            traceback.print_exc()


def main():
    """主函数"""
    # 创建持续学习系统
    system = ContinuousDeepLearning()

    # 运行持续学习（每30分钟一次）
    system.run_continuous(interval_minutes=30)


if __name__ == '__main__':
    main()
