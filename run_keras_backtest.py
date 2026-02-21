"""
使用Keras模型运行回测
Backtest with Keras Models
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import os
import numpy as np
import pandas as pd
from pathlib import Path
import logging
from datetime import datetime
import json
import pickle
import warnings
warnings.filterwarnings('ignore')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class KerasBacktestEngine:
    """Keras模型回测引擎"""

    def __init__(self, initial_capital=100000, commission=0.001, slippage=0.001):
        self.initial_capital = initial_capital
        self.commission = commission
        self.slippage = slippage
        self.model = None
        self.scaler = None

    def load_model(self, model_path='data/dl_models/dnn_model.h5'):
        """加载Keras模型"""
        from tensorflow import keras

        logger.info(f"Loading model from {model_path}")
        self.model = keras.models.load_model(model_path)

        # 加载scaler
        scaler_path = 'data/dl_models/scaler.pkl'
        if Path(scaler_path).exists():
            with open(scaler_path, 'rb') as f:
                self.scaler = pickle.load(f)
            logger.info("Scaler loaded")

        logger.info("Model loaded successfully")

    def prepare_features(self, df):
        """准备特征"""
        features = pd.DataFrame()

        features['returns'] = df['close'].pct_change()
        features['volatility'] = features['returns'].rolling(20).std()

        # RSI
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs = gain / loss
        features['rsi'] = 100 - (100 / (1 + rs))

        # MACD
        exp1 = df['close'].ewm(span=12, adjust=False).mean()
        exp2 = df['close'].ewm(span=26, adjust=False).mean()
        features['macd'] = exp1 - exp2
        features['signal'] = features['macd'].ewm(span=9, adjust=False).mean()

        # 价格比率
        ma5 = df['close'].rolling(5).mean()
        ma20 = df['close'].rolling(20).mean()
        features['price_ma5_ratio'] = df['close'] / ma5
        features['price_ma20_ratio'] = df['close'] / ma20
        features['high_low_ratio'] = (df['high'] - df['low']) / df['close']

        # 成交量
        vol_ma5 = df['volume'].rolling(5).mean()
        features['volume_ratio'] = df['volume'] / vol_ma5

        # change_pct
        if 'change_pct' in df.columns:
            features['change_pct'] = df['change_pct']
        else:
            features['change_pct'] = features['returns'] * 100

        return features

    def run_backtest(self, data_path, start_date=None, end_date=None):
        """运行回测"""
        logger.info("=" * 80)
        logger.info("Starting Backtest")
        logger.info("=" * 80)

        # 加载数据
        if data_path.endswith('.csv'):
            df = pd.read_csv(data_path)
        else:
            df = pd.read_parquet(data_path)

        logger.info(f"Data loaded: {len(df)} records")

        # 准备特征
        features = self.prepare_features(df)
        features = features.dropna()

        logger.info(f"Features prepared: {len(features)} samples")

        # 标准化
        feature_cols = ['returns', 'volatility', 'rsi', 'macd', 'signal',
                       'price_ma5_ratio', 'price_ma20_ratio', 'high_low_ratio',
                       'volume_ratio', 'change_pct']

        available_cols = [c for c in feature_cols if c in features.columns]
        X = features[available_cols].values

        # 处理NaN
        X = np.nan_to_num(X, nan=0, posinf=0, neginf=0)

        if self.scaler:
            # 确保特征数量匹配
            if X.shape[1] == self.scaler.n_features_in_:
                X = self.scaler.transform(X)
            else:
                from sklearn.preprocessing import StandardScaler
                scaler = StandardScaler()
                X = scaler.fit_transform(X)

        # 预测
        logger.info("Generating predictions...")
        predictions = self.model.predict(X, verbose=0)
        signals = (predictions > 0.5).astype(int).flatten()

        # 对齐数据
        df_aligned = df.iloc[len(df) - len(signals):].copy()
        df_aligned['signal'] = signals
        df_aligned['prediction'] = predictions.flatten()

        # 回测
        logger.info("Running backtest simulation...")
        results = self._simulate_trading(df_aligned)

        return results

    def _simulate_trading(self, df):
        """模拟交易"""
        cash = self.initial_capital
        position = 0
        position_price = 0

        trades = []
        equity_curve = []
        daily_returns = []

        prev_equity = self.initial_capital

        for i, row in df.iterrows():
            price = row['close']
            signal = row['signal']

            # 计算当前权益
            equity = cash + position * price
            daily_return = (equity - prev_equity) / prev_equity if prev_equity > 0 else 0
            daily_returns.append(daily_return)
            prev_equity = equity

            equity_curve.append({
                'date': row.get('date', i),
                'equity': equity,
                'cash': cash,
                'position_value': position * price,
                'price': price
            })

            # 交易逻辑
            if signal == 1 and position == 0:  # 买入信号
                # 计算可买数量
                buy_price = price * (1 + self.slippage)
                max_shares = int(cash * 0.95 / buy_price)  # 保留5%现金

                if max_shares > 0:
                    cost = max_shares * buy_price * (1 + self.commission)
                    cash -= cost
                    position = max_shares
                    position_price = buy_price

                    trades.append({
                        'date': row.get('date', i),
                        'type': 'BUY',
                        'price': buy_price,
                        'shares': max_shares,
                        'cost': cost
                    })

            elif signal == 0 and position > 0:  # 卖出信号
                sell_price = price * (1 - self.slippage)
                revenue = position * sell_price * (1 - self.commission)
                profit = revenue - position * position_price

                trades.append({
                    'date': row.get('date', i),
                    'type': 'SELL',
                    'price': sell_price,
                    'shares': position,
                    'revenue': revenue,
                    'profit': profit
                })

                cash += revenue
                position = 0
                position_price = 0

        # 计算最终权益
        final_price = df.iloc[-1]['close']
        final_equity = cash + position * final_price

        # 计算指标
        metrics = self._calculate_metrics(equity_curve, trades, daily_returns)

        return {
            'trades': trades,
            'equity_curve': equity_curve,
            'metrics': metrics,
            'final_equity': final_equity
        }

    def _calculate_metrics(self, equity_curve, trades, daily_returns):
        """计算回测指标"""
        if not equity_curve:
            return {}

        equities = [e['equity'] for e in equity_curve]

        # 总收益率
        total_return = (equities[-1] - self.initial_capital) / self.initial_capital * 100

        # 最大回撤
        peak = equities[0]
        max_drawdown = 0
        for eq in equities:
            if eq > peak:
                peak = eq
            drawdown = (peak - eq) / peak * 100
            if drawdown > max_drawdown:
                max_drawdown = drawdown

        # 夏普比率 (假设无风险利率为3%)
        if daily_returns:
            returns_array = np.array(daily_returns)
            avg_return = np.mean(returns_array) * 252  # 年化
            std_return = np.std(returns_array) * np.sqrt(252)
            sharpe_ratio = (avg_return - 0.03) / std_return if std_return > 0 else 0
        else:
            sharpe_ratio = 0

        # 交易统计
        num_trades = len([t for t in trades if t['type'] == 'SELL'])
        winning_trades = len([t for t in trades if t['type'] == 'SELL' and t.get('profit', 0) > 0])
        win_rate = winning_trades / num_trades * 100 if num_trades > 0 else 0

        # 平均收益
        profits = [t.get('profit', 0) for t in trades if t['type'] == 'SELL']
        avg_profit = np.mean(profits) if profits else 0

        return {
            'total_return': total_return,
            'max_drawdown': max_drawdown,
            'sharpe_ratio': sharpe_ratio,
            'num_trades': num_trades,
            'win_rate': win_rate,
            'avg_profit': avg_profit,
            'final_equity': equities[-1]
        }


def main():
    """主函数"""
    logger.info("=" * 80)
    logger.info("Keras Model Backtest")
    logger.info(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 80)

    # 创建回测引擎
    engine = KerasBacktestEngine(
        initial_capital=100000,
        commission=0.001,
        slippage=0.001
    )

    # 加载模型
    model_path = 'data/dl_models/dnn_model.h5'
    if not Path(model_path).exists():
        logger.error(f"Model not found: {model_path}")
        return

    engine.load_model(model_path)

    # 查找数据文件 - 只选择有标准列名的文件
    data_dir = Path('data/historical_data')
    data_files = []

    for f in data_dir.glob('*.csv'):
        try:
            df = pd.read_csv(f, nrows=1)
            if 'close' in df.columns:
                data_files.append(f)
            if len(data_files) >= 50:  # 测试50只股票
                break
        except:
            continue

    if not data_files:
        logger.error("No compatible data files found")
        return

    logger.info(f"Found {len(data_files)} compatible data files")

    # 对多只股票进行回测
    all_results = []

    for data_file in data_files:
        try:
            results = engine.run_backtest(str(data_file))
            results['stock'] = data_file.stem
            all_results.append(results)
        except Exception as e:
            continue

    # 汇总结果
    logger.info("\n" + "=" * 80)
    logger.info("Backtest Results Summary")
    logger.info("=" * 80)

    total_returns = []
    win_rates = []
    sharpe_ratios = []

    for r in all_results:
        m = r['metrics']
        total_returns.append(m['total_return'])
        win_rates.append(m['win_rate'])
        sharpe_ratios.append(m['sharpe_ratio'])

    if total_returns:
        logger.info("\n" + "=" * 80)
        logger.info("Overall Statistics:")
        logger.info(f"  Stocks Tested: {len(total_returns)}")
        logger.info(f"  Average Return: {np.mean(total_returns):.2f}%")
        logger.info(f"  Best Return: {np.max(total_returns):.2f}%")
        logger.info(f"  Worst Return: {np.min(total_returns):.2f}%")
        logger.info(f"  Positive Returns: {len([r for r in total_returns if r > 0])}/{len(total_returns)}")
        logger.info(f"  Average Win Rate: {np.mean(win_rates):.2f}%")
        logger.info(f"  Average Sharpe: {np.mean(sharpe_ratios):.2f}")

    # 保存结果
    output_dir = Path('backtest_results')
    output_dir.mkdir(exist_ok=True)

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    results_file = output_dir / f'backtest_results_{timestamp}.json'

    with open(results_file, 'w') as f:
        # 转换为可序列化格式
        save_data = []
        for r in all_results:
            save_data.append({
                'stock': r['stock'],
                'metrics': r['metrics'],
                'num_trades': len(r['trades'])
            })
        json.dump(save_data, f, indent=2)

    logger.info(f"\nResults saved to: {results_file}")
    logger.info("=" * 80)


if __name__ == '__main__':
    main()
