# -*- coding: utf-8 -*-
"""
使用训练好的ML模型生成股票推荐
"""
import pandas as pd
import numpy as np
from pathlib import Path
import pickle
import json
from datetime import datetime

# 数据目录
DATA_DIR = Path(r'D:\BaiduNetdiskDownload\金融数据\A股全股票交易数据（已解压）')
MODEL_DIR = Path('data/ml_models')
OUTPUT_DIR = Path('data/recommendations')
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# 股票名称映射
stock_names = {
    '600519.SH': '贵州茅台', '601318.SH': '中国平安', '600036.SH': '招商银行',
    '000858.SZ': '五粮液', '000333.SZ': '美的集团', '000651.SZ': '格力电器',
    '600887.SH': '伊利股份', '002415.SZ': '海康威视', '300750.SZ': '宁德时代',
    '688981.SH': '中芯国际', '600460.SH': '士兰微', '688041.SH': '海光信息',
    '600150.SH': '中国船舶', '603019.SH': '中科曙光', '002304.SZ': '洋河股份',
}


def load_latest_data():
    """加载最新数据"""
    # 加载2024和2025年数据
    all_dfs = []
    for year in [2024, 2025]:
        for market in ['上证', '深圳']:
            file_path = DATA_DIR / f'A股交易数据{market}-{year}.csv'
            if file_path.exists():
                df = pd.read_csv(file_path, encoding='utf-8-sig')
                all_dfs.append(df)

    if not all_dfs:
        return None

    combined = pd.concat(all_dfs, ignore_index=True)

    # 列名标准化
    col_map = {
        '日期': 'date', '股票代码': 'code', '股票名称': 'name',
        '开盘价': 'open', '最高价': 'high', '最低价': 'low', '收盘价': 'close',
        '成交量(手)': 'volume', '成交额(元)': 'amount', '换手率(%)': 'turnover',
        '涨幅(%)': 'change_pct', '振幅%': 'amplitude',
        '均线_5日': 'ma5', '均线_10日': 'ma10', '均线_20日': 'ma20', '均线_60日': 'ma60',
        'RSI_6日指标': 'rsi6', 'RSI_12日指标': 'rsi12',
        'BOLL_中轨': 'boll_mid', 'BOLL_上轨': 'boll_upper', 'BOLL_下轨': 'boll_lower',
    }
    combined = combined.rename(columns=col_map)

    # 过滤ST股票
    if 'name' in combined.columns:
        combined = combined[~combined['name'].str.contains('ST|退市', na=False)]

    return combined


def extract_features_for_prediction(group):
    """提取预测特征"""
    if len(group) < 30:
        return None

    features = {}
    close = group['close'].values
    high = group['high'].values
    low = group['low'].values
    volume = group['volume'].values

    # 使用最后一天的数据
    features['price_position'] = (close[-1] - low[-1]) / (high[-1] - low[-1] + 1e-10)
    features['return_1d'] = (close[-1] - close[-2]) / close[-2] if len(close) > 1 else 0

    vol_ma5 = np.mean(volume[-5:])
    features['volume_ratio'] = volume[-1] / (vol_ma5 + 1)
    features['amplitude'] = (high[-1] - low[-1]) / (close[-1] + 1e-10)

    if 'ma5' in group.columns:
        features['ma5_ratio'] = close[-1] / (group['ma5'].values[-1] + 1e-10)
        features['ma10_ratio'] = close[-1] / (group['ma10'].values[-1] + 1e-10)
        features['ma20_ratio'] = close[-1] / (group['ma20'].values[-1] + 1e-10)
    else:
        features['ma5_ratio'] = close[-1] / (np.mean(close[-5:]) + 1e-10)
        features['ma10_ratio'] = close[-1] / (np.mean(close[-10:]) + 1e-10)
        features['ma20_ratio'] = close[-1] / (np.mean(close[-20:]) + 1e-10)

    if 'rsi6' in group.columns:
        features['rsi6'] = group['rsi6'].values[-1] if not pd.isna(group['rsi6'].values[-1]) else 50
        features['rsi12'] = group['rsi12'].values[-1] if not pd.isna(group['rsi12'].values[-1]) else 50
    else:
        features['rsi6'] = 50
        features['rsi12'] = 50

    if 'boll_mid' in group.columns and 'boll_upper' in group.columns:
        boll_upper = group['boll_upper'].values[-1]
        boll_lower = group['boll_lower'].values[-1]
        features['boll_position'] = (close[-1] - boll_lower) / (boll_upper - boll_lower + 1e-10)
    else:
        features['boll_position'] = 0.5

    if 'change_pct' in group.columns:
        features['change_pct'] = group['change_pct'].values[-1] if not pd.isna(group['change_pct'].values[-1]) else 0
    else:
        features['change_pct'] = 0

    if 'turnover' in group.columns:
        features['turnover'] = group['turnover'].values[-1] if not pd.isna(group['turnover'].values[-1]) else 0
    else:
        features['turnover'] = 0

    return features


