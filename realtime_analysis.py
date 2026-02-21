# -*- coding: utf-8 -*-
"""
获取2026年实时数据并合并分析
"""
import pandas as pd
import numpy as np
from pathlib import Path
import pickle
import json
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

# 尝试导入数据源
try:
    import akshare as ak
    HAS_AKSHARE = True
except:
    HAS_AKSHARE = False

try:
    import tushare as ts
    ts.set_token('0f9d5afd6e98e086c4a3ad5debf85e6c0a254ff9e44693f6c3451052')
    pro = ts.pro_api()
    HAS_TUSHARE = True
except:
    HAS_TUSHARE = False

DATA_DIR = Path(r'D:\BaiduNetdiskDownload\金融数据\A股全股票交易数据（已解压）')
MODEL_DIR = Path('data/ml_models')
OUTPUT_DIR = Path('data/recommendations')


def get_realtime_data_akshare(codes, start_date='20260101', end_date='20260220'):
    """使用AKShare获取实时数据"""
    if not HAS_AKSHARE:
        return None

    all_data = []
    print(f"  Fetching realtime data via AKShare...")

    for i, code in enumerate(codes[:100]):  # 限制数量
        try:
            # 转换代码格式
            if code.startswith('sh'):
                symbol = code[2:]
            elif code.startswith('sz'):
                symbol = code[2:]
            elif code.startswith('bj'):
                symbol = code[2:]
            else:
                continue

            df = ak.stock_zh_a_hist(symbol=symbol, period="daily",
                                    start_date=start_date, end_date=end_date, adjust="qfq")
            if df is not None and len(df) > 0:
                df['code'] = code
                all_data.append(df)
        except Exception as e:
            continue

        if (i + 1) % 20 == 0:
            print(f"    Fetched {i+1} stocks...")

    if all_data:
        combined = pd.concat(all_data, ignore_index=True)
        # 标准化列名
        col_map = {
            '日期': 'date', '开盘': 'open', '收盘': 'close',
            '最高': 'high', '最低': 'low', '成交量': 'volume',
            '成交额': 'amount', '换手率': 'turnover', '涨跌幅': 'change_pct'
        }
        combined = combined.rename(columns=col_map)
        return combined
    return None


def get_realtime_data_tushare(codes, start_date='20260101', end_date='20260220'):
    """使用Tushare获取实时数据"""
    if not HAS_TUSHARE:
        return None

    all_data = []
    print(f"  Fetching realtime data via Tushare...")

    for i, code in enumerate(codes[:50]):  # 限制数量避免API限制
        try:
            # 转换代码格式
            if code.startswith('sh'):
                ts_code = code[2:] + '.SH'
            elif code.startswith('sz'):
                ts_code = code[2:] + '.SZ'
            elif code.startswith('bj'):
                ts_code = code[2:] + '.BJ'
            else:
                continue

            df = pro.daily(ts_code=ts_code, start_date=start_date, end_date=end_date)
            if df is not None and len(df) > 0:
                df['code'] = code
                all_data.append(df)
        except Exception as e:
            continue

        if (i + 1) % 10 == 0:
            print(f"    Fetched {i+1} stocks...")
            import time
            time.sleep(0.5)  # 避免API限制

    if all_data:
        combined = pd.concat(all_data, ignore_index=True)
        col_map = {
            'trade_date': 'date', 'open': 'open', 'close': 'close',
            'high': 'high', 'low': 'low', 'vol': 'volume',
            'amount': 'amount', 'pct_chg': 'change_pct'
        }
        combined = combined.rename(columns=col_map)
        return combined
    return None


def load_historical_data():
    """加载历史数据（包括2026年）"""
    all_dfs = []
    for year in [2024, 2025, 2026]:  # 加入2026年
        for market in ['上证', '深圳']:
            file_path = DATA_DIR / f'A股交易数据{market}-{year}.csv'
            if file_path.exists():
                df = pd.read_csv(file_path, encoding='utf-8-sig')
                print(f"    Loaded {year} {market}: {len(df)} rows")
                all_dfs.append(df)

    combined = pd.concat(all_dfs, ignore_index=True)
    col_map = {
        '日期': 'date', '股票代码': 'code', '股票名称': 'name',
        '开盘价': 'open', '最高价': 'high', '最低价': 'low', '收盘价': 'close',
        '成交量(手)': 'volume', '成交额(元)': 'amount', '换手率(%)': 'turnover',
        '涨幅(%)': 'change_pct', '振幅%': 'amplitude',
        '均线_5日': 'ma5', '均线_10日': 'ma10', '均线_20日': 'ma20', '均线_60日': 'ma60',
        'RSI_6日指标': 'rsi6', 'RSI_12日指标': 'rsi12',
    }
    combined = combined.rename(columns=col_map)

    if 'name' in combined.columns:
        combined = combined[~combined['name'].str.contains('ST|退市', na=False)]

    return combined


