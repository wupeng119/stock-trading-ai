"""
使用完整31个特征重新训练模型
包含：技术指标、宏观经济、市场情绪、科技创新数据
"""

import sys
sys.path.append('.')
sys.path.append('src/data_collectors')
sys.path.append('src/stock_selection')

import pickle
import numpy as np
import pandas as pd
from pathlib import Path
from datetime import datetime
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_enhanced_training_data():
    """
    加载增强版训练数据（31个特征）
    从持续学习服务收集的数据中提取
    """
    logger.info("=" * 80)
    logger.info("加载增强版训练数据（31个特征）")
    logger.info("=" * 80)

    try:
        from continuous_learning_service import ContinuousLearningService

        # 创建学习服务实例
        service = ContinuousLearningService()

        # 初始化股票选择器
        from stock_selector import StockSelector
        service.stock_selector = StockSelector(stock_pool='hs300', use_ml=False, use_multi_source=False)
        service.stock_selector.get_stock_pool()

        logger.info(f"股票池: {len(service.stock_selector.stock_list)} 只股票")

        # 收集训练数据
        logger.info("开始收集训练数据...")
        X_train, y_train = service.collect_training_data()

        if X_train is None or len(X_train) == 0:
            logger.error("未能收集到训练数据")
            return None, None

        logger.info(f"[OK] 训练数据收集完成")
        logger.info(f"  样本数: {len(X_train)}")
        logger.info(f"  特征数: {X_train.shape[1]}")
        logger.info(f"  正样本: {np.sum(y_train == 1)} ({np.mean(y_train)*100:.1f}%)")
        logger.info(f"  负样本: {np.sum(y_train == 0)} ({(1-np.mean(y_train))*100:.1f}%)")

        return X_train, y_train

    except Exception as e:
        logger.error(f"加载训练数据失败: {e}", exc_info=True)
        return None, None


def train_models_with_31_features(X_train, y_train):
    """使用31个特征训练模型"""
    logger.info("\n" + "=" * 80)
    logger.info("训练模型（31个特征）")
    logger.info("=" * 80)

    # 划分训练集和测试集
    X_tr, X_te, y_tr, y_te = train_test_split(
        X_train, y_train, test_size=0.2, random_state=42
    )

    logger.info(f"训练集: {len(X_tr)} 样本")
    logger.info(f"测试集: {len(X_te)} 样本")

    # 处理缺失值
    logger.info("\n处理缺失值...")
    from sklearn.impute import SimpleImputer
    imputer = SimpleImputer(strategy='mean')
    X_tr_imputed = imputer.fit_transform(X_tr)
    X_te_imputed = imputer.transform(X_te)
    logger.info(f"[OK] 缺失值已填充")

    # 特征标准化
    logger.info("标准化特征...")
    scaler = StandardScaler()
    X_tr_scaled = scaler.fit_transform(X_tr_imputed)
    X_te_scaled = scaler.transform(X_te_imputed)

    results = {}

    # 训练RandomForest
    logger.info("\n[1/2] 训练RandomForest模型...")
    logger.info("-" * 40)

    rf_model = RandomForestClassifier(
        n_estimators=100,
        max_depth=10,
        random_state=42,
        n_jobs=-1
    )
    rf_model.fit(X_tr_scaled, y_tr)

    y_pred = rf_model.predict(X_te_scaled)
    y_pred_proba = rf_model.predict_proba(X_te_scaled)[:, 1]

    results['RandomForest'] = {
        'model': rf_model,
        'accuracy': accuracy_score(y_te, y_pred),
        'precision': precision_score(y_te, y_pred, zero_division=0),
        'recall': recall_score(y_te, y_pred, zero_division=0),
        'f1': f1_score(y_te, y_pred, zero_division=0),
        'auc': roc_auc_score(y_te, y_pred_proba)
    }

    logger.info(f"  准确率: {results['RandomForest']['accuracy']:.4f}")
    logger.info(f"  精确率: {results['RandomForest']['precision']:.4f}")
    logger.info(f"  召回率: {results['RandomForest']['recall']:.4f}")
    logger.info(f"  F1分数: {results['RandomForest']['f1']:.4f}")
    logger.info(f"  AUC: {results['RandomForest']['auc']:.4f}")

    # 训练GradientBoosting
    logger.info("\n[2/2] 训练GradientBoosting模型...")
    logger.info("-" * 40)

    gb_model = GradientBoostingClassifier(
        n_estimators=100,
        max_depth=5,
        random_state=42
    )
    gb_model.fit(X_tr_scaled, y_tr)

    y_pred = gb_model.predict(X_te_scaled)
    y_pred_proba = gb_model.predict_proba(X_te_scaled)[:, 1]

    results['GradientBoosting'] = {
        'model': gb_model,
        'accuracy': accuracy_score(y_te, y_pred),
        'precision': precision_score(y_te, y_pred, zero_division=0),
        'recall': recall_score(y_te, y_pred, zero_division=0),
        'f1': f1_score(y_te, y_pred, zero_division=0),
        'auc': roc_auc_score(y_te, y_pred_proba)
    }

    logger.info(f"  准确率: {results['GradientBoosting']['accuracy']:.4f}")
    logger.info(f"  精确率: {results['GradientBoosting']['precision']:.4f}")
    logger.info(f"  召回率: {results['GradientBoosting']['recall']:.4f}")
    logger.info(f"  F1分数: {results['GradientBoosting']['f1']:.4f}")
    logger.info(f"  AUC: {results['GradientBoosting']['auc']:.4f}")

    return results, scaler, imputer


