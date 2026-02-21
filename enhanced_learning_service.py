"""
持续学习服务 - 深度学习增强版
整合传统机器学习和深度学习模型
"""

import sys
sys.path.append('.')

from continuous_learning_service import ContinuousLearningService
from deep_learning_models import DeepLearningModels, TENSORFLOW_AVAILABLE
import logging
import numpy as np

logger = logging.getLogger(__name__)


class EnhancedLearningService(ContinuousLearningService):
    """增强版持续学习服务（包含深度学习）"""

    def __init__(self):
        """初始化增强版学习服务"""
        super().__init__()

        # 初始化深度学习模型
        if TENSORFLOW_AVAILABLE:
            try:
                self.dl_models = DeepLearningModels(
                    sequence_length=60,
                    n_features=31
                )
                self.use_deep_learning = True
                logger.info("✅ 深度学习模型初始化成功")
                logger.info("  - LSTM模型")
                logger.info("  - Transformer模型")
                logger.info("  - DNN模型")
            except Exception as e:
                logger.warning(f"深度学习模型初始化失败: {e}")
                self.dl_models = None
                self.use_deep_learning = False
        else:
            self.dl_models = None
            self.use_deep_learning = False
            logger.warning("TensorFlow未安装，深度学习功能不可用")

    def learn(self):
        """执行一次学习（包含深度学习）"""
        try:
            # 1. 收集训练数据
            logger.info("[1/5] 收集训练数据...")
            X_train, y_train = self.collect_training_data()

            if X_train is None or len(X_train) < 50:
                logger.warning("训练数据不足，跳过本次学习")
                return

            logger.info(f"训练数据: {len(X_train)} 条")

            # 2. 特征标准化
            logger.info("[2/5] 特征标准化...")
            X_train_scaled = self.scaler.fit_transform(X_train)

            # 3. 训练传统机器学习模型
            logger.info("[3/5] 训练传统ML模型...")
            self.train_models(X_train_scaled, y_train)

            # 4. 训练深度学习模型
            if self.use_deep_learning and len(X_train) >= 200:
                logger.info("[4/5] 训练深度学习模型...")
                self._train_deep_learning_models(X_train_scaled, y_train)
            else:
                logger.info("[4/5] 跳过深度学习（数据不足或未启用）")

            # 5. 评估所有模型
            logger.info("[5/5] 评估模型...")
            accuracy = self.evaluate_all_models(X_train_scaled, y_train)

            self.stats['model_accuracy'] = accuracy
            self.stats['total_data_points'] += len(X_train)

            logger.info(f"学习完成 - 平均准确率: {accuracy:.2%}")

            # 记录学习历史
            self.learning_history.append({
                'time': datetime.now().isoformat(),
                'data_points': len(X_train),
                'accuracy': accuracy,
                'deep_learning_enabled': self.use_deep_learning
            })

            # 每10个周期发送一次学习报告
            if self.stats['total_learning_cycles'] % 10 == 0:
                self._send_learning_report()

        except Exception as e:
            logger.error(f"学习失败: {e}", exc_info=True)

    def _train_deep_learning_models(self, X_train, y_train):
        """训练深度学习模型"""
        try:
            from sklearn.model_selection import train_test_split

            # 划分训练集和验证集
            X_tr, X_val, y_tr, y_val = train_test_split(
                X_train, y_train, test_size=0.2, random_state=42
            )

            # 训练LSTM（轻量级配置）
            logger.info("  训练LSTM模型...")
            self.dl_models.train_model(
                'lstm', X_tr, y_tr, X_val, y_val,
                epochs=20, batch_size=32, verbose=0
            )

            # 训练Transformer（轻量级配置）
            logger.info("  训练Transformer模型...")
            self.dl_models.train_model(
                'transformer', X_tr, y_tr, X_val, y_val,
                epochs=20, batch_size=32, verbose=0
            )

            # 训练DNN
            logger.info("  训练DNN模型...")
            self.dl_models.train_model(
                'dnn', X_tr, y_tr, X_val, y_val,
                epochs=20, batch_size=32, verbose=0
            )

            logger.info("  深度学习模型训练完成")

        except Exception as e:
            logger.error(f"深度学习模型训练失败: {e}")

    def evaluate_all_models(self, X_test, y_test):
        """评估所有模型（包含深度学习）"""
        accuracies = []

        # 评估传统ML模型
        for name, model in self.models.items():
            try:
                y_pred = model.predict(X_test)
                from sklearn.metrics import accuracy_score
                accuracy = accuracy_score(y_test, y_pred)
                accuracies.append(accuracy)
                logger.info(f"  {name}: 准确率={accuracy:.2%}")
            except Exception as e:
                logger.warning(f"  {name}: 评估失败 - {e}")

        # 评估深度学习模型
        if self.use_deep_learning and len(X_test) >= self.dl_models.sequence_length:
            for model_name in ['lstm', 'transformer', 'dnn']:
                try:
                    if model_name in self.dl_models.models:
                        metrics = self.dl_models.evaluate(model_name, X_test, y_test)
                        accuracies.append(metrics['accuracy'])
                        logger.info(f"  {model_name}: 准确率={metrics['accuracy']:.2%}")
                except Exception as e:
                    logger.warning(f"  {model_name}: 评估失败 - {e}")

        return np.mean(accuracies) if accuracies else 0.0

    def save_models(self):
        """保存所有模型（包含深度学习）"""
        # 保存传统ML模型
        super().save_models()

        # 保存深度学习模型
        if self.use_deep_learning:
            try:
                self.dl_models.save_models()
                logger.info("深度学习模型已保存")
            except Exception as e:
                logger.error(f"保存深度学习模型失败: {e}")

    def load_models(self):
        """加载所有模型（包含深度学习）"""
        # 加载传统ML模型
        super().load_models()

        # 加载深度学习模型
        if self.use_deep_learning:
            try:
                self.dl_models.load_models()
                logger.info("深度学习模型已加载")
            except Exception as e:
                logger.warning(f"加载深度学习模型失败: {e}")

    def predict_ensemble(self, X):
        """
        集成预测（融合所有模型）

        参数:
            X: 特征数据

        返回:
            预测结果
        """
        predictions = []
        weights = []

        # 标准化特征
        X_scaled = self.scaler.transform(X)

        # 传统ML模型预测
        for name, model in self.models.items():
            try:
                pred = model.predict_proba(X_scaled)[:, 1]
                predictions.append(pred)
                weights.append(0.3)  # 传统ML权重
            except:
                pass

        # 深度学习模型预测
        if self.use_deep_learning and len(X) >= self.dl_models.sequence_length:
            for model_name in ['lstm', 'transformer', 'dnn']:
                try:
                    if model_name in self.dl_models.models:
                        pred = self.dl_models.predict(model_name, X_scaled)
                        predictions.append(pred.flatten())
                        weights.append(0.4)  # 深度学习权重更高
                except:
                    pass

        if not predictions:
            return None

        # 归一化权重
        weights = np.array(weights)
        weights = weights / weights.sum()

        # 加权平均
        ensemble_pred = np.average(predictions, axis=0, weights=weights)

        return (ensemble_pred > 0.5).astype(int)


# 启动脚本
if __name__ == '__main__':
    import logging
    from datetime import datetime

    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('logs/enhanced_learning.log', encoding='utf-8'),
            logging.StreamHandler()
        ]
    )

    logger = logging.getLogger(__name__)

    logger.info("=" * 80)
    logger.info("启动增强版持续学习服务（包含深度学习）")
    logger.info("=" * 80)

    try:
        # 创建服务
        service = EnhancedLearningService()

        # 启动服务
        service.start()

        # 保持运行
        import time
        while True:
            time.sleep(60)

    except KeyboardInterrupt:
        logger.info("收到停止信号，正在关闭服务...")
        service.stop()
    except Exception as e:
        logger.error(f"服务异常: {e}", exc_info=True)
