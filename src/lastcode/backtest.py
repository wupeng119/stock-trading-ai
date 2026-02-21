"""
量化交易系统 - 回测引擎模块
提供 BacktestEngine 类，支持策略回测和绩效评估
"""

import pandas as pd
import numpy as np
from datetime import datetime
from config import Config
from utils import logger


class BacktestEngine:
    """回测引擎"""

    def __init__(self):
        self.initial_capital = Config.INITIAL_CAPITAL
        self.commission_rate = Config.COMMISSION_RATE
        self.slippage_rate = Config.SLIPPAGE_RATE
        self.performance_stats = {}
        logger.info("回测引擎初始化完成")

    def run_backtest(self, data: pd.DataFrame, plot_results: bool = False) -> dict:
        """运行回测"""
        logger.info(f"开始回测，数据量: {len(data)} 条")
        cash = self.initial_capital
        position = 0
        avg_price = 0.0
        trades = []
        equity_curve = []

        from strategy import MovingAverageCrossStrategy
        strategy = MovingAverageCrossStrategy()
        df = strategy.generate_signals(data)

        for i in range(len(df)):
            row = df.iloc[i]
            price = row['close']
            signal = row.get('signal', 0)

            # 买入
            if signal == 1 and position == 0:
                shares = int(cash * Config.RISK_CONTROL['max_position_per_trade']
                             / price / Config.MIN_TRADE_UNIT) * Config.MIN_TRADE_UNIT
                if shares > 0:
                    cost = shares * price * (1 + self.commission_rate + self.slippage_rate)
                    if cost <= cash:
                        cash -= cost
                        position = shares
                        avg_price = price
                        trades.append({'date': df.index[i], 'action': 'buy',
                                       'price': price, 'shares': shares})

            # 卖出
            elif signal == -1 and position > 0:
                proceeds = position * price * (1 - self.commission_rate - self.slippage_rate)
                cash += proceeds
                trades.append({'date': df.index[i], 'action': 'sell',
                               'price': price, 'shares': position,
                               'profit': (price - avg_price) / avg_price})
                position = 0
                avg_price = 0.0

            # 止损止盈检查
            elif position > 0:
                pnl_pct = (price - avg_price) / avg_price
                if pnl_pct <= -Config.STRATEGY_PARAMS.get('stop_loss', 0.03):
                    proceeds = position * price * (1 - self.commission_rate)
                    cash += proceeds
                    trades.append({'date': df.index[i], 'action': 'stop_loss',
                                   'price': price, 'shares': position, 'profit': pnl_pct})
                    position = 0
                    avg_price = 0.0
                elif pnl_pct >= Config.STRATEGY_PARAMS.get('stop_profit', 0.10):
                    proceeds = position * price * (1 - self.commission_rate)
                    cash += proceeds
                    trades.append({'date': df.index[i], 'action': 'take_profit',
                                   'price': price, 'shares': position, 'profit': pnl_pct})
                    position = 0
                    avg_price = 0.0

            total = cash + position * price
            equity_curve.append({'date': df.index[i], 'equity': total})

        # 计算绩效
        final_equity = cash + position * df['close'].iloc[-1] if len(df) > 0 else cash
        total_return = (final_equity - self.initial_capital) / self.initial_capital * 100
        eq = pd.DataFrame(equity_curve)
        max_dd = 0.0
        if not eq.empty:
            peak = eq['equity'].cummax()
            dd = (eq['equity'] - peak) / peak * 100
            max_dd = dd.min()

        n_days = len(df) if len(df) > 0 else 1
        annual_return = total_return * 252 / n_days
        win_trades = [t for t in trades if t.get('profit', 0) > 0]
        sell_trades = [t for t in trades if t['action'] != 'buy']
        win_rate = len(win_trades) / len(sell_trades) * 100 if sell_trades else 0
        sharpe = annual_return / (abs(max_dd) + 1e-6)

        self.performance_stats = {
            '最终资金': final_equity,
            '总收益率': total_return,
            '年化收益率': annual_return,
            '最大回撤': max_dd,
            '夏普比率': sharpe,
            '胜率': win_rate,
            '总交易次数': len(trades),
        }

        logger.info(f"回测完成: 总收益率={total_return:.2f}%, 最大回撤={max_dd:.2f}%")
        return {'performance': self.performance_stats, 'trades': trades,
                'equity_curve': equity_curve}
