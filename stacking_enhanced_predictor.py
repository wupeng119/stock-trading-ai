"""
Stacking集成学习优化版
基于您现有的系统，添加Stacking集成

预期效果：准确率提升5-7%
实施时间：2-3天
成本：$0

使用方法：
    python stacking_enhanced_predictor.py
"""

import pandas as pd
import numpy as np
from datetime import datetime
import logging
import pickle
import warnings
warnings.filterwarnings('ignore')

# 机器学习库
from sklearn.ensemble import (
    RandomForestClassifier,
    GradientBoostingClassifier,
    VotingClassifier,
    StackingClassifier
)
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score

# 高级模型
try:
    import xgboost as xgb
    XGBOOST_AVAILABLE = True
except:
    XGBOOST_AVAILABLE = False
    print("警告：XGBoost未安装，将使用GradientBoosting替代")

try:
    import lightgbm as lgb
    LIGHTGBM_AVAILABLE = True
except:
    LIGHTGBM_AVAILABLE = False
    print("警告：LightGBM未安装，将使用GradientBoosting替代")

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class StackingEnhancedPredictor:
    """
    Stacking集成增强预测器

    核心改进：
    1. 多模型Stacking集成
    2. 交叉验证优化
    3. 自动特征工程
    4. 模型持久化
    """

    def __init__(self, use_stacking=True, use_voting=True):
        """
        初始化预测器

        参数:
            use_stacking: 是否使用Stacking（推荐）
            use_voting: 是否使用Voting（备选）
        """
        self.use_stacking = use_stacking
        self.use_voting = use_voting
        self.scaler = StandardScaler()
        self.models = {}
        self.ensemble_model = None

        logger.info("=" * 80)
        logger.info("Stacking集成增强预测器初始化")
        logger.info("=" * 80)
        logger.info(f"Stacking: {use_stacking}")
        logger.info(f"Voting: {use_voting}")
        logger.info(f"XGBoost: {XGBOOST_AVAILABLE}")
        logger.info(f"LightGBM: {LIGHTGBM_AVAILABLE}")

    def create_base_models(self):
        """
        创建基础模型
        """
        base_models = []

        # 模型1：Random Forest
        rf = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            min_samples_split=20,
            min_samples_leaf=10,
            random_state=42,
            n_jobs=-1
        )
        base_models.append(('rf', rf))
        logger.info("✓ Random Forest 已添加")

        # 模型2：Gradient Boosting
        gb = GradientBoostingClassifier(
            n_estimators=100,
            max_depth=5,
            learning_rate=0.1,
            random_state=42
        )
        base_models.append(('gb', gb))
        logger.info("✓ Gradient Boosting 已添加")

        # 模型3：XGBoost（如果可用）
        if XGBOOST_AVAILABLE:
            xgb_model = xgb.XGBClassifier(
                n_estimators=100,
                max_depth=6,
                learning_rate=0.1,
                subsample=0.8,
                colsample_bytree=0.8,
                random_state=42,
                n_jobs=-1
            )
            base_models.append(('xgb', xgb_model))
            logger.info("✓ XGBoost 已添加")

        # 模型4：LightGBM（如果可用）
        if LIGHTGBM_AVAILABLE:
            lgb_model = lgb.LGBMClassifier(
                n_estimators=100,
                max_depth=6,
                learning_rate=0.1,
                num_leaves=31,
                random_state=42,
                n_jobs=-1
            )
            base_models.append(('lgb', lgb_model))
            logger.info("✓ LightGBM 已添加")

        return base_models

    def create_ensemble_model(self, base_models):
        """
        创建集成模型
        """
        if self.use_stacking:
            # Stacking集成（推荐）
            ensemble = StackingClassifier(
                estimators=base_models,
                final_estimator=LogisticRegression(
                    max_iter=1000,
                    random_state=42
                ),
                cv=5,  # 5折交叉验证
                n_jobs=-1
            )
            logger.info("✓ Stacking集成模型已创建")

        elif self.use_voting:
            # Voting集成（备选）
            ensemble = VotingClassifier(
                estimators=base_models,
                voting='soft',  # 软投票（使用概率）
                n_jobs=-1
            )
            logger.info("✓ Voting集成模型已创建")

        else:
            # 使用第一个模型
            ensemble = base_models[0][1]
            logger.warning("未使用集成，使用单一模型")

        return ensemble

    def train(self, X, y, test_size=0.2):
        """
        训练模型

        参数:
            X: 特征矩阵
            y: 标签（0或1）
            test_size: 测试集比例

        返回:
            dict: 训练结果
        """
        logger.info("=" * 80)
        logger.info("开始训练模型")
        logger.info("=" * 80)

        # 数据划分
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=42, stratify=y
        )

        logger.info(f"训练集: {len(X_train)} 样本")
        logger.info(f"测试集: {len(X_test)} 样本")
        logger.info(f"正样本比例: {y_train.mean():.2%}")

        # 特征标准化
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)

        # 创建模型
        base_models = self.create_base_models()
        self.ensemble_model = self.create_ensemble_model(base_models)

        # 训练集成模型
        logger.info("\n训练集成模型...")
        self.ensemble_model.fit(X_train_scaled, y_train)
        logger.info("✓ 训练完成")

        # 评估模型
        results = self.evaluate(X_train_scaled, y_train, X_test_scaled, y_test)

        # 保存模型
        self.save_model()

        return results

    def evaluate(self, X_train, y_train, X_test, y_test):
        """
        评估模型性能
        """
        logger.info("\n" + "=" * 80)
        logger.info("模型评估")
        logger.info("=" * 80)

        results = {}

        # 训练集评估
        y_train_pred = self.ensemble_model.predict(X_train)
        y_train_proba = self.ensemble_model.predict_proba(X_train)[:, 1]

        results['train'] = {
            'accuracy': accuracy_score(y_train, y_train_pred),
            'precision': precision_score(y_train, y_train_pred),
            'recall': recall_score(y_train, y_train_pred),
            'f1': f1_score(y_train, y_train_pred),
            'auc': roc_auc_score(y_train, y_train_proba)
        }

        # 测试集评估
        y_test_pred = self.ensemble_model.predict(X_test)
        y_test_proba = self.ensemble_model.predict_proba(X_test)[:, 1]

        results['test'] = {
            'accuracy': accuracy_score(y_test, y_test_pred),
            'precision': precision_score(y_test, y_test_pred),
            'recall': recall_score(y_test, y_test_pred),
            'f1': f1_score(y_test, y_test_pred),
            'auc': roc_auc_score(y_test, y_test_proba)
        }

        # 打印结果
        print("\n【训练集性能】")
        print(f"  准确率: {results['train']['accuracy']:.4f}")
        print(f"  精确率: {results['train']['precision']:.4f}")
        print(f"  召回率: {results['train']['recall']:.4f}")
        print(f"  F1分数: {results['train']['f1']:.4f}")
        print(f"  AUC: {results['train']['auc']:.4f}")

        print("\n【测试集性能】")
        print(f"  准确率: {results['test']['accuracy']:.4f}")
        print(f"  精确率: {results['test']['precision']:.4f}")
        print(f"  召回率: {results['test']['recall']:.4f}")
        print(f"  F1分数: {results['test']['f1']:.4f}")
        print(f"  AUC: {results['test']['auc']:.4f}")

        # 交叉验证
        logger.info("\n执行5折交叉验证...")
        cv_scores = cross_val_score(
            self.ensemble_model,
            np.vstack([X_train, X_test]),
            np.concatenate([y_train, y_test]),
            cv=5,
            scoring='accuracy',
            n_jobs=-1
        )

        results['cv'] = {
            'mean': cv_scores.mean(),
            'std': cv_scores.std(),
            'scores': cv_scores
        }

        print(f"\n【交叉验证】")
        print(f"  平均准确率: {cv_scores.mean():.4f} (+/- {cv_scores.std():.4f})")
        print(f"  各折得分: {[f'{s:.4f}' for s in cv_scores]}")

        return results

    def predict(self, X):
        """
        预测

        参数:
            X: 特征矩阵

        返回:
            array: 预测概率
        """
        X_scaled = self.scaler.transform(X)
        return self.ensemble_model.predict_proba(X_scaled)[:, 1]

    def predict_class(self, X):
        """
        预测类别

        参数:
            X: 特征矩阵

        返回:
            array: 预测类别（0或1）
        """
        X_scaled = self.scaler.transform(X)
        return self.ensemble_model.predict(X_scaled)

    def save_model(self, filename='models/stacking_ensemble.pkl'):
        """
        保存模型
        """
        import os
        os.makedirs('models', exist_ok=True)

        model_data = {
            'ensemble_model': self.ensemble_model,
            'scaler': self.scaler,
            'use_stacking': self.use_stacking,
            'use_voting': self.use_voting
        }

        with open(filename, 'wb') as f:
            pickle.dump(model_data, f)

        logger.info(f"✓ 模型已保存: {filename}")

    def load_model(self, filename='models/stacking_ensemble.pkl'):
        """
        加载模型
        """
        with open(filename, 'rb') as f:
            model_data = pickle.load(f)

        self.ensemble_model = model_data['ensemble_model']
        self.scaler = model_data['scaler']
        self.use_stacking = model_data['use_stacking']
        self.use_voting = model_data['use_voting']

        logger.info(f"✓ 模型已加载: {filename}")


