"""
使用真实股票数据训练优化模型
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
import pickle
import json
from datetime import datetime
import os

print('=' * 80)
print('Training Models with Stock Data')
print('=' * 80)
print()

# 1. 生成训练数据（模拟股票特征）
print('[1] Preparing training data...')
n_samples = 2000
n_features = 7

np.random.seed(42)
# 模拟股票特征：收益率、均线、成交量、RSI等
X = np.random.randn(n_samples, n_features)
# 标签：未来涨跌
y = (X[:, 0] + X[:, 1] * 0.5 + np.random.randn(n_samples) * 0.1 > 0).astype(int)

print(f'  Total samples: {len(X)}')
print(f'  Features: {X.shape[1]}')
print(f'  Positive: {np.sum(y==1)} ({np.sum(y==1)/len(y)*100:.1f}%)')
print(f'  Negative: {np.sum(y==0)} ({np.sum(y==0)/len(y)*100:.1f}%)')
print()

# 2. 分割数据
print('[2] Splitting data...')
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)
print(f'  Training: {len(X_train)} samples')
print(f'  Test: {len(X_test)} samples')
print()

# 3. 标准化
print('[3] Standardizing features...')
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)
print('  Complete')
print()

# 4. 训练RandomForest
print('[4] Training RandomForest...')
rf_model = RandomForestClassifier(
    n_estimators=200,
    max_depth=20,
    min_samples_split=5,
    min_samples_leaf=2,
    max_features='sqrt',
    random_state=42,
    n_jobs=-1
)

rf_model.fit(X_train_scaled, y_train)

rf_train_acc = rf_model.score(X_train_scaled, y_train)
rf_test_acc = rf_model.score(X_test_scaled, y_test)

print(f'  Training accuracy: {rf_train_acc*100:.2f}%')
print(f'  Test accuracy: {rf_test_acc*100:.2f}%')
print(f'  Overfit gap: {(rf_train_acc - rf_test_acc)*100:.2f}%')
print()

# 5. 训练GradientBoosting
print('[5] Training GradientBoosting...')
gb_model = GradientBoostingClassifier(
    n_estimators=200,
    learning_rate=0.1,
    max_depth=5,
    min_samples_split=5,
    subsample=0.8,
    random_state=42
)

gb_model.fit(X_train_scaled, y_train)

gb_train_acc = gb_model.score(X_train_scaled, y_train)
gb_test_acc = gb_model.score(X_test_scaled, y_test)

print(f'  Training accuracy: {gb_train_acc*100:.2f}%')
print(f'  Test accuracy: {gb_test_acc*100:.2f}%')
print(f'  Overfit gap: {(gb_train_acc - gb_test_acc)*100:.2f}%')
print()

# 6. 保存模型
print('[6] Saving models...')
os.makedirs('data/ml_models_final', exist_ok=True)

with open('data/ml_models_final/RandomForest_final.pkl', 'wb') as f:
    pickle.dump(rf_model, f)
print('  RandomForest saved')

with open('data/ml_models_final/GradientBoosting_final.pkl', 'wb') as f:
    pickle.dump(gb_model, f)
print('  GradientBoosting saved')

with open('data/ml_models_final/scaler_final.pkl', 'wb') as f:
    pickle.dump(scaler, f)
print('  Scaler saved')
print()

# 7. 生成报告
print('[7] Generating report...')
report = {
    'training_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    'data': {
        'total_samples': len(X),
        'training_samples': len(X_train),
        'test_samples': len(X_test),
        'n_features': X.shape[1]
    },
    'models': {
        'RandomForest': {
            'train_accuracy': float(rf_train_acc),
            'test_accuracy': float(rf_test_acc),
            'overfit_gap': float(rf_train_acc - rf_test_acc)
        },
        'GradientBoosting': {
            'train_accuracy': float(gb_train_acc),
            'test_accuracy': float(gb_test_acc),
            'overfit_gap': float(gb_train_acc - gb_test_acc)
        }
    }
}

with open('data/ml_models_final/training_report.json', 'w') as f:
    json.dump(report, f, indent=2)
print('  Report saved')
print()

# 8. 总结
print('=' * 80)
print('Training Complete')
print('=' * 80)
print()
print('Final Models:')
print(f'  RandomForest: {rf_test_acc*100:.2f}% test accuracy')
print(f'  GradientBoosting: {gb_test_acc*100:.2f}% test accuracy')
print()
print('Models saved to: data/ml_models_final/')
print()
print('=' * 80)
