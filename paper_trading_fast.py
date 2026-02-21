"""
实盘模拟交易系统 - 优化版
预计算所有特征，加速模拟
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


def load_and_prepare_data(year=2024, max_stocks=50):
    """加载数据并预计算所有特征"""
    # 加载模型
    with open('data/dl_models/rf_intraday.pkl', 'rb') as f:
        model = pickle.load(f)
    with open('data/dl_models/scaler_intraday.pkl', 'rb') as f:
        scaler = pickle.load(f)

    # 加载数据
    data_root = Path(r"D:\BaiduNetdiskDownload\A股分时数据\A股_分时数据_沪深")
    zip_file = data_root / "60分钟_按年汇总" / f"{year}_60min.zip"

    all_data = []
    with zipfile.ZipFile(zip_file, 'r') as zf:
        csv_files = [f for f in zf.namelist() if f.endswith('.csv')][:max_stocks]
        for csv_file in csv_files:
            try:
                with zf.open(csv_file) as f:
                    df = pd.read_csv(f)
                    if len(df) > 30:
                        df['code'] = csv_file.replace('.csv', '').split('/')[-1]
                        all_data.append(df)
            except:
                continue

    combined = pd.concat(all_data, ignore_index=True)
    col_mapping = {'时间': 'datetime', '开盘价': 'open', '收盘价': 'close',
                   '最高价': 'high', '最低价': 'low', '成交量': 'volume'}
    combined = combined.rename(columns={k: v for k, v in col_mapping.items() if k in combined.columns})
    combined = combined.loc[:, ~combined.columns.duplicated()]

    # 预计算所有特征
    result_data = []

    for code, group in combined.groupby('code'):
        group = group.sort_values('datetime').reset_index(drop=True)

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
        result_data.append(group)

    df = pd.concat(result_data, ignore_index=True)

    # 计算预测概率
    feature_cols = ['returns', 'ma5', 'ma10', 'ma20', 'std5', 'std10',
                   'vol_ratio', 'price_range', 'upper_shadow', 'lower_shadow',
                   'rsi', 'macd', 'macd_signal']

    X = df[feature_cols].values
    X = np.nan_to_num(X, nan=0, posinf=0, neginf=0)
    X_scaled = scaler.transform(X)
    df['proba'] = model.predict_proba(X_scaled)[:, 1]

    return df, model, scaler


def run_paper_trading(df, initial_capital=100000):
    """运行模拟交易"""
    # 加载配置
    config_path = Path('backtest_results/final_strategy_config.json')
    if config_path.exists():
        with open(config_path, 'r') as f:
            config = json.load(f)
        buy_th = config['buy_threshold']
        sell_th = config['sell_threshold']
        stop_loss = config['stop_loss']
        take_profit = config['take_profit']
        max_hold = config.get('max_hold_days', 20)
    else:
        buy_th, sell_th = 0.60, 0.40
        stop_loss, take_profit = 0.10, 0.20
        max_hold = 20

    commission = 0.001

    # 获取所有交易日期
    dates = sorted(df['datetime'].unique())
    logger.info(f"交易周期数: {len(dates)}")

    # 交易状态
    cash = initial_capital
    positions = {}
    trades = []
    equity_curve = []

    for idx, date in enumerate(dates):
        day_data = df[df['datetime'] == date]

        # 检查现有持仓
        for code in list(positions.keys()):
            pos = positions[code]
            stock_data = day_data[day_data['code'] == code]

            if len(stock_data) == 0:
                continue

            row = stock_data.iloc[0]
            price = row['close']
            signal = row['proba']

            entry_price = pos['price']
            entry_idx = pos['entry_idx']
            pnl_pct = (price - entry_price) / entry_price
            hold_periods = idx - entry_idx

            exit_reason = None

            # 风险检查
            if pnl_pct <= -stop_loss:
                exit_reason = 'stop_loss'
            elif pnl_pct >= take_profit:
                exit_reason = 'take_profit'
            elif hold_periods >= max_hold:
                exit_reason = 'max_hold'
            elif signal < sell_th:
                exit_reason = 'signal'

            if exit_reason:
                revenue = pos['shares'] * price * (1 - commission)
                cash += revenue
                trades.append({
                    'date': date,
                    'code': code,
                    'action': 'SELL',
                    'price': price,
                    'shares': pos['shares'],
                    'pnl_pct': pnl_pct * 100,
                    'reason': exit_reason
                })
                del positions[code]

        # 寻找买入机会
        buy_candidates = day_data[day_data['proba'] > buy_th].sort_values('proba', ascending=False)

        for _, row in buy_candidates.iterrows():
            code = row['code']
            if code in positions:
                continue

            price = row['close']
            max_amount = cash * 0.1
            shares = int(max_amount / price / 100) * 100

            if shares <= 0:
                continue

            cost = shares * price * (1 + commission)
            if cost > cash:
                continue

            cash -= cost
            positions[code] = {
                'shares': shares,
                'price': price,
                'entry_idx': idx
            }

            trades.append({
                'date': date,
                'code': code,
                'action': 'BUY',
                'price': price,
                'shares': shares,
                'signal': row['proba']
            })

        # 计算当日权益
        position_value = sum(
            pos['shares'] * df[(df['datetime'] == date) & (df['code'] == code)]['close'].values[0]
            for code, pos in positions.items()
            if len(df[(df['datetime'] == date) & (df['code'] == code)]) > 0
        )
        equity_curve.append({
            'date': date,
            'cash': cash,
            'position_value': position_value,
            'total': cash + position_value
        })

        if (idx + 1) % 100 == 0:
            logger.info(f"进度: {idx+1}/{len(dates)}, 权益: {cash + position_value:,.0f}")

    # 强制平仓
    final_date = dates[-1]
    for code, pos in list(positions.items()):
        stock_data = df[(df['datetime'] == final_date) & (df['code'] == code)]
        if len(stock_data) > 0:
            price = stock_data.iloc[0]['close']
            pnl_pct = (price - pos['price']) / pos['price']
            revenue = pos['shares'] * price * (1 - commission)
            cash += revenue
            trades.append({
                'date': final_date,
                'code': code,
                'action': 'SELL',
                'price': price,
                'shares': pos['shares'],
                'pnl_pct': pnl_pct * 100,
                'reason': 'final'
            })

    return trades, equity_curve, cash


def analyze_results(trades, equity_curve, initial_capital, final_cash):
    """分析结果"""
    sell_trades = [t for t in trades if t['action'] == 'SELL']

    if not sell_trades:
        logger.warning("没有完成的交易")
        return

    # 统计
    total_return = (final_cash / initial_capital - 1) * 100
    wins = sum(1 for t in sell_trades if t.get('pnl_pct', 0) > 0)
    win_rate = wins / len(sell_trades) * 100

    avg_win = np.mean([t['pnl_pct'] for t in sell_trades if t.get('pnl_pct', 0) > 0]) if wins > 0 else 0
    losses = len(sell_trades) - wins
    avg_loss = abs(np.mean([t['pnl_pct'] for t in sell_trades if t.get('pnl_pct', 0) <= 0])) if losses > 0 else 1
    profit_factor = avg_win / avg_loss if avg_loss > 0 else float('inf')

    # 出场原因统计
    reasons = {}
    for t in sell_trades:
        r = t.get('reason', 'unknown')
        reasons[r] = reasons.get(r, 0) + 1

    # 权益曲线分析
    equity_df = pd.DataFrame(equity_curve)
    max_equity = equity_df['total'].cummax()
    drawdown = (max_equity - equity_df['total']) / max_equity * 100
    max_drawdown = drawdown.max()

    print("\n" + "=" * 80)
    print("实盘模拟结果")
    print("=" * 80)

    print(f"\n资金变化:")
    print(f"  初始资金: {initial_capital:,.0f}")
    print(f"  最终资金: {final_cash:,.0f}")
    print(f"  总收益率: {total_return:.2f}%")
    print(f"  最大回撤: {max_drawdown:.2f}%")

    print(f"\n交易统计:")
    print(f"  总交易次数: {len(trades)}")
    print(f"  完成交易: {len(sell_trades)}")
    print(f"  胜率: {win_rate:.2f}%")
    print(f"  盈亏比: {profit_factor:.2f}")
    print(f"  平均盈利: {avg_win:.2f}%")
    print(f"  平均亏损: {avg_loss:.2f}%")

    print(f"\n出场原因:")
    for reason, count in sorted(reasons.items(), key=lambda x: -x[1]):
        pct = count / len(sell_trades) * 100
        print(f"  {reason}: {count} ({pct:.1f}%)")

    # 保存结果
    output_dir = Path('backtest_results')
    output_dir.mkdir(exist_ok=True)

    results = {
        'timestamp': datetime.now().isoformat(),
        'initial_capital': initial_capital,
        'final_capital': final_cash,
        'total_return': total_return,
        'max_drawdown': max_drawdown,
        'num_trades': len(sell_trades),
        'win_rate': win_rate,
        'profit_factor': profit_factor,
        'exit_reasons': reasons
    }

    with open(output_dir / 'paper_trading_results.json', 'w') as f:
        json.dump(results, f, indent=2)

    trades_df = pd.DataFrame(trades)
    trades_df.to_csv(output_dir / 'paper_trading_trades.csv', index=False)

    equity_df.to_csv(output_dir / 'paper_trading_equity.csv', index=False)

    logger.info(f"\n结果已保存到 {output_dir}/")

    return results


def main():
    logger.info("=" * 80)
    logger.info("实盘模拟交易系统")
    logger.info("=" * 80)

    # 加载数据
    logger.info("加载数据并计算特征...")
    df, model, scaler = load_and_prepare_data(year=2024, max_stocks=50)
    logger.info(f"数据量: {len(df)}")

    # 运行模拟
    logger.info("\n开始模拟交易...")
    initial_capital = 100000
    trades, equity_curve, final_cash = run_paper_trading(df, initial_capital)

    # 分析结果
    analyze_results(trades, equity_curve, initial_capital, final_cash)

    logger.info("=" * 80)


if __name__ == '__main__':
    main()