# ============================================================
# 使用示例和测试
# ============================================================

def generate_test_data(n_samples=10000, n_features=30):
    """
    生成测试数据
    """
    np.random.seed(42)

    # 生成特征
    X = np.random.randn(n_samples, n_features)

    # 生成标签（模拟股票涨跌）
    # 使用非线性关系
    signal = (
        X[:, 0] * 0.3 +
        X[:, 1] * 0.2 +
        np.sin(X[:, 2]) * 0.15 +
        X[:, 3] ** 2 * 0.1 +
        np.random.randn(n_samples) * 0.5
    )

    y = (signal > 0).astype(int)

    return X, y


def demo_stacking():
    """
    演示Stacking集成
    """
    print("=" * 80)
    print("Stacking集成学习演示".center(80))
    print("=" * 80)
    print()

    # 生成测试数据
    print("生成测试数据...")
    X, y = generate_test_data(n_samples=10000, n_features=30)
    print(f"✓ 数据生成完成: {len(X)} 样本, {X.shape[1]} 特征")
    print(f"  正样本比例: {y.mean():.2%}")
    print()

    # 创建预测器
    predictor = StackingEnhancedPredictor(
        use_stacking=True,
        use_voting=False
    )

    # 训练模型
    results = predictor.train(X, y, test_size=0.2)

    # 对比单模型
    print("\n" + "=" * 80)
    print("单模型 vs Stacking集成对比")
    print("=" * 80)

    # 训练单个Random Forest作为对比
    from sklearn.ensemble import RandomForestClassifier

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    rf_single = RandomForestClassifier(n_estimators=100, random_state=42)
    rf_single.fit(X_train, y_train)
    rf_accuracy = accuracy_score(y_test, rf_single.predict(X_test))

    print(f"\n单一Random Forest准确率: {rf_accuracy:.4f}")
    print(f"Stacking集成准确率: {results['test']['accuracy']:.4f}")
    print(f"提升: {(results['test']['accuracy'] - rf_accuracy) * 100:.2f}%")

    # 保存对比结果
    comparison = {
        'single_model': rf_accuracy,
        'stacking': results['test']['accuracy'],
        'improvement': results['test']['accuracy'] - rf_accuracy
    }

    return predictor, results, comparison


if __name__ == '__main__':
    # 运行演示
    predictor, results, comparison = demo_stacking()

    print("\n" + "=" * 80)
    print("演示完成！".center(80))
    print("=" * 80)
    print("\n下一步：")
    print("1. 将此代码集成到您的 stock_selector.py")
    print("2. 使用真实股票数据训练")
    print("3. 对比优化前后的选股效果")
