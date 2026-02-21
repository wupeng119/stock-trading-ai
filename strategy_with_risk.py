"""
完整交易策略 - 带止损止盈和实盘模拟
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


class TradingStrategy:
    """带止损止盈的交易策略"""

    def __init__(self, initial_capital=100000, commission=0.001):
        self.initial_capital = initial_capital
        self.commission = commission
        self.model = None
        self.scaler = None

        # 策略参数
        self.buy_threshold = 0.60
        self.sell_threshold = 0.40
        self.stop_loss = 0.05      # 5%止损
        self.take_profit = 0.15   # 15%止盈
        self.max_hold_days = 20   # 最大持仓周期

    def load_model(self):
        """加载模型"""
        with open('data/dl_models/rf_intraday.pkl', 'rb') as f:
            self.model = pickle.load(f)
        with open('data/dl_models/scaler_intraday.pkl', 'rb') as f:
            self.scaler = pickle.load(f)
        logger.info("模型加载完成")

    def prepare_features(self, df):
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
            meta_list.append(group[['code', 'datetime', 'close', 'high', 'low']].values)

        if not features_list:
            return None, None

        X = np.vstack(features_list)
        meta = np.vstack(meta_list)
        X = np.nan_to_num(X, nan=0, posinf=0, neginf=0)

        return X, meta

    def backtest_with_risk_management(self, X, meta):
        """带风险管理的回测"""
        logger.info(f"\n回测参数:")
        logger.info(f"  买入阈值: {self.buy_threshold}")
        logger.info(f"  卖出阈值: {self.sell_threshold}")
        logger.info(f"  止损: {self.stop_loss*100}%")
        logger.info(f"  止盈: {self.take_profit*100}%")
        logger.info(f"  最大持仓: {self.max_hold_days}周期")

        X_scaled = self.scaler.transform(X)
        proba = self.model.predict_proba(X_scaled)[:, 1]

        df = pd.DataFrame({
            'code': meta[:, 0],
            'datetime': meta[:, 1],
            'close': meta[:, 2].astype(float),
            'high': meta[:, 3].astype(float),
            'low': meta[:, 4].astype(float),
            'proba': proba
        })

        total_trades = []
        exit_reasons = {'signal': 0, 'stop_loss': 0, 'take_profit': 0, 'max_hold': 0}

        for code, group in df.groupby('code'):
            group = group.sort_values('datetime').reset_index(drop=True)
            stock_capital = self.initial_capital / df['code'].nunique()

            position = 0
            position_price = 0
            entry_idx = 0

            for i in range(len(group)):
                price = group.iloc[i]['close']
                high = group.iloc[i]['high']
                low = group.iloc[i]['low']
                signal = group.iloc[i]['proba']

                if position > 0:
                    # 检查止损止盈
                    pnl_pct = (price - position_price) / position_price
                    max_pnl = (high - position_price) / position_price
                    min_pnl = (low - position_price) / position_price
                    hold_periods = i - entry_idx

                    exit_reason = None

                    # 止损检查（用最低价）
                    if min_pnl <= -self.stop_loss:
                        exit_price = position_price * (1 - self.stop_loss)
                        exit_reason = 'stop_loss'

                    # 止盈检查（用最高价）
                    elif max_pnl >= self.take_profit:
                        exit_price = position_price * (1 + self.take_profit)
                        exit_reason = 'take_profit'

                    # 最大持仓期限
                    elif hold_periods >= self.max_hold_days:
                        exit_price = price
                        exit_reason = 'max_hold'

                    # 信号卖出
                    elif signal < self.sell_threshold:
                        exit_price = price
                        exit_reason = 'signal'

                    if exit_reason:
                        final_pnl = (exit_price - position_price) / position_price * 100
                        total_trades.append({
                            'code': code,
                            'entry_price': position_price,
                            'exit_price': exit_price,
                            'pnl_pct': final_pnl,
                            'exit_reason': exit_reason,
                            'hold_periods': hold_periods
                        })
                        exit_reasons[exit_reason] += 1
                        position = 0

                # 买入信号
                if signal > self.buy_threshold and position == 0:
                    shares = int(stock_capital * 0.9 / price / 100) * 100
                    if shares > 0:
                        position = shares
                        position_price = price
                        entry_idx = i

            # 强制平仓
            if position > 0:
                final_price = group.iloc[-1]['close']
                pnl_pct = (final_price - position_price) / position_price * 100
                total_trades.append({
                    'code': code,
                    'entry_price': position_price,
                    'exit_price': final_price,
                    'pnl_pct': pnl_pct,
                    'exit_reason': 'end',
                    'hold_periods': len(group) - entry_idx
                })

        return total_trades, exit_reasons

    def analyze_results(self, trades, exit_reasons):
        """分析结果"""
        if not trades:
            return None

        pnls = [t['pnl_pct'] for t in trades]
        wins = [p for p in pnls if p > 0]
        losses = [p for p in pnls if p <= 0]

        metrics = {
            'total_trades': len(trades),
            'total_return': sum(pnls),
            'win_rate': len(wins) / len(trades) * 100 if trades else 0,
            'avg_win': np.mean(wins) if wins else 0,
            'avg_loss': np.mean(losses) if losses else 0,
            'profit_factor': abs(sum(wins) / sum(losses)) if losses and sum(losses) != 0 else float('inf'),
            'avg_hold_periods': np.mean([t['hold_periods'] for t in trades]),
            'exit_reasons': exit_reasons
        }

        return metrics


def load_data(year, max_stocks=100):
    """加载数据"""
    data_root = Path(r"D:\BaiduNetdiskDownload\A股分时数据\A股_分时数据_沪深")
    zip_file = data_root / "60分钟_按年汇总" / f"{year}_60min.zip"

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


def test_risk_params():
    """测试不同风险参数"""
    logger.info("=" * 80)
    logger.info("止损止盈参数测试")
    logger.info("=" * 80)

    strategy = TradingStrategy()
    strategy.load_model()

    # 加载数据
    logger.info("加载2024年数据...")
    df = load_data(2024, max_stocks=100)
    X, meta = strategy.prepare_features(df)
    logger.info(f"样本数: {len(X)}")

    # 测试不同参数组合
    stop_losses = [0.03, 0.05, 0.08, 0.10]
    take_profits = [0.10, 0.15, 0.20, 0.30]

    results = []

    print(f"\n{'止损':<8} {'止盈':<8} {'总收益':<12} {'胜率':<10} {'盈亏比':<10} {'交易数':<10}")
    print("-" * 70)

    for sl in stop_losses:
        for tp in take_profits:
            strategy.stop_loss = sl
            strategy.take_profit = tp

            trades, exit_reasons = strategy.backtest_with_risk_management(X, meta)
            metrics = strategy.analyze_results(trades, exit_reasons)

            if metrics:
                results.append({
                    'stop_loss': sl,
                    'take_profit': tp,
                    **metrics
                })

                print(f"{sl*100:>5.0f}%   {tp*100:>5.0f}%   {metrics['total_return']:>8.1f}%  "
                      f"{metrics['win_rate']:>7.1f}%  {metrics['profit_factor']:>8.2f}  "
                      f"{metrics['total_trades']:>8}")

    # 找最优参数
    results_df = pd.DataFrame(results)
    best = results_df.loc[results_df['total_return'].idxmax()]

    print(f"\n最优参数:")
    print(f"  止损: {best['stop_loss']*100:.0f}%")
    print(f"  止盈: {best['take_profit']*100:.0f}%")
    print(f"  总收益: {best['total_return']:.1f}%")
    print(f"  胜率: {best['win_rate']:.1f}%")
    print(f"  盈亏比: {best['profit_factor']:.2f}")

    # 分析出场原因
    print(f"\n出场原因分布:")
    for reason, count in best['exit_reasons'].items():
        print(f"  {reason}: {count}")

    # 保存结果
    output_dir = Path('backtest_results')
    results_df.to_csv(output_dir / 'risk_params_test.csv', index=False)

    return best


def main():
    """主函数"""
    logger.info("=" * 80)
    logger.info("完整交易策略测试")
    logger.info(f"时间: {datetime.now()}")
    logger.info("=" * 80)

    # 测试风险参数
    best_params = test_risk_params()

    # 使用最优参数进行样本外测试
    logger.info("\n" + "=" * 80)
    logger.info("样本外验证 (2023年)")
    logger.info("=" * 80)

    strategy = TradingStrategy()
    strategy.load_model()
    strategy.stop_loss = best_params['stop_loss']
    strategy.take_profit = best_params['take_profit']

    df_2023 = load_data(2023, max_stocks=100)
    X_2023, meta_2023 = strategy.prepare_features(df_2023)

    trades_2023, exit_2023 = strategy.backtest_with_risk_management(X_2023, meta_2023)
    metrics_2023 = strategy.analyze_results(trades_2023, exit_2023)

    print(f"\n2023年样本外测试结果:")
    print(f"  总收益: {metrics_2023['total_return']:.1f}%")
    print(f"  胜率: {metrics_2023['win_rate']:.1f}%")
    print(f"  盈亏比: {metrics_2023['profit_factor']:.2f}")
    print(f"  交易次数: {metrics_2023['total_trades']}")
    print(f"  平均持仓: {metrics_2023['avg_hold_periods']:.1f}周期")

    print(f"\n出场原因:")
    for reason, count in metrics_2023['exit_reasons'].items():
        pct = count / metrics_2023['total_trades'] * 100 if metrics_2023['total_trades'] > 0 else 0
        print(f"  {reason}: {count} ({pct:.1f}%)")

    # 保存最终策略配置
    final_config = {
        'buy_threshold': strategy.buy_threshold,
        'sell_threshold': strategy.sell_threshold,
        'stop_loss': float(strategy.stop_loss),
        'take_profit': float(strategy.take_profit),
        'max_hold_days': strategy.max_hold_days,
        'backtest_2024': {
            'total_return': float(best_params['total_return']),
            'win_rate': float(best_params['win_rate']),
            'profit_factor': float(best_params['profit_factor'])
        },
        'backtest_2023': {
            'total_return': float(metrics_2023['total_return']),
            'win_rate': float(metrics_2023['win_rate']),
            'profit_factor': float(metrics_2023['profit_factor'])
        }
    }

    with open('backtest_results/final_strategy_config.json', 'w') as f:
        json.dump(final_config, f, indent=2)

    logger.info("\n策略配置已保存到 backtest_results/final_strategy_config.json")
    logger.info("=" * 80)


if __name__ == '__main__':
    main()
