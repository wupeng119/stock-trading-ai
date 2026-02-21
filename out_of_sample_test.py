"""
样本外测试 - 使用2023年数据验证最优参数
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


def load_data(year, max_stocks=100):
    """加载指定年份数据"""
    data_root = Path(r"D:\BaiduNetdiskDownload\A股分时数据\A股_分时数据_沪深")
    zip_file = data_root / "60分钟_按年汇总" / f"{year}_60min.zip"

    if not zip_file.exists():
        return None

    all_data = []
    with zipfile.ZipFile(zip_file, 'r') as zf:
        csv_files = [f for f in zf.namelist() if f.endswith('.csv')][:max_stocks]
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

    return combined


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

    if not features_list:
        return None, None

    X = np.vstack(features_list)
    meta = np.vstack(meta_list)
    X = np.nan_to_num(X, nan=0, posinf=0, neginf=0)

    return X, meta


def backtest(model, scaler, X, meta, buy_th, sell_th, commission=0.001):
    """回测"""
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
    trades_detail = []

    for code, group in df.groupby('code'):
        group = group.sort_values('datetime').reset_index(drop=True)
        stock_capital = initial_capital / df['code'].nunique()

        position = 0
        position_price = 0
        entry_date = None

        for i in range(len(group)):
            price = group.iloc[i]['close']
            date = group.iloc[i]['datetime']
            signal = group.iloc[i]['proba']

            if signal > buy_th and position == 0:
                shares = int(stock_capital * 0.9 / price / 100) * 100
                if shares > 0:
                    cost = shares * price * (1 + commission)
                    if cost <= stock_capital:
                        stock_capital -= cost
                        position = shares
                        position_price = price
                        entry_date = date

            elif signal < sell_th and position > 0:
                revenue = position * price * (1 - commission)
                pnl_pct = (price - position_price) / position_price * 100
                stock_capital += revenue
                total_pnl.append(pnl_pct)
                trades_detail.append({
                    'code': code,
                    'entry_date': entry_date,
                    'exit_date': date,
                    'entry_price': position_price,
                    'exit_price': price,
                    'pnl_pct': pnl_pct
                })
                position = 0

        if position > 0:
            final_price = group.iloc[-1]['close']
            pnl_pct = (final_price - position_price) / position_price * 100
            total_pnl.append(pnl_pct)

    if not total_pnl:
        return None

    wins = sum(1 for p in total_pnl if p > 0)
    losses = sum(1 for p in total_pnl if p <= 0)
    avg_win = np.mean([p for p in total_pnl if p > 0]) if wins > 0 else 0
    avg_loss = np.mean([p for p in total_pnl if p <= 0]) if losses > 0 else 0

    return {
        'total_return': sum(total_pnl),
        'win_rate': wins / len(total_pnl) * 100,
        'num_trades': len(total_pnl),
        'avg_pnl': np.mean(total_pnl),
        'avg_win': avg_win,
        'avg_loss': avg_loss,
        'profit_factor': abs(avg_win * wins / (avg_loss * losses)) if losses > 0 and avg_loss != 0 else 0,
        'max_pnl': max(total_pnl),
        'min_pnl': min(total_pnl)
    }


def main():
    logger.info("=" * 80)
    logger.info("样本外测试 - 2023年数据验证")
    logger.info("=" * 80)

    # 加载模型
    logger.info("加载模型...")
    with open('data/dl_models/rf_intraday.pkl', 'rb') as f:
        model = pickle.load(f)
    with open('data/dl_models/scaler_intraday.pkl', 'rb') as f:
        scaler = pickle.load(f)

    # 测试参数组合
    test_params = [
        {'name': '高收益', 'buy': 0.50, 'sell': 0.45},
        {'name': '高效率', 'buy': 0.70, 'sell': 0.30},
        {'name': '高胜率', 'buy': 0.70, 'sell': 0.40},
        {'name': '平衡型', 'buy': 0.60, 'sell': 0.40},
    ]

    # 测试2023年数据
    logger.info("\n加载2023年数据...")
    df_2023 = load_data(2023, max_stocks=100)
    if df_2023 is None:
        logger.error("2023年数据加载失败")
        return

    X_2023, meta_2023 = prepare_features(df_2023)
    logger.info(f"2023年样本数: {len(X_2023)}")

    print("\n" + "=" * 90)
    print("2023年样本外测试结果")
    print("=" * 90)
    print(f"{'策略':<10} {'买入阈值':<10} {'卖出阈值':<10} {'总收益率':<12} {'胜率':<10} {'交易次数':<10} {'盈亏比':<10}")
    print("-" * 90)

    results_2023 = {}
    for params in test_params:
        metrics = backtest(model, scaler, X_2023, meta_2023, params['buy'], params['sell'])
        if metrics:
            results_2023[params['name']] = metrics
            print(f"{params['name']:<10} {params['buy']:<10.2f} {params['sell']:<10.2f} "
                  f"{metrics['total_return']:>8.2f}% {metrics['win_rate']:>8.2f}% "
                  f"{metrics['num_trades']:>10} {metrics['profit_factor']:>8.2f}")

    # 对比2024年数据
    logger.info("\n加载2024年数据...")
    df_2024 = load_data(2024, max_stocks=100)
    X_2024, meta_2024 = prepare_features(df_2024)
    logger.info(f"2024年样本数: {len(X_2024)}")

    print("\n" + "=" * 90)
    print("2024年测试结果（对比）")
    print("=" * 90)
    print(f"{'策略':<10} {'买入阈值':<10} {'卖出阈值':<10} {'总收益率':<12} {'胜率':<10} {'交易次数':<10} {'盈亏比':<10}")
    print("-" * 90)

    results_2024 = {}
    for params in test_params:
        metrics = backtest(model, scaler, X_2024, meta_2024, params['buy'], params['sell'])
        if metrics:
            results_2024[params['name']] = metrics
            print(f"{params['name']:<10} {params['buy']:<10.2f} {params['sell']:<10.2f} "
                  f"{metrics['total_return']:>8.2f}% {metrics['win_rate']:>8.2f}% "
                  f"{metrics['num_trades']:>10} {metrics['profit_factor']:>8.2f}")

    # 总结
    print("\n" + "=" * 90)
    print("策略稳定性分析")
    print("=" * 90)

    for name in results_2023.keys():
        if name in results_2024:
            r23 = results_2023[name]
            r24 = results_2024[name]
            stability = 1 - abs(r23['win_rate'] - r24['win_rate']) / max(r23['win_rate'], r24['win_rate'])
            print(f"\n{name}策略:")
            print(f"  2023年: 收益率 {r23['total_return']:.2f}%, 胜率 {r23['win_rate']:.2f}%")
            print(f"  2024年: 收益率 {r24['total_return']:.2f}%, 胜率 {r24['win_rate']:.2f}%")
            print(f"  胜率稳定性: {stability*100:.1f}%")

    # 保存结果
    output = {
        '2023': {k: {kk: float(vv) if isinstance(vv, (np.floating, float)) else vv
                     for kk, vv in v.items()} for k, v in results_2023.items()},
        '2024': {k: {kk: float(vv) if isinstance(vv, (np.floating, float)) else vv
                     for kk, vv in v.items()} for k, v in results_2024.items()}
    }

    with open('backtest_results/out_of_sample_test.json', 'w') as f:
        json.dump(output, f, indent=2)

    logger.info("\n结果已保存到 backtest_results/out_of_sample_test.json")
    logger.info("=" * 80)


if __name__ == '__main__':
    main()
