"""
智能特征优化器
Intelligent Feature Optimizer

功能：
1. 特征重要性分析
2. 特征选择（保守策略）
3. 特征生成（交互特征、滞后特征）
4. 特征变换
"""

import numpy as np
import pandas as pd
from typing import List, Dict, Tuple, Optional
import logging
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
import json
import os

logger = logging.getLogger(__name__)


class IntelligentFeatureOptimizer:
    """智能特征优化器"""

    def __init__(self, config: Dict):
        """
        初始化优化器

        Args:
            config: 配置字典
        """
        self.config = config
        self.feature_config = config.get('feature_optimization', {})
        self.strategy = self.feature_config.get('strategy', 'conservative')
        self.selection_threshold = self.feature_config.get('selection_threshold', 0.20)
        self.keep_top_percent = self.feature_config.get('keep_top_percent', 0.80)
        self.min_features = self.feature_config.get('min_features', 20)
        self.max_features = self.feature_config.get('max_features', 40)
        self.max_new_features = self.feature_config.get('max_new_features', 5)
        self.generate_interactions = self.feature_config.get('generate_interactions', True)
        self.generate_lags = self.feature_config.get('generate_lags', True)
        self.lag_periods = self.feature_config.get('lag_periods', [1, 3, 5])

        logger.info(f"特征优化器初始化完成 - 策略: {self.strategy}")

    def analyze_feature_importance(
        self,
        X: pd.DataFrame,
        y: pd.Series,
        feature_names: List[str]
    ) -> Dict[str, float]:
        """
        分析特征重要性

        Args:
            X: 特征数据
            y: 标签数据
            feature_names: 特征名称列表

        Returns:
            特征重要性字典 {feature_name: importance}
        """
        logger.info("开始分析特征重要性...")

        try:
            # 使用RandomForest分析特征重要性
            rf = RandomForestClassifier(
                n_estimators=100,
                max_depth=10,
                random_state=42,
                n_jobs=-1
            )

            rf.fit(X, y)
            importances = rf.feature_importances_

            # 创建特征重要性字典
            feature_importance = {}
            for name, importance in zip(feature_names, importances):
                feature_importance[name] = float(importance)

            # 排序
            sorted_features = sorted(
                feature_importance.items(),
                key=lambda x: x[1],
                reverse=True
            )

            logger.info(f"特征重要性分析完成，Top 10特征:")
            for i, (name, importance) in enumerate(sorted_features[:10], 1):
                logger.info(f"  {i}. {name}: {importance:.4f}")

            return feature_importance

        except Exception as e:
            logger.error(f"特征重要性分析失败: {e}")
            # 返回均匀分布的重要性
            return {name: 1.0 / len(feature_names) for name in feature_names}

    def select_features(
        self,
        feature_importance: Dict[str, float],
        current_features: List[str]
    ) -> List[str]:
        """
        选择重要特征（保守策略）

        Args:
            feature_importance: 特征重要性字典
            current_features: 当前特征列表

        Returns:
            选择的特征列表
        """
        logger.info("开始特征选择（保守策略）...")

        # 按重要性排序
        sorted_features = sorted(
            feature_importance.items(),
            key=lambda x: x[1],
            reverse=True
        )

        # 计算累积重要性
        total_importance = sum(feature_importance.values())
        cumulative_importance = 0
        selected_features = []

        for feature, importance in sorted_features:
            if len(selected_features) >= self.max_features:
                break

            # 保守策略：保留前80%重要性的特征
            cumulative_importance += importance
            if cumulative_importance / total_importance <= self.keep_top_percent:
                selected_features.append(feature)
            elif len(selected_features) < self.min_features:
                # 确保至少保留min_features个特征
                selected_features.append(feature)

        # 确保至少保留min_features个特征
        if len(selected_features) < self.min_features:
            for feature, _ in sorted_features:
                if feature not in selected_features:
                    selected_features.append(feature)
                    if len(selected_features) >= self.min_features:
                        break

        logger.info(f"特征选择完成: {len(current_features)} -> {len(selected_features)} 个特征")
        logger.info(f"保留的累积重要性: {cumulative_importance/total_importance:.2%}")

        return selected_features

    def generate_interaction_features(
        self,
        X: pd.DataFrame,
        feature_importance: Dict[str, float],
        top_n: int = 5
    ) -> Tuple[pd.DataFrame, List[str]]:
        """
        生成交互特征（仅高重要性特征）

        Args:
            X: 特征数据
            feature_importance: 特征重要性字典
            top_n: 使用前N个重要特征生成交互

        Returns:
            (新特征数据, 新特征名称列表)
        """
        if not self.generate_interactions:
            return pd.DataFrame(), []

        logger.info(f"开始生成交互特征（Top {top_n}特征）...")

        # 获取Top N重要特征
        sorted_features = sorted(
            feature_importance.items(),
            key=lambda x: x[1],
            reverse=True
        )
        top_features = [f[0] for f in sorted_features[:top_n]]

        new_features = pd.DataFrame(index=X.index)
        new_feature_names = []

        # 生成交互特征（限制数量）
        count = 0
        for i, feat1 in enumerate(top_features):
            if count >= self.max_new_features:
                break

            for feat2 in top_features[i+1:]:
                if count >= self.max_new_features:
                    break

                # 乘法交互
                interaction_name = f"{feat1}_x_{feat2}"
                new_features[interaction_name] = X[feat1] * X[feat2]
                new_feature_names.append(interaction_name)
                count += 1

        logger.info(f"生成了 {len(new_feature_names)} 个交互特征")

        return new_features, new_feature_names

    def generate_lag_features(
        self,
        X: pd.DataFrame,
        feature_importance: Dict[str, float],
        top_n: int = 3
    ) -> Tuple[pd.DataFrame, List[str]]:
        """
        生成滞后特征（仅最重要特征）

        Args:
            X: 特征数据
            feature_importance: 特征重要性字典
            top_n: 使用前N个重要特征生成滞后

        Returns:
            (新特征数据, 新特征名称列表)
        """
        if not self.generate_lags:
            return pd.DataFrame(), []

        logger.info(f"开始生成滞后特征（Top {top_n}特征）...")

        # 获取Top N重要特征
        sorted_features = sorted(
            feature_importance.items(),
            key=lambda x: x[1],
            reverse=True
        )
        top_features = [f[0] for f in sorted_features[:top_n]]

        new_features = pd.DataFrame(index=X.index)
        new_feature_names = []

        # 生成滞后特征
        for feature in top_features:
            for lag in self.lag_periods:
                lag_name = f"{feature}_lag_{lag}"
                new_features[lag_name] = X[feature].shift(lag)
                new_feature_names.append(lag_name)

        # 填充缺失值（使用前向填充）
        new_features = new_features.fillna(method='ffill').fillna(0)

        logger.info(f"生成了 {len(new_feature_names)} 个滞后特征")

        return new_features, new_feature_names

    def optimize_features(
        self,
        X: pd.DataFrame,
        y: pd.Series,
        current_features: List[str]
    ) -> Tuple[pd.DataFrame, List[str]]:
        """
        优化特征（完整流程）

        Args:
            X: 当前特征数据
            y: 标签数据
            current_features: 当前特征名称列表

        Returns:
            (优化后的特征数据, 优化后的特征名称列表)
        """
        logger.info("="*60)
        logger.info("开始特征优化流程")
        logger.info(f"当前特征数: {len(current_features)}")
        logger.info("="*60)

        # 1. 分析特征重要性
        feature_importance = self.analyze_feature_importance(X, y, current_features)

        # 2. 选择重要特征
        selected_features = self.select_features(feature_importance, current_features)
        X_selected = X[selected_features].copy()

        # 3. 生成交互特征
        X_interactions, interaction_names = self.generate_interaction_features(
            X_selected,
            feature_importance,
            top_n=5
        )

        # 4. 生成滞后特征
        X_lags, lag_names = self.generate_lag_features(
            X_selected,
            feature_importance,
            top_n=3
        )

        # 5. 合并所有特征
        X_optimized = pd.concat([X_selected, X_interactions, X_lags], axis=1)
        optimized_features = selected_features + interaction_names + lag_names

        # 6. 限制最大特征数
        if len(optimized_features) > self.max_features:
            logger.warning(f"特征数超过最大限制 ({self.max_features})，进行裁剪...")
            X_optimized = X_optimized.iloc[:, :self.max_features]
            optimized_features = optimized_features[:self.max_features]

        logger.info("="*60)
        logger.info("特征优化完成")
        logger.info(f"优化后特征数: {len(optimized_features)}")
        logger.info(f"  - 选择的原始特征: {len(selected_features)}")
        logger.info(f"  - 新增交互特征: {len(interaction_names)}")
        logger.info(f"  - 新增滞后特征: {len(lag_names)}")
        logger.info("="*60)

        return X_optimized, optimized_features

    def save_feature_info(
        self,
        iteration: int,
        feature_importance: Dict[str, float],
        selected_features: List[str],
        output_dir: str = "data/optimization_history"
    ):
        """
        保存特征信息

        Args:
            iteration: 迭代次数
            feature_importance: 特征重要性
            selected_features: 选择的特征
            output_dir: 输出目录
        """
        os.makedirs(output_dir, exist_ok=True)

        # 保存特征重要性
        importance_file = os.path.join(
            output_dir,
            f"iteration_{iteration:03d}_feature_importance.json"
        )
        with open(importance_file, 'w', encoding='utf-8') as f:
            json.dump(feature_importance, f, indent=2, ensure_ascii=False)

        # 保存选择的特征
        features_file = os.path.join(
            output_dir,
            f"iteration_{iteration:03d}_features.json"
        )
        with open(features_file, 'w', encoding='utf-8') as f:
            json.dump({
                'iteration': iteration,
                'num_features': len(selected_features),
                'features': selected_features
            }, f, indent=2, ensure_ascii=False)

        logger.info(f"特征信息已保存到 {output_dir}")


def test_feature_optimizer():
    """测试特征优化器"""
    # 创建测试数据
    np.random.seed(42)
    n_samples = 1000
    n_features = 31

    X = pd.DataFrame(
        np.random.randn(n_samples, n_features),
        columns=[f"feature_{i}" for i in range(n_features)]
    )
    y = pd.Series(np.random.randint(0, 2, n_samples))

    # 配置
    config = {
        'feature_optimization': {
            'strategy': 'conservative',
            'selection_threshold': 0.20,
            'keep_top_percent': 0.80,
            'min_features': 20,
            'max_features': 40,
            'generate_interactions': True,
            'max_new_features': 5,
            'generate_lags': True,
            'lag_periods': [1, 3, 5]
        }
    }

    # 创建优化器
    optimizer = IntelligentFeatureOptimizer(config)

    # 优化特征
    X_optimized, optimized_features = optimizer.optimize_features(
        X, y, X.columns.tolist()
    )

    print(f"\n原始特征数: {X.shape[1]}")
    print(f"优化后特征数: {X_optimized.shape[1]}")
    print(f"优化后特征: {optimized_features[:10]}...")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    test_feature_optimizer()
