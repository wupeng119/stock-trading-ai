"""
实盘模拟交易系统
模拟真实交易环境，生成每日交易信号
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
from datetime import datetime, timedelta
import json

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class PaperTradingSystem:
    """模拟交易系统"""

    def __init__(self, initial_capital=100000):
        self.initial_capital = initial_capital
        self.cash = initial_capital
        self.positions = {}  # {code: {'shares': n, 'price': p, 'entry_date': d}}
        self.trades_history = []
        self.daily_equity = []

        # 加载策略配置
        config_path = Path('backtest_results/final_strategy_config.json')
        if config_path.exists():
            with open(config_path, 'r') as f:
                config = json.load(f)
            self.buy_threshold = config['buy_threshold']
            self.sell_threshold = config['sell_threshold']
            self.stop_loss = config['stop_loss']
            self.take_profit = config['take_profit']
            self.max_hold = config.get('max_hold_days', config.get('max_hold_periods', 20))
        else:
            self.buy_threshold = 0.60
            self.sell_threshold = 0.40
            self.stop_loss = 0.10
            self.take_profit = 0.20
            self.max_hold = 20

        self.commission = 0.001
        self.model = None
        self.scaler = None

    def load_model(self):
        """加载模型"""
        with open('data/dl_models/rf_intraday.pkl', 'rb') as f:
            self.model = pickle.load(f)
        with open('data/dl_models/scaler_intraday.pkl', 'rb') as f:
            self.scaler = pickle.load(f)
        logger.info("模型加载完成")

    def calculate_features(self, stock_data):
        """计算单只股票的特征"""
        df = stock_data.copy()

        if len(df) < 30:
            return None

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

        feature_cols = ['returns', 'ma5', 'ma10', 'ma20', 'std5', 'std10',
                       'vol_ratio', 'price_range', 'upper_shadow', 'lower_shadow',
                       'rsi', 'macd', 'macd_signal']

        latest = df[feature_cols].iloc[-1].values.reshape(1, -1)
        latest = np.nan_to_num(latest, nan=0, posinf=0, neginf=0)

        return latest

    def get_signal(self, features):
        """获取交易信号"""
        if features is None:
            return 0, 0.5

        X_scaled = self.scaler.transform(features)
        proba = self.model.predict_proba(X_scaled)[0, 1]

        if proba > self.buy_threshold:
            return 1, proba  # 买入
        elif proba < self.sell_threshold:
            return -1, proba  # 卖出
        else:
            return 0, proba  # 持有

    def check_risk(self, code, current_price, current_idx):
        """检查风险管理条件"""
        if code not in self.positions:
            return None

        pos = self.positions[code]
        entry_price = pos['price']
        entry_idx = pos['entry_idx']

        pnl_pct = (current_price - entry_price) / entry_price
        hold_periods = current_idx - entry_idx

        if pnl_pct <= -self.stop_loss:
            return 'stop_loss'
        elif pnl_pct >= self.take_profit:
            return 'take_profit'
        elif hold_periods >= self.max_hold:
            return 'max_hold'

        return None

    def execute_buy(self, code, price, date, idx):
        """执行买入"""
        if code in self.positions:
            return False

        # 计算可买数量（每只股票最多用10%资金）
        max_amount = self.cash * 0.1
        shares = int(max_amount / price / 100) * 100

        if shares <= 0:
            return False

        cost = shares * price * (1 + self.commission)
        if cost > self.cash:
            return False

        self.cash -= cost
        self.positions[code] = {
            'shares': shares,
            'price': price,
            'entry_date': date,
            'entry_idx': idx
        }

        self.trades_history.append({
            'date': date,
            'code': code,
            'action': 'BUY',
            'price': price,
            'shares': shares,
            'cost': cost
        })

        return True

    def execute_sell(self, code, price, date, reason='signal'):
        """执行卖出"""
        if code not in self.positions:
            return False

        pos = self.positions[code]
        shares = pos['shares']
        entry_price = pos['price']

        revenue = shares * price * (1 - self.commission)
        pnl = revenue - shares * entry_price * (1 + self.commission)
        pnl_pct = (price - entry_price) / entry_price * 100

        self.cash += revenue
        del self.positions[code]

        self.trades_history.append({
            'date': date,
            'code': code,
            'action': 'SELL',
            'price': price,
            'shares': shares,
            'revenue': revenue,
            'pnl': pnl,
            'pnl_pct': pnl_pct,
            'reason': reason
        })

        return True

    def get_portfolio_value(self, prices):
        """计算组合价值"""
        position_value = sum(
            pos['shares'] * prices.get(code, pos['price'])
            for code, pos in self.positions.items()
        )
        return self.cash + position_value

    def run_simulation(self, data_path, year=2024):
        """运行模拟交易"""
        logger.info("=" * 80)
        logger.info(f"模拟交易 - {year}年")
        logger.info("=" * 80)

        # 加载数据
        data_root = Path(data_path)
        zip_file = data_root / "60分钟_按年汇总" / f"{year}_60min.zip"

        all_data = {}
        with zipfile.ZipFile(zip_file, 'r') as zf:
            csv_files = [f for f in zf.namelist() if f.endswith('.csv')][:50]
            for csv_file in csv_files:
                try:
                    with zf.open(csv_file) as f:
                        df = pd.read_csv(f)
                        if len(df) > 30:
                            code = csv_file.replace('.csv', '').split('/')[-1]
                            col_mapping = {'时间': 'datetime', '开盘价': 'open', '收盘价': 'close',
                                          '最高价': 'high', '最低价': 'low', '成交量': 'volume'}
                            df = df.rename(columns={k: v for k, v in col_mapping.items() if k in df.columns})
                            df = df.sort_values('datetime').reset_index(drop=True)
                            all_data[code] = df
                except:
                    continue

        logger.info(f"加载 {len(all_data)} 只股票数据")

        # 获取所有时间点
        all_dates = set()
        for df in all_data.values():
            all_dates.update(df['datetime'].tolist())
        all_dates = sorted(all_dates)

        logger.info(f"交易周期: {len(all_dates)}")

        # 模拟交易
        for idx, date in enumerate(all_dates[30:], start=30):
            current_prices = {}

            for code, df in all_data.items():
                if idx >= len(df):
                    continue

                current_prices[code] = df.iloc[idx]['close']

                # 检查现有持仓的风险
                risk_signal = self.check_risk(code, current_prices[code], idx)
                if risk_signal:
                    self.execute_sell(code, current_prices[code], date, risk_signal)
                    continue

                # 计算特征和信号
                hist_data = df.iloc[:idx+1]
                features = self.calculate_features(hist_data)
                signal, proba = self.get_signal(features)

                # 执行交易
                if signal == 1 and code not in self.positions:
                    self.execute_buy(code, current_prices[code], date, idx)
                elif signal == -1 and code in self.positions:
                    self.execute_sell(code, current_prices[code], date, 'signal')

            # 记录每日权益
            equity = self.get_portfolio_value(current_prices)
            self.daily_equity.append({'date': date, 'equity': equity})

        # 强制平仓
        for code in list(self.positions.keys()):
            if code in current_prices:
                self.execute_sell(code, current_prices[code], all_dates[-1], 'end')

        return self.generate_report()

    def generate_report(self):
        """生成交易报告"""
        logger.info("\n" + "=" * 80)
        logger.info("模拟交易报告")
        logger.info("=" * 80)

        # 计算统计
        sell_trades = [t for t in self.trades_history if t['action'] == 'SELL']

        if not sell_trades:
            logger.info("无交易记录")
            return {}

        total_pnl = sum(t['pnl'] for t in sell_trades)
        total_return = (self.cash / self.initial_capital - 1) * 100
        wins = sum(1 for t in sell_trades if t['pnl'] > 0)
        win_rate = wins / len(sell_trades) * 100

        avg_win = np.mean([t['pnl_pct'] for t in sell_trades if t['pnl'] > 0]) if wins > 0 else 0
        losses = [t['pnl_pct'] for t in sell_trades if t['pnl'] <= 0]
        avg_loss = abs(np.mean(losses)) if losses else 1
        profit_factor = avg_win / avg_loss if avg_loss > 0 else float('inf')

        # 出场原因统计
        exit_reasons = {}
        for t in sell_trades:
            reason = t.get('reason', 'unknown')
            exit_reasons[reason] = exit_reasons.get(reason, 0) + 1

        report = {
            'initial_capital': self.initial_capital,
            'final_capital': self.cash,
            'total_return': total_return,
            'total_trades': len(sell_trades),
            'win_rate': win_rate,
            'profit_factor': profit_factor,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'exit_reasons': exit_reasons
        }

        print(f"\n初始资金: {self.initial_capital:,.0f}")
        print(f"最终资金: {self.cash:,.0f}")
        print(f"总收益率: {total_return:.2f}%")
        print(f"交易次数: {len(sell_trades)}")
        print(f"胜率: {win_rate:.2f}%")
        print(f"盈亏比: {profit_factor:.2f}")
        print(f"\n出场原因:")
        for reason, count in exit_reasons.items():
            print(f"  {reason}: {count} ({count/len(sell_trades)*100:.1f}%)")

        # 保存报告
        output_dir = Path('backtest_results')
        output_dir.mkdir(exist_ok=True)

        with open(output_dir / 'paper_trading_report.json', 'w') as f:
            json.dump(report, f, indent=2)

        # 保存交易记录
        trades_df = pd.DataFrame(self.trades_history)
        trades_df.to_csv(output_dir / 'paper_trading_trades.csv', index=False)

        # 保存权益曲线
        equity_df = pd.DataFrame(self.daily_equity)
        equity_df.to_csv(output_dir / 'paper_trading_equity.csv', index=False)

        logger.info(f"\n报告已保存到 {output_dir}/")

        return report


def main():
    """主函数"""
    logger.info("=" * 80)
    logger.info("实盘模拟交易系统")
    logger.info(f"时间: {datetime.now()}")
    logger.info("=" * 80)

    # 创建模拟交易系统
    system = PaperTradingSystem(initial_capital=100000)
    system.load_model()

    # 运行2024年模拟
    data_path = r"D:\BaiduNetdiskDownload\A股分时数据\A股_分时数据_沪深"
    report = system.run_simulation(data_path, year=2024)

    logger.info("=" * 80)
    logger.info("模拟交易完成")
    logger.info("=" * 80)


if __name__ == '__main__':
    main()