def calculate_long_term_score(group):
    """计算长线评分"""
    if len(group) < 60:
        return 0

    close = group['close'].values
    score = 0

    # 多头排列
    ma20 = np.mean(close[-20:])
    ma60 = np.mean(close[-60:])
    if close[-1] > ma20 > ma60:
        score += 40
    elif close[-1] > ma60:
        score += 20

    # 距离高点有上涨空间
    max_price = np.max(close)
    if close[-1] < max_price * 0.85:
        score += 30
    elif close[-1] < max_price * 0.95:
        score += 15

    # 近期涨幅温和
    ret_60 = (close[-1] - close[-60]) / close[-60]
    if 0 < ret_60 < 0.2:
        score += 30
    elif -0.1 < ret_60 <= 0:
        score += 20

    return score


def main():
    print("=" * 60)
    print("ML-Based Stock Recommendation System")
    print("=" * 60)

    # 加载模型
    print("\nLoading ML models...")
    try:
        with open(MODEL_DIR / 'RandomForest_full_data.pkl', 'rb') as f:
            rf_model = pickle.load(f)
        with open(MODEL_DIR / 'scaler_full_data.pkl', 'rb') as f:
            scaler = pickle.load(f)
        with open(MODEL_DIR / 'feature_names.pkl', 'rb') as f:
            feature_names = pickle.load(f)
        print("  Models loaded successfully")
    except Exception as e:
        print(f"  Error loading models: {e}")
        return

    # 加载数据
    print("\nLoading latest stock data...")
    df = load_latest_data()
    if df is None:
        print("  No data found!")
        return
    print(f"  Loaded {len(df)} records")

    # 获取最新日期的数据
    latest_date = df['date'].max()
    print(f"  Latest date: {latest_date}")

    # 按股票分组预测
    print("\nGenerating predictions...")
    predictions = []

    for code, group in df.groupby('code'):
        group = group.sort_values('date').reset_index(drop=True)

        # 只处理有足够数据的股票
        if len(group) < 30:
            continue

        # 提取特征
        features = extract_features_for_prediction(group)
        if features is None:
            continue

        # 构建特征向量
        try:
            X = np.array([[features.get(f, 0) for f in feature_names]])
            X = np.nan_to_num(X, nan=0, posinf=0, neginf=0)
            X_scaled = scaler.transform(X)

            # 预测
            prob = rf_model.predict_proba(X_scaled)[0][1]

            # 计算长线评分
            long_term_score = calculate_long_term_score(group)

            predictions.append({
                'code': code,
                'name': group['name'].values[-1] if 'name' in group.columns else code,
                'price': group['close'].values[-1],
                'ml_prob': prob,
                'long_term_score': long_term_score,
                'volume': group['volume'].values[-1],
                'turnover': group['turnover'].values[-1] if 'turnover' in group.columns else 0,
            })
        except Exception as e:
            continue

    print(f"  Processed {len(predictions)} stocks")

    # 短线推荐（ML概率最高）
    short_term = sorted(predictions, key=lambda x: x['ml_prob'], reverse=True)[:10]

    # 长线推荐（长线评分最高）
    long_term = sorted(predictions, key=lambda x: x['long_term_score'], reverse=True)[:10]

    # 安全打印函数
    def safe_print(msg):
        try:
            print(msg)
        except UnicodeEncodeError:
            print(msg.encode('utf-8', errors='replace').decode('utf-8', errors='replace'))

    # 输出结果
    safe_print("\n" + "=" * 60)
    safe_print("SHORT-TERM RECOMMENDATIONS (Hold 1-3 days)")
    safe_print("=" * 60)

    for i, s in enumerate(short_term[:5], 1):
        name = s['name'] if isinstance(s['name'], str) else str(s['code'])
        safe_print(f"\n{i}. {name} ({s['code']})")
        safe_print(f"   Price: {s['price']:.2f} CNY")
        safe_print(f"   ML Probability: {s['ml_prob']*100:.1f}%")
        safe_print(f"   Stop Loss: -5% | Take Profit: +8%")

    safe_print("\n" + "=" * 60)
    safe_print("LONG-TERM RECOMMENDATIONS (Hold 1 year)")
    safe_print("=" * 60)

    for i, s in enumerate(long_term[:5], 1):
        name = s['name'] if isinstance(s['name'], str) else str(s['code'])
        safe_print(f"\n{i}. {name} ({s['code']})")
        safe_print(f"   Price: {s['price']:.2f} CNY")
        safe_print(f"   Long-term Score: {s['long_term_score']}/100")
        safe_print(f"   Stop Loss: -15% | Target: +50%")

    # 保存结果
    result = {
        'date': latest_date,
        'short_term': [
            {
                'code': s['code'],
                'name': s['name'],
                'price': float(s['price']),
                'ml_prob': float(s['ml_prob']),
                'stop_loss': -0.05,
                'take_profit': 0.08,
            }
            for s in short_term[:5]
        ],
        'long_term': [
            {
                'code': s['code'],
                'name': s['name'],
                'price': float(s['price']),
                'score': int(s['long_term_score']),
                'stop_loss': -0.15,
                'take_profit': 0.50,
            }
            for s in long_term[:5]
        ]
    }

    output_file = OUTPUT_DIR / f'ml_recommendations_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print("\n" + "=" * 60)
    print(f"Results saved to: {output_file}")
    print("DISCLAIMER: For reference only. Invest at your own risk.")
    print("=" * 60)


if __name__ == '__main__':
    main()
