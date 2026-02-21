"""
策略参数优化
寻找最优交易阈值和仓位管理参数
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import os
os.chdir(r"C:\Users\55155\quant_trading_pdf")

import numpy as np
import pandas as pd
from pathlib import Path
import pickle
import zipfile
import logging
from datetime import datetime
import json

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def load_model_and_data():
    """加载模型和数据"""
    # 加载模型
    with open('data/dl_models/rf_intraday.pkl', 'rb') as f:
        model = pickle.load(f)
    with open('data/dl_models/scaler_intraday.pkl', 'rb') as f:
        scaler = pickle.load(f)

    # 加载数据
    data_root = Path(r"D:\BaiduNetdiskDownload\A股分时数据\A股_分时数据_沪深")
    zip_file = data_root / "60分钟_按年汇总" / "2024_60min.zip"

    all_data = []
    with zipfile.ZipFile(zip_file, 'r') as zf:
        csv_files = [f for f in zf.namelist() if f.endswith('.csv')][:100]
        for csv_file in csv_files:
            try:
                with zf.open(csv_file) as f:
                    df = pd.read_csv(f)
                    if len(df) > 0:
                        df['code'] = csv_file.replace('.csv', '').split('/')[-1]
                        all_data.append(df)
            except:
                continue

    combined = pd.concat(all_data, ignore_index=True)
    col_mapping = {'时间': 'datetime', '开盘价': 'open', '收盘价': 'close',
                   '最高价': 'high', '最低价': 'low', '成交量': 'volume'}
    combined = combined.rename(columns={k: v for k, v in col_mapping.items() if k in combined.columns})
    combined = combined.loc[:, ~combined.columns.duplicated()]

    return model, scaler, combined


def prepare_features(df):
    """准备特征"""
    features_list = []
    meta_list = []

    for code, group in df.groupby('code'):
        group = group.sort_values('datetime' if 'datetime' in group.columns else group.columns[0])
        group = group.reset_index(drop=True)

        if len(group) < 30:
            continue

        group['returns'] = group['close'].pct_change()
        group['ma5'] = group['close'].rolling(5).mean() / group['close']
        group['ma10'] = group['close'].rolling(10).mean() / group['close']
        group['ma20'] = group['close'].rolling(20).mean() / group['close']
        group['std5'] = group['close'].rolling(5).std() / group['close']
        group['std10'] = group['close'].rolling(10).std() / group['close']
        group['vol_ma5'] = group['volume'].rolling(5).mean()
        group['vol_ratio'] = group['volume'] / group['vol_ma5']
        group['price_range'] = (group['high'] - group['low']) / group['close']
        group['upper_shadow'] = (group['high'] - group[['open', 'close']].max(axis=1)) / group['close']
        group['lower_shadow'] = (group[['open', 'close']].min(axis=1) - group['low']) / group['close']

        delta = group['close'].diff()
        gain = delta.where(delta > 0, 0).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        group['rsi'] = 100 - (100 / (1 + gain / (loss + 1e-10)))

        exp1 = group['close'].ewm(span=12).mean()
        exp2 = group['close'].ewm(span=26).mean()
        group['macd'] = exp1 - exp2
        group['macd_signal'] = group['macd'].ewm(span=9).mean()

        group = group.dropna()
        if len(group) < 10:
            continue

        feature_cols = ['returns', 'ma5', 'ma10', 'ma20', 'std5', 'std10',
                       'vol_ratio', 'price_range', 'upper_shadow', 'lower_shadow',
                       'rsi', 'macd', 'macd_signal']

        features_list.append(group[feature_cols].values)
        meta_list.append(group[['code', 'datetime', 'close']].values)

    X = np.vstack(features_list)
    meta = np.vstack(meta_list)
    X = np.nan_to_num(X, nan=0, posinf=0, neginf=0)

    return X, meta


def backtest_with_params(model, scaler, X, meta, buy_threshold, sell_threshold,
                         position_size=0.9, commission=0.001):
    """使用指定参数回测"""
    X_scaled = scaler.transform(X)
    proba = model.predict_proba(X_scaled)[:, 1]

    df = pd.DataFrame({
        'code': meta[:, 0],
        'datetime': meta[:, 1],
        'close': meta[:, 2].astype(float),
        'proba': proba
    })

    initial_capital = 100000
    total_pnl = []

    for code, group in df.groupby('code'):
        group = group.sort_values('datetime').reset_index(drop=True)
        stock_capital = initial_capital / df['code'].nunique()

        position = 0
        position_price = 0

        for i in range(len(group)):
            price = group.iloc[i]['close']
            signal = group.iloc[i]['proba']

            if signal > buy_threshold and position == 0:
                shares = int(stock_capital * position_size / price / 100) * 100
                if shares > 0:
                    cost = shares * price * (1 + commission)
                    if cost <= stock_capital:
                        stock_capital -= cost
                        position = shares
                        position_price = price

            elif signal < sell_threshold and position > 0:
                revenue = position * price * (1 - commission)
                pnl_pct = (price - position_price) / position_price * 100
                stock_capital += revenue
                total_pnl.append(pnl_pct)
                position = 0

        # 强制平仓
        if position > 0:
            final_price = group.iloc[-1]['close']
            pnl_pct = (final_price - position_price) / position_price * 100
            total_pnl.append(pnl_pct)

    if not total_pnl:
        return {'total_return': 0, 'win_rate': 0, 'num_trades': 0, 'avg_pnl': 0}

    wins = sum(1 for p in total_pnl if p > 0)

    return {
        'total_return': sum(total_pnl),
        'win_rate': wins / len(total_pnl) * 100,
        'num_trades': len(total_pnl),
        'avg_pnl': np.mean(total_pnl)
    }


def optimize():
    """参数优化"""
    logger.info("=" * 80)
    logger.info("策略参数优化")
    logger.info("=" * 80)

    # 加载数据
    logger.info("加载模型和数据...")
    model, scaler, df = load_model_and_data()

    logger.info("准备特征...")
    X, meta = prepare_features(df)
    logger.info(f"样本数: {len(X)}")

    # 参数网格
    buy_thresholds = [0.50, 0.52, 0.55, 0.58, 0.60, 0.65, 0.70]
    sell_thresholds = [0.30, 0.35, 0.40, 0.45, 0.48, 0.50]

    results = []

    logger.info("\n开始参数搜索...")
    print(f"\n{'买入阈值':<10} {'卖出阈值':<10} {'总收益率':<12} {'胜率':<10} {'交易次数':<10} {'平均收益':<10}")
    print("-" * 70)

    for buy_th in buy_thresholds:
        for sell_th in sell_thresholds:
            if sell_th >= buy_th:
                continue

            metrics = backtest_with_params(model, scaler, X, meta, buy_th, sell_th)

            results.append({
                'buy_threshold': buy_th,
                'sell_threshold': sell_th,
                **metrics
            })

            print(f"{buy_th:<10.2f} {sell_th:<10.2f} {metrics['total_return']:>8.2f}% "
                  f"{metrics['win_rate']:>8.2f}% {metrics['num_trades']:>10} {metrics['avg_pnl']:>8.2f}%")

    # 找最优参数
    results_df = pd.DataFrame(results)

    # 按总收益率排序
    best_return = results_df.loc[results_df['total_return'].idxmax()]

    # 按夏普比率（收益/交易次数）排序
    results_df['efficiency'] = results_df['total_return'] / (results_df['num_trades'] + 1)
    best_efficiency = results_df.loc[results_df['efficiency'].idxmax()]

    logger.info("\n" + "=" * 80)
    logger.info("优化结果")
    logger.info("=" * 80)

    print(f"\n最高收益率参数:")
    print(f"  买入阈值: {best_return['buy_threshold']:.2f}")
    print(f"  卖出阈值: {best_return['sell_threshold']:.2f}")
    print(f"  总收益率: {best_return['total_return']:.2f}%")
    print(f"  胜率: {best_return['win_rate']:.2f}%")
    print(f"  交易次数: {int(best_return['num_trades'])}")

    print(f"\n最高效率参数:")
    print(f"  买入阈值: {best_efficiency['buy_threshold']:.2f}")
    print(f"  卖出阈值: {best_efficiency['sell_threshold']:.2f}")
    print(f"  总收益率: {best_efficiency['total_return']:.2f}%")
    print(f"  胜率: {best_efficiency['win_rate']:.2f}%")
    print(f"  交易次数: {int(best_efficiency['num_trades'])}")

    # 保存结果
    output_dir = Path('backtest_results')
    output_dir.mkdir(exist_ok=True)

    results_df.to_csv(output_dir / 'optimization_results.csv', index=False)

    best_params = {
        'best_return': {
            'buy_threshold': float(best_return['buy_threshold']),
            'sell_threshold': float(best_return['sell_threshold']),
            'total_return': float(best_return['total_return']),
            'win_rate': float(best_return['win_rate']),
            'num_trades': int(best_return['num_trades'])
        },
        'best_efficiency': {
            'buy_threshold': float(best_efficiency['buy_threshold']),
            'sell_threshold': float(best_efficiency['sell_threshold']),
            'total_return': float(best_efficiency['total_return']),
            'win_rate': float(best_efficiency['win_rate']),
            'num_trades': int(best_efficiency['num_trades'])
        }
    }

    with open(output_dir / 'best_params.json', 'w') as f:
        json.dump(best_params, f, indent=2)

    logger.info(f"\n结果已保存到 {output_dir}/")
    logger.info("=" * 80)

    return best_params


if __name__ == '__main__':
    optimize()
