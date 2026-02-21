"""
Day 11-12: 回测系统
基于训练好的LSTM+Transformer模型进行历史数据回测
"""

import sys
sys.path.append('C:\\Users\\55155\\quant_trading_pdf')

import torch
import torch.nn as nn
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import logging
import json

from src.models.lstm_transformer import LSTMTransformerModel, LSTMTransformerConfig
from src.training.dataset import TimeSeriesDataset

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class BacktestEngine:
    """回测引擎"""

    def __init__(self,
                 model_path: str,
                 initial_capital: float = 100000.0,
                 commission_rate: float = 0.0003,
                 slippage: float = 0.0001):
        """
        初始化回测引擎

        参数:
            model_path: 模型文件路径
            initial_capital: 初始资金
            commission_rate: 手续费率
            slippage: 滑点
        """
        self.model_path = Path(model_path)
        self.initial_capital = initial_capital
        self.commission_rate = commission_rate
        self.slippage = slippage

        # 加载模型
        self.model = None
        self.scaler = None
        self.device = 'cuda' if torch.cuda.is_available() else 'cpu'

        # 回测状态
        self.cash = initial_capital
        self.position = 0  # 持仓数量
        self.position_price = 0.0  # 持仓成本

        # 回测记录
        self.trades = []  # 交易记录
        self.daily_returns = []  # 每日收益
        self.equity_curve = []  # 资金曲线

        logger.info(f"回测引擎初始化完成")
        logger.info(f"初始资金: {initial_capital:,.2f}")
        logger.info(f"手续费率: {commission_rate*100:.3f}%")
        logger.info(f"滑点: {slippage*100:.3f}%")

    def load_model(self, config: Optional[LSTMTransformerConfig] = None):
        """加载训练好的模型"""
        logger.info("=" * 80)
        logger.info("加载模型")
        logger.info("=" * 80)

        if not self.model_path.exists():
            raise FileNotFoundError(f"模型文件不存在: {self.model_path}")

        # 加载检查点
        checkpoint = torch.load(self.model_path, map_location=self.device, weights_only=True)

        # 创建模型
        if config is None:
            # 从检查点推断配置
            config = LSTMTransformerConfig(
                input_dim=8,  # 根据实际特征数调整
                d_model=256,
                num_heads=8,
                num_layers=4,
                lstm_hidden_dim=128,
                lstm_num_layers=2,
                dropout=0.1,
                output_dim=1
            )

        self.model = LSTMTransformerModel(config).to(self.device)
        self.model.load_state_dict(checkpoint['model_state_dict'])
        self.model.eval()

        logger.info(f"✓ 模型加载成功")
        logger.info(f"  Epoch: {checkpoint.get('epoch', 'N/A')}")
        logger.info(f"  验证损失: {checkpoint.get('val_loss', 'N/A'):.4f}")
        logger.info(f"  验证准确率: {checkpoint.get('val_acc', 'N/A'):.4f}")

        return True

    def prepare_data(self, data: pd.DataFrame, seq_len: int = 60) -> Tuple[np.ndarray, np.ndarray, pd.DatetimeIndex]:
        """
        准备回测数据

        参数:
            data: 原始数据
            seq_len: 序列长度

        返回:
            (特征数据, 目标数据, 日期索引)
        """
        logger.info("=" * 80)
        logger.info("准备回测数据")
        logger.info("=" * 80)

        # 排除非特征列
        exclude_cols = ['code', 'name', 'date', 'datetime', 'time', 'timestamp']
        feature_cols = [col for col in data.columns
                       if col not in exclude_cols and
                       data[col].dtype in [np.float64, np.float32, np.int64, np.int32]]

        features = data[feature_cols].values
        dates = data.index if isinstance(data.index, pd.DatetimeIndex) else data['date']

        # 创建目标（下一期收益率）
        if 'close' in data.columns:
            targets = data['close'].pct_change().shift(-1).values
        else:
            targets = np.zeros(len(data))

        logger.info(f"✓ 数据准备完成")
        logger.info(f"  总样本数: {len(data)}")
        logger.info(f"  特征数: {len(feature_cols)}")
        logger.info(f"  序列长度: {seq_len}")

        return features, targets, dates

    def generate_signals(self, data: pd.DataFrame, seq_len: int = 60) -> pd.Series:
        """
        生成交易信号

        参数:
            data: 市场数据
            seq_len: 序列长度

        返回:
            交易信号序列 (1: 买入, -1: 卖出, 0: 持有)
        """
        logger.info("=" * 80)
        logger.info("生成交易信号")
        logger.info("=" * 80)

        features, targets, dates = self.prepare_data(data, seq_len)

        # 创建数据集
        from sklearn.preprocessing import StandardScaler
        scaler = StandardScaler()
        features_scaled = scaler.fit_transform(features)

        # 生成序列
        signals = np.zeros(len(data))
        predictions = np.zeros(len(data))

        with torch.no_grad():
            for i in range(seq_len, len(data)):
                # 获取序列
                seq = features_scaled[i-seq_len:i]

                # 转换为tensor
                X = torch.FloatTensor(seq).unsqueeze(0).to(self.device)

                # 预测
                pred = self.model(X).item()
                predictions[i] = pred

                # 生成信号
                if pred > 0.01:  # 预测上涨超过1%
                    signals[i] = 1  # 买入信号
                elif pred < -0.01:  # 预测下跌超过1%
                    signals[i] = -1  # 卖出信号
                else:
                    signals[i] = 0  # 持有

        logger.info(f"✓ 信号生成完成")
        logger.info(f"  买入信号: {(signals == 1).sum()}")
        logger.info(f"  卖出信号: {(signals == -1).sum()}")
        logger.info(f"  持有信号: {(signals == 0).sum()}")

        return pd.Series(signals, index=dates), pd.Series(predictions, index=dates)

    def execute_backtest(self, data: pd.DataFrame, signals: pd.Series) -> Dict:
        """
        执行回测

        参数:
            data: 市场数据
            signals: 交易信号

        返回:
            回测结果
        """
        logger.info("=" * 80)
        logger.info("执行回测")
        logger.info("=" * 80)

        # 重置状态
        self.cash = self.initial_capital
        self.position = 0
        self.position_price = 0.0
        self.trades = []
        self.equity_curve = []

        # 遍历每一天
        for i, (date, signal) in enumerate(signals.items()):
            if i >= len(data):
                break

            price = data.iloc[i]['close']

            # 计算当前权益
            equity = self.cash + self.position * price
            self.equity_curve.append({
                'date': date,
                'equity': equity,
                'cash': self.cash,
                'position': self.position,
                'price': price
            })

            # 执行交易
            if signal == 1 and self.position == 0:  # 买入
                # 计算可买数量（考虑手续费）
                available_cash = self.cash * 0.95  # 保留5%现金
                shares = int(available_cash / (price * (1 + self.commission_rate + self.slippage)))

                if shares > 0:
                    cost = shares * price * (1 + self.commission_rate + self.slippage)
                    self.cash -= cost
                    self.position = shares
                    self.position_price = price

                    self.trades.append({
                        'date': date,
                        'action': 'BUY',
                        'price': price,
                        'shares': shares,
                        'cost': cost,
                        'cash': self.cash
                    })

                    logger.info(f"买入: {date.strftime('%Y-%m-%d')}, 价格: {price:.2f}, 数量: {shares}, 成本: {cost:.2f}")

            elif signal == -1 and self.position > 0:  # 卖出
                revenue = self.position * price * (1 - self.commission_rate - self.slippage)
                profit = revenue - self.position * self.position_price

                self.cash += revenue

                self.trades.append({
                    'date': date,
                    'action': 'SELL',
                    'price': price,
                    'shares': self.position,
                    'revenue': revenue,
                    'profit': profit,
                    'cash': self.cash
                })

                logger.info(f"卖出: {date.strftime('%Y-%m-%d')}, 价格: {price:.2f}, 数量: {self.position}, 收益: {revenue:.2f}, 利润: {profit:.2f}")

                self.position = 0
                self.position_price = 0.0

        # 计算最终权益
        final_price = data.iloc[-1]['close']
        final_equity = self.cash + self.position * final_price

        logger.info("=" * 80)
        logger.info("回测完成")
        logger.info("=" * 80)
        logger.info(f"初始资金: {self.initial_capital:,.2f}")
        logger.info(f"最终权益: {final_equity:,.2f}")
        logger.info(f"总收益: {final_equity - self.initial_capital:,.2f}")
        logger.info(f"收益率: {(final_equity / self.initial_capital - 1) * 100:.2f}%")
        logger.info(f"交易次数: {len(self.trades)}")

        return {
            'initial_capital': self.initial_capital,
            'final_equity': final_equity,
            'total_return': final_equity - self.initial_capital,
            'return_rate': (final_equity / self.initial_capital - 1) * 100,
            'num_trades': len(self.trades),
            'trades': self.trades,
            'equity_curve': self.equity_curve
        }

    def calculate_metrics(self, results: Dict) -> Dict:
        """
        计算回测指标

        参数:
            results: 回测结果

        返回:
            性能指标
        """
        logger.info("=" * 80)
        logger.info("计算性能指标")
        logger.info("=" * 80)

        equity_curve = pd.DataFrame(results['equity_curve'])
        equity_curve['returns'] = equity_curve['equity'].pct_change()

        # 基本指标
        total_return = results['return_rate']
        num_trades = results['num_trades']

        # 计算夏普比率
        returns = equity_curve['returns'].dropna()
        sharpe_ratio = returns.mean() / returns.std() * np.sqrt(252) if returns.std() > 0 else 0

        # 计算最大回撤
        equity = equity_curve['equity']
        cummax = equity.cummax()
        drawdown = (equity - cummax) / cummax
        max_drawdown = drawdown.min() * 100

        # 胜率
        trades = results['trades']
        profitable_trades = sum(1 for t in trades if t.get('profit', 0) > 0)
        win_rate = profitable_trades / len(trades) * 100 if len(trades) > 0 else 0

        metrics = {
            'total_return': total_return,
            'sharpe_ratio': sharpe_ratio,
            'max_drawdown': max_drawdown,
            'num_trades': num_trades,
            'win_rate': win_rate,
            'avg_return_per_trade': total_return / num_trades if num_trades > 0 else 0
        }

        logger.info(f"总收益率: {total_return:.2f}%")
        logger.info(f"夏普比率: {sharpe_ratio:.2f}")
        logger.info(f"最大回撤: {max_drawdown:.2f}%")
        logger.info(f"交易次数: {num_trades}")
        logger.info(f"胜率: {win_rate:.2f}%")

        return metrics

    def save_results(self, results: Dict, metrics: Dict, output_dir: str = 'backtest_results'):
        """保存回测结果"""
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

        # 保存交易记录
        trades_df = pd.DataFrame(results['trades'])
        trades_file = output_path / f'trades_{timestamp}.csv'
        trades_df.to_csv(trades_file, index=False)

        # 保存资金曲线
        equity_df = pd.DataFrame(results['equity_curve'])
        equity_file = output_path / f'equity_curve_{timestamp}.csv'
        equity_df.to_csv(equity_file, index=False)

        # 保存指标
        metrics_file = output_path / f'metrics_{timestamp}.json'
        with open(metrics_file, 'w') as f:
            json.dump(metrics, f, indent=4)

        logger.info(f"✓ 结果已保存到: {output_path}")

        return output_path


