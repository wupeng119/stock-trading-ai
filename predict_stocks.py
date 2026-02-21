"""
使用GradientBoosting模型进行股票预测
基于最新实时数据和训练好的模型
"""

import sys
import json
import pickle
import numpy as np
import pandas as pd
from pathlib import Path
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# 添加路径
sys.path.append('src/data_collectors')
sys.path.append('src/ml_models')

def load_model():
    """加载训练好的GradientBoosting模型"""
    model_path = Path('data/ml_models/GradientBoosting_local_data.pkl')
    scaler_path = Path('data/ml_models/scaler_main_local_data.pkl')

    if not model_path.exists():
        print("[错误] 模型文件不存在，请先训练模型")
        print(f"  查找路径: {model_path}")
        return None, None

    with open(model_path, 'rb') as f:
        model = pickle.load(f)

    if scaler_path.exists():
        with open(scaler_path, 'rb') as f:
            scaler = pickle.load(f)
    else:
        print("[警告] Scaler文件不存在，将不进行特征标准化")
        scaler = None

    print("[OK] 模型加载成功")
    print(f"  模型类型: {type(model).__name__}")
    return model, scaler


def load_realtime_data():
    """加载最新实时数据"""
    data_path = Path('data/realtime_data/latest_realtime_data.json')

    if not data_path.exists():
        print("[错误] 实时数据文件不存在")
        return None

    with open(data_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    print(f"[OK] 实时数据加载成功")
    print(f"  数据时间: {data['stats']['last_update_time']}")
    print(f"  股票数量: {len(data['data'])}")

    return data


def calculate_features(stock_data):
    """
    计算股票特征

    参数:
        stock_data: 股票历史数据列表

    返回:
        特征字典
    """
    if not stock_data or len(stock_data) < 5:
        return None

    # 获取最新数据
    latest = stock_data[-1]

    # 计算价格特征
    prices = [d['price'] for d in stock_data[-20:] if 'price' in d]
    if len(prices) < 5:
        return None

    # 计算成交量特征
    volumes = [d['volume'] for d in stock_data[-20:] if 'volume' in d]

    features = {
        # 价格特征
        'price': latest.get('price', 0),
        'change_pct': latest.get('change_pct', 0),
        'high': latest.get('high', 0),
        'low': latest.get('low', 0),
        'open': latest.get('open', 0),

        # 成交量特征
        'volume': latest.get('volume', 0),
        'amount': latest.get('amount', 0),

        # 技术指标
        'ma5': np.mean(prices[-5:]) if len(prices) >= 5 else prices[-1],
        'ma10': np.mean(prices[-10:]) if len(prices) >= 10 else np.mean(prices),
        'ma20': np.mean(prices[-20:]) if len(prices) >= 20 else np.mean(prices),
    }

    # 计算价格动量
    if len(prices) >= 2:
        features['momentum'] = (prices[-1] - prices[-2]) / prices[-2] * 100
    else:
        features['momentum'] = 0

    # 计算波动率
    if len(prices) >= 5:
        features['volatility'] = np.std(prices[-5:])
    else:
        features['volatility'] = 0

    return features


def prepare_features_for_prediction(features_dict):
    """
    准备用于预测的特征向量（8个特征，匹配训练时的特征）

    参数:
        features_dict: 特征字典

    返回:
        特征数组 (1, 8)
    """
    # 使用与训练时相同的8个特征
    features = [
        features_dict.get('price', 0),
        features_dict.get('change_pct', 0),
        features_dict.get('volume', 0),
        features_dict.get('amount', 0),
        features_dict.get('ma5', 0),
        features_dict.get('ma10', 0),
        features_dict.get('momentum', 0),
        features_dict.get('volatility', 0),
    ]

    return np.array(features).reshape(1, -1)


def predict_stocks(model, scaler, realtime_data, top_n=10):
    """
    预测股票涨跌

    参数:
        model: 训练好的模型
        scaler: 特征标准化器
        realtime_data: 实时数据
        top_n: 返回前N只推荐股票

    返回:
        预测结果列表
    """
    predictions = []

    for stock_code, stock_data in realtime_data['data'].items():
        # 计算特征
        features_dict = calculate_features(stock_data)
        if features_dict is None:
            continue

        # 准备特征向量
        X = prepare_features_for_prediction(features_dict)

        # 标准化
        if scaler is not None:
            X_scaled = scaler.transform(X)
        else:
            X_scaled = X

        # 预测
        pred_proba = model.predict_proba(X_scaled)[0]
        pred_label = model.predict(X_scaled)[0]

        # 获取最新价格信息
        latest = stock_data[-1]

        predictions.append({
            'stock_code': stock_code,
            'stock_name': stock_code.split('.')[0],  # 简化显示
            'current_price': latest.get('price', 0),
            'change_pct': latest.get('change_pct', 0),
            'prediction': '上涨' if pred_label == 1 else '下跌',
            'confidence': pred_proba[1] if pred_label == 1 else pred_proba[0],
            'up_probability': pred_proba[1],
            'down_probability': pred_proba[0],
            'volume': latest.get('volume', 0),
            'amount': latest.get('amount', 0),
        })

    # 按上涨概率排序
    predictions.sort(key=lambda x: x['up_probability'], reverse=True)

    return predictions[:top_n]


def print_predictions(predictions):
    """打印预测结果"""
    print("\n" + "=" * 100)
    print(" 股票预测结果（基于GradientBoosting模型）")
    print("=" * 100)
    print(f" 预测时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f" 模型准确率: 83.0%")
    print(f" 模型AUC: 0.9017")
    print("=" * 100)

    print(f"\n{'排名':<6} {'股票代码':<15} {'当前价格':<12} {'涨跌幅':<12} {'预测':<8} {'上涨概率':<12} {'置信度':<10}")
    print("-" * 100)

    for i, pred in enumerate(predictions, 1):
        print(f"{i:<6} {pred['stock_code']:<15} "
              f"{pred['current_price']:<12.2f} "
              f"{pred['change_pct']:>10.2f}% "
              f"{pred['prediction']:<8} "
              f"{pred['up_probability']:>10.2%} "
              f"{pred['confidence']:>10.2%}")

    print("-" * 100)

    # 统计
    up_count = sum(1 for p in predictions if p['prediction'] == '上涨')
    down_count = len(predictions) - up_count

    print(f"\n统计:")
    print(f"  预测上涨: {up_count} 只")
    print(f"  预测下跌: {down_count} 只")
    print(f"  平均上涨概率: {np.mean([p['up_probability'] for p in predictions]):.2%}")


def save_predictions(predictions):
    """保存预测结果"""
    output_dir = Path('data/predictions')
    output_dir.mkdir(exist_ok=True, parents=True)

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_file = output_dir / f'predictions_{timestamp}.json'

    result = {
        'timestamp': timestamp,
        'model': 'GradientBoosting',
        'model_accuracy': 0.83,
        'model_auc': 0.9017,
        'predictions': predictions
    }

    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    print(f"\n[OK] 预测结果已保存: {output_file}")


def main():
    """主函数"""
    print("\n" + "=" * 100)
    print(" 量化交易系统 v3.2 - 股票预测")
    print("=" * 100)

    # 1. 加载模型
    print("\n[1/4] 加载模型...")
    model, scaler = load_model()
    if model is None:
        return

    # 2. 加载实时数据
    print("\n[2/4] 加载实时数据...")
    realtime_data = load_realtime_data()
    if realtime_data is None:
        return

    # 3. 预测
    print("\n[3/4] 进行预测...")
    predictions = predict_stocks(model, scaler, realtime_data, top_n=10)
    print(f"[OK] 预测完成，共分析 {len(realtime_data['data'])} 只股票")

    # 4. 显示结果
    print("\n[4/4] 显示结果...")
    print_predictions(predictions)

    # 5. 保存结果
    save_predictions(predictions)

    print("\n" + "=" * 100)
    print(" 预测完成！")
    print("=" * 100)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n预测被用户中断")
    except Exception as e:
        print(f"\n\n预测失败: {e}")
        import traceback
        traceback.print_exc()
