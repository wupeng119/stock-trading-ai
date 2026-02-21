"""
机器学习模型优化脚本
优化RandomForest和GradientBoosting模型
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.model_selection import train_test_split, GridSearchCV, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
import pickle
import json
from datetime import datetime
import os

print('=' * 80)
print('Machine Learning Models Optimization')
print('=' * 80)
print()

# 创建输出目录
os.makedirs('data/ml_models_optimized', exist_ok=True)

# 1. 加载数据
print('[1] Loading training data...')
try:
    # 尝试加载已有的训练数据
    X_train = np.load('data/learning_data/X_train.npy')
    y_train = np.load('data/learning_data/y_train.npy')
    X_test = np.load('data/learning_data/X_test.npy')
    y_test = np.load('data/learning_data/y_test.npy')
    print(f'  Training samples: {len(X_train)}')
    print(f'  Test samples: {len(X_test)}')
    print(f'  Features: {X_train.shape[1]}')
except:
    print('  No existing training data found.')
    print('  Generating sample data...')
    
    # 生成示例数据
    n_samples = 1000
    n_features = 31
    
    np.random.seed(42)
    X = np.random.randn(n_samples, n_features)
    y = (X[:, 0] + X[:, 1] > 0).astype(int)
    
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )
    
    print(f'  Generated {len(X_train)} training samples')
    print(f'  Generated {len(X_test)} test samples')

print()

# 2. 数据标准化
print('[2] Standardizing features...')
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)
print('  Standardization complete')
print()

# 3. 优化RandomForest
print('[3] Optimizing RandomForest...')
print('  Testing different parameters...')

rf_params = {
    'n_estimators': [100, 200, 300],
    'max_depth': [10, 20, 30, None],
    'min_samples_split': [2, 5, 10],
    'min_samples_leaf': [1, 2, 4],
    'max_features': ['sqrt', 'log2']
}

rf_base = RandomForestClassifier(random_state=42, n_jobs=-1)

# 使用较小的参数空间进行快速搜索
rf_quick_params = {
    'n_estimators': [100, 200],
    'max_depth': [20, 30],
    'min_samples_split': [2, 5],
    'max_features': ['sqrt']
}

rf_grid = GridSearchCV(
    rf_base, 
    rf_quick_params, 
    cv=3, 
    scoring='accuracy',
    n_jobs=-1,
    verbose=1
)

rf_grid.fit(X_train_scaled, y_train)

print(f'  Best parameters: {rf_grid.best_params_}')
print(f'  Best CV score: {rf_grid.best_score_:.4f}')

# 在测试集上评估
rf_best = rf_grid.best_estimator_
rf_train_score = rf_best.score(X_train_scaled, y_train)
rf_test_score = rf_best.score(X_test_scaled, y_test)

print(f'  Training accuracy: {rf_train_score:.4f} ({rf_train_score*100:.2f}%)')
print(f'  Test accuracy: {rf_test_score:.4f} ({rf_test_score*100:.2f}%)')
print(f'  Overfit gap: {(rf_train_score - rf_test_score)*100:.2f}%')

# 保存模型
rf_model_path = 'data/ml_models_optimized/RandomForest_optimized.pkl'
with open(rf_model_path, 'wb') as f:
    pickle.dump(rf_best, f)
print(f'  Model saved: {rf_model_path}')
print()

# 4. 优化GradientBoosting
print('[4] Optimizing GradientBoosting...')
print('  Testing different parameters...')

gb_quick_params = {
    'n_estimators': [100, 200],
    'learning_rate': [0.01, 0.1],
    'max_depth': [3, 5],
    'min_samples_split': [2, 5],
    'subsample': [0.8, 1.0]
}

gb_base = GradientBoostingClassifier(random_state=42)

gb_grid = GridSearchCV(
    gb_base,
    gb_quick_params,
    cv=3,
    scoring='accuracy',
    n_jobs=-1,
    verbose=1
)

gb_grid.fit(X_train_scaled, y_train)

print(f'  Best parameters: {gb_grid.best_params_}')
print(f'  Best CV score: {gb_grid.best_score_:.4f}')

# 在测试集上评估
gb_best = gb_grid.best_estimator_
gb_train_score = gb_best.score(X_train_scaled, y_train)
gb_test_score = gb_best.score(X_test_scaled, y_test)

print(f'  Training accuracy: {gb_train_score:.4f} ({gb_train_score*100:.2f}%)')
print(f'  Test accuracy: {gb_test_score:.4f} ({gb_test_score*100:.2f}%)')
print(f'  Overfit gap: {(gb_train_score - gb_test_score)*100:.2f}%')

# 保存模型
gb_model_path = 'data/ml_models_optimized/GradientBoosting_optimized.pkl'
with open(gb_model_path, 'wb') as f:
    pickle.dump(gb_best, f)
print(f'  Model saved: {gb_model_path}')
print()

# 5. 保存Scaler
scaler_path = 'data/ml_models_optimized/scaler_optimized.pkl'
with open(scaler_path, 'wb') as f:
    pickle.dump(scaler, f)
print(f'[5] Scaler saved: {scaler_path}')
print()

# 6. 生成优化报告
print('[6] Generating optimization report...')

report = {
    'optimization_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    'training_samples': len(X_train),
    'test_samples': len(X_test),
    'n_features': X_train.shape[1],
    'models': {
        'RandomForest': {
            'best_params': rf_grid.best_params_,
            'cv_score': float(rf_grid.best_score_),
            'train_accuracy': float(rf_train_score),
            'test_accuracy': float(rf_test_score),
            'overfit_gap': float(rf_train_score - rf_test_score)
        },
        'GradientBoosting': {
            'best_params': gb_grid.best_params_,
            'cv_score': float(gb_grid.best_score_),
            'train_accuracy': float(gb_train_score),
            'test_accuracy': float(gb_test_score),
            'overfit_gap': float(gb_train_score - gb_test_score)
        }
    }
}

report_path = 'data/ml_models_optimized/optimization_report.json'
with open(report_path, 'w') as f:
    json.dump(report, f, indent=2)

print(f'  Report saved: {report_path}')
print()

# 7. 总结
print('=' * 80)
print('Optimization Complete')
print('=' * 80)
print()
print('Results:')
print(f'  RandomForest:')
print(f'    - Test Accuracy: {rf_test_score*100:.2f}%')
print(f'    - Overfit Gap: {(rf_train_score - rf_test_score)*100:.2f}%')
print()
print(f'  GradientBoosting:')
print(f'    - Test Accuracy: {gb_test_score*100:.2f}%')
print(f'    - Overfit Gap: {(gb_train_score - gb_test_score)*100:.2f}%')
print()
print('Optimized models saved to: data/ml_models_optimized/')
print()
print('=' * 80)