def extract_features(group):
    """提取预测特征"""
    if len(group) < 30:
        return None

    features = {}
    close = group['close'].values
    high = group['high'].values
    low = group['low'].values
    volume = group['volume'].values

    features['price_position'] = (close[-1] - low[-1]) / (high[-1] - low[-1] + 1e-10)
    features['return_1d'] = (close[-1] - close[-2]) / close[-2] if len(close) > 1 else 0
    features['volume_ratio'] = volume[-1] / (np.mean(volume[-5:]) + 1)
    features['amplitude'] = (high[-1] - low[-1]) / (close[-1] + 1e-10)
    features['ma5_ratio'] = close[-1] / (np.mean(close[-5:]) + 1e-10)
    features['ma10_ratio'] = close[-1] / (np.mean(close[-10:]) + 1e-10)
    features['ma20_ratio'] = close[-1] / (np.mean(close[-20:]) + 1e-10)

    # RSI计算
    delta = np.diff(close[-15:])
    gain = np.mean(delta[delta > 0]) if len(delta[delta > 0]) > 0 else 0
    loss = -np.mean(delta[delta < 0]) if len(delta[delta < 0]) > 0 else 0
    rs = gain / (loss + 1e-10)
    features['rsi6'] = 100 - (100 / (1 + rs))
    features['rsi12'] = features['rsi6']

    # BOLL位置
    ma20 = np.mean(close[-20:])
    std20 = np.std(close[-20:])
    boll_upper = ma20 + 2 * std20
    boll_lower = ma20 - 2 * std20
    features['boll_position'] = (close[-1] - boll_lower) / (boll_upper - boll_lower + 1e-10)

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
        return 0, []

    close = group['close'].values
    score = 0
    reasons = []

    ma20 = np.mean(close[-20:])
    ma60 = np.mean(close[-60:])

    if close[-1] > ma20 > ma60:
        score += 40
        reasons.append(f"多头排列: 价格{close[-1]:.2f} > MA20({ma20:.2f}) > MA60({ma60:.2f})")
    elif close[-1] > ma60:
        score += 20
        reasons.append(f"站上MA60: {close[-1]:.2f} > {ma60:.2f}")

    max_price = np.max(close)
    distance = (max_price - close[-1]) / max_price * 100
    if close[-1] < max_price * 0.85:
        score += 30
        reasons.append(f"上涨空间: 距高点{max_price:.2f}有{distance:.1f}%空间")
    elif close[-1] < max_price * 0.95:
        score += 15
        reasons.append(f"有一定空间: 距高点{distance:.1f}%")

    ret_60 = (close[-1] - close[-60]) / close[-60] * 100
    if 0 < ret_60 < 20:
        score += 30
        reasons.append(f"涨幅温和: 60日涨{ret_60:.1f}%")
    elif -10 < ret_60 <= 0:
        score += 20
        reasons.append(f"小幅回调: 60日跌{abs(ret_60):.1f}%")

    return score, reasons


