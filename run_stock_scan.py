"""
选股系统 - 使用训练好的模型生成买入推荐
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


def load_model():
    """加载模型"""
    with open('data/dl_models/rf_intraday.pkl', 'rb') as f:
        model = pickle.load(f)
    with open('data/dl_models/scaler_intraday.pkl', 'rb') as f:
        scaler = pickle.load(f)
    return model, scaler


def calculate_features(df):
    """计算特征"""
    df = df.copy()
    df['returns'] = df['close'].pct_change()
    df['ma5'] = df['close'].rolling(5).mean() / df['close']
    df['ma10'] = df['close'].rolling(10).mean() / df['close']
    df['ma20'] = df['close'].rolling(20).mean() / df['close']
    df['std5'] = df['close'].rolling(5).std() / df['close']
    df['std10'] = df['close'].rolling(10).std() / df['close']
    df['vol_ma5'] = df['volume'].rolling(5).mean()
    df['vol_ratio'] = df['volume'] / df['vol_ma5']
    df['price_range'] = (df['high'] - df['low']) / df['close']
    df['upper_shadow'] = (df['high'] - df[['open', 'close']].max(axis=1)) / df['close']
    df['lower_shadow'] = (df[['open', 'close']].min(axis=1) - df['low']) / df['close']

    delta = df['close'].diff()
    gain = delta.where(delta > 0, 0).rolling(14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
    df['rsi'] = 100 - (100 / (1 + gain / (loss + 1e-10)))

    exp1 = df['close'].ewm(span=12).mean()
    exp2 = df['close'].ewm(span=26).mean()
    df['macd'] = exp1 - exp2
    df['macd_signal'] = df['macd'].ewm(span=9).mean()

    return df


def scan_stocks(model, scaler, year=2024, max_stocks=300):
    """扫描股票"""
    data_root = Path(r"D:\BaiduNetdiskDownload\A股分时数据\A股_分时数据_沪深")
    zip_file = data_root / "60分钟_按年汇总" / f"{year}_60min.zip"

    feature_cols = ['returns', 'ma5', 'ma10', 'ma20', 'std5', 'std10',
                   'vol_ratio', 'price_range', 'upper_shadow', 'lower_shadow',
                   'rsi', 'macd', 'macd_signal']

    results = []

    with zipfile.ZipFile(zip_file, 'r') as zf:
        csv_files = [f for f in zf.namelist() if f.endswith('.csv')][:max_stocks]

        for i, csv_file in enumerate(csv_files):
            try:
                with zf.open(csv_file) as f:
                    df = pd.read_csv(f)

                if len(df) < 30:
                    continue

                code = csv_file.replace('.csv', '').split('/')[-1]
                col_mapping = {'时间': 'datetime', '开盘价': 'open', '收盘价': 'close',
                              '最高价': 'high', '最低价': 'low', '成交量': 'volume', '名称': 'name'}
                df = df.rename(columns={k: v for k, v in col_mapping.items() if k in df.columns})
                df = df.sort_values('datetime').reset_index(drop=True)

                df = calculate_features(df)
                latest = df.iloc[-1]

                X = latest[feature_cols].values.reshape(1, -1)
                X = np.nan_to_num(X, nan=0, posinf=0, neginf=0)
                X_scaled = scaler.transform(X)
                proba = model.predict_proba(X_scaled)[0, 1]

                results.append({
                    'code': code,
                    'name': latest.get('name', code),
                    'price': latest['close'],
                    'signal': proba,
                    'rsi': latest['rsi'],
                    'macd': latest['macd'],
                    'vol_ratio': latest['vol_ratio'],
                    'change': latest['returns'] * 100
                })
            except:
                continue

            if (i + 1) % 100 == 0:
                logger.info(f"进度: {i+1}/{len(csv_files)}")

    return sorted(results, key=lambda x: x['signal'], reverse=True)


def main():
    print("=" * 80)
    print(f"选股系统 - {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 80)

    model, scaler = load_model()
    logger.info("模型加载完成")

    results = scan_stocks(model, scaler, year=2024, max_stocks=300)
    logger.info(f"扫描完成: {len(results)} 只股票")

    # 加载配置
    with open('backtest_results/final_strategy_config.json', 'r') as f:
        config = json.load(f)

    buy_th = config['buy_threshold']
    buy_signals = [r for r in results if r['signal'] > buy_th]
    strong_buy = [r for r in results if r['signal'] > 0.70]

    print(f"\n扫描结果: {len(results)} 只股票")
    print(f"买入信号 (>{buy_th}): {len(buy_signals)} 只")
    print(f"强烈推荐 (>0.70): {len(strong_buy)} 只")

    if strong_buy:
        print(f"\n{'='*80}")
        print("强烈推荐")
        print(f"{'='*80}")
        print(f"{'代码':<12} {'信号':<8} {'价格':<10} {'RSI':<8} {'量比':<8} {'涨跌':<8}")
        print("-" * 80)
        for r in strong_buy[:15]:
            print(f"{r['code']:<12} {r['signal']:.4f}  {r['price']:>8.2f}  "
                  f"{r['rsi']:>6.1f}  {r['vol_ratio']:>6.2f}  {r['change']:>6.2f}%")

    if buy_signals:
        print(f"\n{'='*80}")
        print("买入推荐 TOP 20")
        print(f"{'='*80}")
        print(f"{'代码':<12} {'信号':<8} {'价格':<10} {'RSI':<8} {'量比':<8} {'涨跌':<8}")
        print("-" * 80)
        for r in buy_signals[:20]:
            print(f"{r['code']:<12} {r['signal']:.4f}  {r['price']:>8.2f}  "
                  f"{r['rsi']:>6.1f}  {r['vol_ratio']:>6.2f}  {r['change']:>6.2f}%")

    # 保存结果
    output_dir = Path('backtest_results')
    pd.DataFrame(results).to_csv(output_dir / 'stock_signals.csv', index=False, encoding='utf-8-sig')

    report = {
        'timestamp': datetime.now().isoformat(),
        'total': len(results),
        'buy_signals': len(buy_signals),
        'strong_buy': len(strong_buy),
        'recommendations': strong_buy[:20]
    }
    with open(output_dir / 'selection_report.json', 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print(f"\n结果已保存到 {output_dir}/")
    print("=" * 80)


if __name__ == '__main__':
    main()
