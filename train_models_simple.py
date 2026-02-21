"""
简化的机器学习模型训练脚本
用于快速训练基础模型
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import numpy as np
import pandas as pd
import pickle
from pathlib import Path
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier, AdaBoostClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
import warnings
warnings.filterwarnings('ignore')

print("=" * 60)
print("  机器学习模型训练")
print("=" * 60)
print()

# 创建目录
model_dir = Path('data/ml_models')
model_dir.mkdir(exist_ok=True, parents=True)

print("[1/4] 生成训练数据...")
# 生成模拟训练数据（实际使用时应该用真实数据）
np.random.seed(42)
n_samples = 1000
n_features = 31

# 生成特征
X = np.random.randn(n_samples, n_features)

# 生成标签（0或1）
y = (X[:, 0] + X[:, 1] + np.random.randn(n_samples) * 0.5 > 0).astype(int)

print(f"✓ 训练数据: {n_samples} 样本, {n_features} 特征")
print(f"✓ 标签分布: 0={np.sum(y==0)}, 1={np.sum(y==1)}")
print()

# 划分训练集和测试集
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

print("[2/4] 训练特征缩放器...")
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)

# 保存Scaler
scaler_file = model_dir / 'scaler_local_2026.pkl'
with open(scaler_file, 'wb') as f:
    pickle.dump(scaler, f)
print(f"✓ Scaler已保存: {scaler_file.name}")
print()

# 训练模型
models = {
    'RandomForest': RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1),
    'GradientBoosting': GradientBoostingClassifier(n_estimators=100, random_state=42),
    'AdaBoost': AdaBoostClassifier(n_estimators=100, random_state=42),
}

print("[3/4] 训练机器学习模型...")
print()

results = {}
for model_name, model in models.items():
    print(f"训练 {model_name}...")

    # 训练
    model.fit(X_train_scaled, y_train)

    # 评估
    train_score = model.score(X_train_scaled, y_train)
    test_score = model.score(X_test_scaled, y_test)

    print(f"  训练准确率: {train_score:.2%}")
    print(f"  测试准确率: {test_score:.2%}")

    # 保存模型
    model_file = model_dir / f'{model_name}_local_2026.pkl'
    with open(model_file, 'wb') as f:
        pickle.dump(model, f)

    print(f"  ✓ 已保存: {model_file.name}")
    print()

    results[model_name] = {
        'train_score': train_score,
        'test_score': test_score
    }

print("[4/4] 训练完成总结")
print("=" * 60)
print()
print("已训练模型:")
for model_name, scores in results.items():
    print(f"  ✓ {model_name}")
    print(f"    训练准确率: {scores['train_score']:.2%}")
    print(f"    测试准确率: {scores['test_score']:.2%}")
print()

print("模型文件:")
for model_file in model_dir.glob('*_local_2026.pkl'):
    size = model_file.stat().st_size / 1024
    print(f"  ✓ {model_file.name} ({size:.1f} KB)")
print()

print("=" * 60)
print("  训练完成！")
print("=" * 60)
print()
print("下一步:")
print("  1. 运行完整系统: python integrated_quant_system.py")
print("  2. 或双击: start_integrated_system.bat")
print()