def main():
    print("=" * 70)
    print("  REALTIME DATA ANALYSIS (2024-2026)")
    print("=" * 70)

    # 加载历史数据
    print("\n[1] Loading historical data (2024-2025)...")
    hist_df = load_historical_data()
    print(f"    Loaded {len(hist_df)} records")
    print(f"    Date range: {hist_df['date'].min()} ~ {hist_df['date'].max()}")

    # 获取需要更新的股票代码
    codes = hist_df['code'].unique().tolist()
    print(f"    Total stocks: {len(codes)}")

    # 获取实时数据
    print("\n[2] Fetching realtime data (2026-01 ~ 2026-02)...")
    realtime_df = None

    if HAS_AKSHARE:
        realtime_df = get_realtime_data_akshare(codes[:100])

    if realtime_df is None and HAS_TUSHARE:
        realtime_df = get_realtime_data_tushare(codes[:50])

    if realtime_df is not None and len(realtime_df) > 0:
        print(f"    Fetched {len(realtime_df)} realtime records")
        print(f"    Date range: {realtime_df['date'].min()} ~ {realtime_df['date'].max()}")

        # 合并数据
        combined_df = pd.concat([hist_df, realtime_df], ignore_index=True)
        combined_df = combined_df.sort_values(['code', 'date']).reset_index(drop=True)
        print(f"\n[3] Combined data: {len(combined_df)} records")
        print(f"    Date range: {combined_df['date'].min()} ~ {combined_df['date'].max()}")
    else:
        print("    No realtime data available, using historical data only")
        combined_df = hist_df

    # 加载模型
    print("\n[4] Loading ML models...")
    try:
        with open(MODEL_DIR / 'RandomForest_full_data.pkl', 'rb') as f:
            rf_model = pickle.load(f)
        with open(MODEL_DIR / 'scaler_full_data.pkl', 'rb') as f:
            scaler = pickle.load(f)
        with open(MODEL_DIR / 'feature_names.pkl', 'rb') as f:
            feature_names = pickle.load(f)
        print("    Models loaded")
    except Exception as e:
        print(f"    Error: {e}")
        return

    # 生成预测
    print("\n[5] Generating predictions...")
    predictions = []

    for code, group in combined_df.groupby('code'):
        group = group.sort_values('date').reset_index(drop=True)
        if len(group) < 30:
            continue

        features = extract_features(group)
        if features is None:
            continue

        try:
            X = np.array([[features.get(f, 0) for f in feature_names]])
            X = np.nan_to_num(X, nan=0, posinf=0, neginf=0)
            X_scaled = scaler.transform(X)
            prob = rf_model.predict_proba(X_scaled)[0][1]

            long_score, reasons = calculate_long_term_score(group)

            predictions.append({
                'code': code,
                'name': group['name'].values[-1] if 'name' in group.columns else code,
                'price': group['close'].values[-1],
                'ml_prob': prob,
                'long_score': long_score,
                'reasons': reasons,
                'latest_date': str(group['date'].values[-1]),
            })
        except:
            continue

    print(f"    Processed {len(predictions)} stocks")

    # 输出结果
    short_term = sorted(predictions, key=lambda x: x['ml_prob'], reverse=True)[:5]
    long_term = sorted(predictions, key=lambda x: x['long_score'], reverse=True)[:5]

    print("\n" + "=" * 70)
    print("  SHORT-TERM RECOMMENDATIONS (Hold 1-3 days)")
    print("=" * 70)
    for i, s in enumerate(short_term, 1):
        name = s['name'] if isinstance(s['name'], str) else s['code']
        print(f"\n  {i}. {name} ({s['code']})")
        print(f"     Price: {s['price']:.2f} CNY | ML Prob: {s['ml_prob']*100:.1f}%")
        print(f"     Latest Data: {s['latest_date']}")

    print("\n" + "=" * 70)
    print("  LONG-TERM RECOMMENDATIONS (Hold 1 year)")
    print("=" * 70)
    for i, s in enumerate(long_term, 1):
        name = s['name'] if isinstance(s['name'], str) else s['code']
        print(f"\n  {i}. {name} ({s['code']})")
        print(f"     Price: {s['price']:.2f} CNY | Score: {s['long_score']}/100")
        print(f"     Latest Data: {s['latest_date']}")
        if s['reasons']:
            print(f"     Reasons:")
            for r in s['reasons']:
                print(f"       - {r}")

    # 保存结果
    result = {
        'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'data_range': f"{combined_df['date'].min()} ~ {combined_df['date'].max()}",
        'short_term': [{
            'code': s['code'], 'name': s['name'], 'price': s['price'],
            'ml_prob': s['ml_prob'], 'latest_date': s['latest_date']
        } for s in short_term],
        'long_term': [{
            'code': s['code'], 'name': s['name'], 'price': s['price'],
            'score': s['long_score'], 'reasons': s['reasons'], 'latest_date': s['latest_date']
        } for s in long_term]
    }

    output_file = OUTPUT_DIR / f"realtime_recommendations_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(f"\n  Results saved to: {output_file}")
    print("\n" + "=" * 70)
    print("  DISCLAIMER: For reference only. Invest at your own risk.")
    print("=" * 70)


if __name__ == '__main__':
    main()
