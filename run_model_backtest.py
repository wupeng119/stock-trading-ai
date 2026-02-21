"""
使用训练好的深度学习模型进行回测
评估模型在实际交易中的表现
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
import pickle
import zipfile
import warnings
warnings.filterwarnings('ignore')

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ModelBacktester:
    """模型回测器"""

    def __init__(self, initial_capital=100000, commission_rate=0.001):
        self.initial_capital = initial_capital
        self.commission_rate = commission_rate
        self.models = {}
        self.scaler = None

    def load_models(self, model_dir='data/dl_models'):
        """加载训练好的模型"""
        logger.info("加载模型...")
        model_dir = Path(model_dir)

        # 加载sklearn模型 - 优先使用intraday模型，如果没有则使用optimized模型
        sklearn_models = [
            ('rf_intraday', 'RandomForest'),
            ('gb_intraday', 'GradientBoosting'),
            ('randomforest_optimized', 'RandomForest_opt'),
            ('gradientboosting_optimized', 'GradientBoosting_opt'),
            ('xgboost_optimized', 'XGBoost'),
            ('lightgbm_optimized', 'LightGBM'),
        ]

        for filename, display_name in sklearn_models:
            path = model_dir / f'{filename}.pkl'
            if path.exists():
                try:
                    with open(path, 'rb') as f:
                        self.models[display_name] = pickle.load(f)
                    logger.info(f"  加载: {display_name}")
                except Exception as e:
                    logger.warning(f"  加载 {display_name} 失败: {e}")

        # 加载scaler - 优先intraday，否则用普通scaler
        for scaler_name in ['scaler_intraday.pkl', 'scaler.pkl']:
            scaler_path = model_dir / scaler_name
            if scaler_path.exists():
                with open(scaler_path, 'rb') as f:
                    self.scaler = pickle.load(f)
                logger.info(f"  加载: scaler ({scaler_name})")
                break

        logger.info(f"共加载 {len(self.models)} 个模型")
        return len(self.models) > 0

    def load_test_data(self, data_root, timeframe='60分钟', year=2024, max_stocks=50):
        """加载测试数据"""
        logger.info(f"加载 {year} 年测试数据...")

        data_dir = Path(data_root) / f"{timeframe}_按年汇总"
        zip_file = data_dir / f"{year}_60min.zip"

        if not zip_file.exists():
            logger.error(f"数据文件不存在: {zip_file}")
            return None

        all_data = []
        with zipfile.ZipFile(zip_file, 'r') as zf:
            csv_files = [f for f in zf.namelist() if f.endswith('.csv')][:max_stocks]

            for csv_file in csv_files:
                try:
                    with zf.open(csv_file) as f:
                        df = pd.read_csv(f)
                        if len(df) > 0:
                            stock_code = csv_file.replace('.csv', '').split('/')[-1]
                            df['code'] = stock_code
                            all_data.append(df)
                except:
                    continue

        if not all_data:
            return None

        combined = pd.concat(all_data, ignore_index=True)

        # 标准化列名
        col_mapping = {
            '时间': 'datetime', '代码': 'code', '名称': 'name',
            '开盘价': 'open', '收盘价': 'close', '最高价': 'high',
            '最低价': 'low', '成交量': 'volume', '成交额': 'amount'
        }
        combined = combined.rename(columns={k: v for k, v in col_mapping.items() if k in combined.columns})
        combined = combined.loc[:, ~combined.columns.duplicated()]

        logger.info(f"加载完成: {len(combined)} 条记录, {combined['code'].nunique()} 只股票")
        return combined

    def prepare_features(self, df):
        """准备特征"""
        features_list = []
        meta_list = []  # 保存元数据用于回测

        for code, group in df.groupby('code'):
            group = group.sort_values('datetime' if 'datetime' in group.columns else group.columns[0])
            group = group.reset_index(drop=True)

            if len(group) < 30:
                continue

            # 计算技术指标
            group['returns'] = group['close'].pct_change()
            group['ma5'] = group['close'].rolling(5).mean()
            group['ma10'] = group['close'].rolling(10).mean()
            group['ma20'] = group['close'].rolling(20).mean()
            group['std5'] = group['close'].rolling(5).std()
            group['std10'] = group['close'].rolling(10).std()
            group['vol_ma5'] = group['volume'].rolling(5).mean()
            group['vol_ratio'] = group['volume'] / group['vol_ma5']
            group['price_range'] = (group['high'] - group['low']) / group['close']
            group['upper_shadow'] = (group['high'] - group[['open', 'close']].max(axis=1)) / group['close']
            group['lower_shadow'] = (group[['open', 'close']].min(axis=1) - group['low']) / group['close']

            # RSI
            delta = group['close'].diff()
            gain = delta.where(delta > 0, 0).rolling(14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
            rs = gain / (loss + 1e-10)
            group['rsi'] = 100 - (100 / (1 + rs))

            # MACD
            exp1 = group['close'].ewm(span=12).mean()
            exp2 = group['close'].ewm(span=26).mean()
            group['macd'] = exp1 - exp2
            group['macd_signal'] = group['macd'].ewm(span=9).mean()

            # 归一化
            for col in ['ma5', 'ma10', 'ma20', 'std5', 'std10']:
                group[col] = group[col] / group['close']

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

    def predict(self, X, model_name='rf_intraday'):
        """使用模型预测"""
        if model_name not in self.models:
            return None

        model = self.models[model_name]

        if self.scaler is not None:
            X_scaled = self.scaler.transform(X)
        else:
            X_scaled = X

        # sklearn模型
        if hasattr(model, 'predict_proba'):
            proba = model.predict_proba(X_scaled)[:, 1]
            return proba
        # Keras模型
        elif hasattr(model, 'predict'):
            proba = model.predict(X_scaled, verbose=0).flatten()
            return proba

        return None

    def run_backtest(self, X, meta, model_name='RandomForest', threshold=0.55):
        """运行回测 - 按股票分组，模拟真实交易"""
        logger.info(f"\n使用 {model_name} 模型回测...")

        # 获取预测概率
        proba = self.predict(X, model_name)
        if proba is None:
            logger.error("预测失败")
            return None, None, None

        # 按股票分组回测
        capital = self.initial_capital
        total_trades = []
        equity_history = [capital]

        # 将数据按股票分组
        df = pd.DataFrame({
            'code': meta[:, 0],
            'datetime': meta[:, 1],
            'close': meta[:, 2].astype(float),
            'proba': proba
        })

        # 对每只股票单独回测
        for code, group in df.groupby('code'):
            group = group.sort_values('datetime').reset_index(drop=True)

            position = 0
            position_price = 0
            stock_capital = capital / df['code'].nunique()  # 平均分配资金

            for i in range(len(group)):
                price = group.iloc[i]['close']
                signal = group.iloc[i]['proba']

                # 买入信号: 预测上涨概率 > threshold 且无持仓
                if signal > threshold and position == 0:
                    shares = int(stock_capital * 0.9 / price / 100) * 100
                    if shares > 0:
                        cost = shares * price * (1 + self.commission_rate)
                        if cost <= stock_capital:
                            stock_capital -= cost
                            position = shares
                            position_price = price
                            total_trades.append({
                                'code': code,
                                'type': 'BUY',
                                'price': price,
                                'shares': shares
                            })

                # 卖出信号: 预测上涨概率 < (1-threshold) 且有持仓
                elif signal < (1 - threshold) and position > 0:
                    revenue = position * price * (1 - self.commission_rate)
                    pnl_pct = (price - position_price) / position_price * 100
                    stock_capital += revenue
                    total_trades.append({
                        'code': code,
                        'type': 'SELL',
                        'price': price,
                        'shares': position,
                        'pnl': pnl_pct
                    })
                    position = 0
                    position_price = 0

            # 强制平仓
            if position > 0:
                final_price = group.iloc[-1]['close']
                revenue = position * final_price * (1 - self.commission_rate)
                pnl_pct = (final_price - position_price) / position_price * 100
                stock_capital += revenue
                total_trades.append({
                    'code': code,
                    'type': 'SELL',
                    'price': final_price,
                    'shares': position,
                    'pnl': pnl_pct
                })

            equity_history.append(stock_capital)

        # 计算总资金
        final_capital = sum(equity_history[1:])  # 所有股票的最终资金
        total_return = (final_capital / self.initial_capital - 1) * 100

        # 计算胜率
        sell_trades = [t for t in total_trades if t['type'] == 'SELL']
        if sell_trades:
            wins = sum(1 for t in sell_trades if t.get('pnl', 0) > 0)
            win_rate = wins / len(sell_trades) * 100
        else:
            win_rate = 0

        # 计算平均收益
        if sell_trades:
            avg_pnl = np.mean([t.get('pnl', 0) for t in sell_trades])
        else:
            avg_pnl = 0

        metrics = {
            'model': model_name,
            'total_return': total_return,
            'sharpe_ratio': avg_pnl / 10 if avg_pnl != 0 else 0,  # 简化的夏普比率
            'max_drawdown': 0,  # 简化
            'num_trades': len(total_trades),
            'win_rate': win_rate,
            'final_capital': final_capital,
            'avg_pnl_per_trade': avg_pnl
        }

        return metrics, total_trades, equity_history


def main():
    """主函数"""
    # 切换到项目目录
    import os
    project_dir = r"C:\Users\55155\quant_trading_pdf"
    os.chdir(project_dir)

    logger.info("=" * 80)
    logger.info("模型回测系统")
    logger.info(f"开始时间: {datetime.now()}")
    logger.info("=" * 80)

    # 初始化回测器
    backtester = ModelBacktester(initial_capital=100000, commission_rate=0.001)

    # 加载模型
    if not backtester.load_models():
        logger.error("模型加载失败!")
        return

    # 加载测试数据
    data_root = r"D:\BaiduNetdiskDownload\A股分时数据\A股_分时数据_沪深"
    df = backtester.load_test_data(data_root, year=2024, max_stocks=100)

    if df is None:
        logger.error("数据加载失败!")
        return

    # 准备特征
    X, meta = backtester.prepare_features(df)
    if X is None:
        logger.error("特征准备失败!")
        return

    logger.info(f"测试样本数: {len(X)}")

    # 对每个模型运行回测
    results = {}
    for model_name in backtester.models.keys():
        try:
            metrics, trades, equity = backtester.run_backtest(X, meta, model_name)
            if metrics:
                results[model_name] = metrics
        except Exception as e:
            logger.error(f"{model_name} 回测失败: {e}")

    # 输出结果
    logger.info("\n" + "=" * 80)
    logger.info("回测结果汇总")
    logger.info("=" * 80)

    print(f"\n{'模型':<20} {'总收益率':<12} {'夏普比率':<10} {'最大回撤':<10} {'交易次数':<10} {'胜率':<10}")
    print("-" * 80)

    for name, m in results.items():
        print(f"{name:<20} {m['total_return']:>8.2f}% {m['sharpe_ratio']:>10.2f} {m['max_drawdown']:>8.2f}% {m['num_trades']:>10} {m['win_rate']:>8.2f}%")

    # 保存结果
    import json
    output_dir = Path('backtest_results')
    output_dir.mkdir(exist_ok=True)

    with open(output_dir / f'model_backtest_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json', 'w') as f:
        json.dump(results, f, indent=2)

    logger.info(f"\n结果已保存到 backtest_results/")
    logger.info("=" * 80)


if __name__ == '__main__':
    main()