def run_backtest(model_path: str, data_path: str, output_dir: str = 'backtest_results'):
    """
    运行回测

    参数:
        model_path: 模型文件路径
        data_path: 数据文件路径
        output_dir: 输出目录
    """
    logger.info("=" * 80)
    logger.info("🚀 开始回测")
    logger.info("=" * 80)
    logger.info(f"模型: {model_path}")
    logger.info(f"数据: {data_path}")
    logger.info("=" * 80)

    # 创建回测引擎
    engine = BacktestEngine(
        model_path=model_path,
        initial_capital=100000.0,
        commission_rate=0.0003,
        slippage=0.0001
    )

    # 加载模型
    engine.load_model()

    # 加载数据
    logger.info("加载回测数据...")
    data = pd.read_parquet(data_path)

    # 重命名列
    column_mapping = {
        '时间': 'date',
        '代码': 'code',
        '名称': 'name',
        '开盘价': 'open',
        '收盘价': 'close',
        '最高价': 'high',
        '最低价': 'low',
        '成交量': 'volume',
        '成交额': 'amount'
    }
    data = data.rename(columns={k: v for k, v in column_mapping.items() if k in data.columns})

    if 'date' in data.columns:
        data['date'] = pd.to_datetime(data['date'])
        data = data.set_index('date')

    logger.info(f"✓ 数据加载完成: {len(data)}条记录")

    # 生成信号
    signals, predictions = engine.generate_signals(data)

    # 执行回测
    results = engine.execute_backtest(data, signals)

    # 计算指标
    metrics = engine.calculate_metrics(results)

    # 保存结果
    output_path = engine.save_results(results, metrics, output_dir)

    logger.info("=" * 80)
    logger.info("✅ 回测完成")
    logger.info("=" * 80)

    return results, metrics, output_path


if __name__ == '__main__':
    # 示例用法
    model_path = 'checkpoints/best_model.pth'
    data_path = 'C:/Users/55155/quant_trading_pdf/data/fast_cache/60分钟_2023_2024.parquet'

    results, metrics, output_path = run_backtest(model_path, data_path)

    print("\n" + "=" * 80)
    print("回测结果摘要")
    print("=" * 80)
    print(f"总收益率: {metrics['total_return']:.2f}%")
    print(f"夏普比率: {metrics['sharpe_ratio']:.2f}")
    print(f"最大回撤: {metrics['max_drawdown']:.2f}%")
    print(f"交易次数: {metrics['num_trades']}")
    print(f"胜率: {metrics['win_rate']:.2f}%")
    print(f"结果保存在: {output_path}")