def save_models_31_features(results, scaler, imputer):
    """保存使用31个特征的模型"""
    logger.info("\n" + "=" * 80)
    logger.info("保存模型")
    logger.info("=" * 80)

    model_dir = Path('data/ml_models_31features')
    model_dir.mkdir(exist_ok=True, parents=True)

    # 保存模型
    for model_name, model_data in results.items():
        model_path = model_dir / f'{model_name}_31features.pkl'
        with open(model_path, 'wb') as f:
            pickle.dump(model_data['model'], f)
        logger.info(f"[OK] {model_name} 已保存: {model_path}")

    # 保存Imputer
    imputer_path = model_dir / 'imputer_31features.pkl'
    with open(imputer_path, 'wb') as f:
        pickle.dump(imputer, f)
    logger.info(f"[OK] Imputer 已保存: {imputer_path}")

    # 保存Scaler
    scaler_path = model_dir / 'scaler_31features.pkl'
    with open(scaler_path, 'wb') as f:
        pickle.dump(scaler, f)
    logger.info(f"[OK] Scaler 已保存: {scaler_path}")

    # 保存模型信息
    info = {
        'timestamp': datetime.now().isoformat(),
        'n_features': 31,
        'feature_description': {
            'technical_indicators': 10,
            'macro_economic': 9,
            'market_sentiment': 7,
            'tech_innovation': 5
        },
        'models': {
            name: {
                'accuracy': data['accuracy'],
                'precision': data['precision'],
                'recall': data['recall'],
                'f1': data['f1'],
                'auc': data['auc']
            }
            for name, data in results.items()
        }
    }

    import json
    info_path = model_dir / 'model_info.json'
    with open(info_path, 'w', encoding='utf-8') as f:
        json.dump(info, f, indent=2, ensure_ascii=False)
    logger.info(f"[OK] 模型信息已保存: {info_path}")


def main():
    """主函数"""
    print("\n" + "=" * 80)
    print(" 使用31个特征重新训练模型")
    print("=" * 80)
    print(f" 开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)

    # 1. 加载训练数据
    X_train, y_train = load_enhanced_training_data()
    if X_train is None:
        logger.error("无法加载训练数据，退出")
        return

    # 2. 训练模型
    results, scaler, imputer = train_models_with_31_features(X_train, y_train)

    # 3. 保存模型
    save_models_31_features(results, scaler, imputer)

    # 4. 总结
    logger.info("\n" + "=" * 80)
    logger.info("训练完成！")
    logger.info("=" * 80)
    logger.info(f"结束时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info(f"模型保存位置: data/ml_models_31features/")
    logger.info("\n性能对比:")
    logger.info(f"{'模型':<20} {'准确率':<12} {'AUC':<12}")
    logger.info("-" * 50)
    for name, data in results.items():
        logger.info(f"{name:<20} {data['accuracy']:<12.4f} {data['auc']:<12.4f}")
    logger.info("=" * 80)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n训练被用户中断")
    except Exception as e:
        print(f"\n\n训练失败: {e}")
        import traceback
        traceback.print_exc()
