"""
量化交易系统 - 策略模块
提供 StrategyEngine 基类和 StrategyFactory 工厂类
"""

import pandas as pd
import numpy as np
from config import Config
from utils import logger


class StrategyEngine:
    """策略引擎基类"""

    def __init__(self, name: str = "base"):
        self.name = name
        self.params = Config.STRATEGY_PARAMS.copy()
        self.signals = []
        logger.info(f"策略引擎初始化: {name}")

    def generate_signals(self, data: pd.DataFrame) -> pd.DataFrame:
        """生成交易信号（子类重写）"""
        raise NotImplementedError

    def calculate_position_size(self, price: float) -> tuple:
        """计算仓位大小，返回 (股数, 金额)"""
        max_amount = Config.INITIAL_CAPITAL * Config.RISK_CONTROL['max_position_per_trade']
        shares = int(max_amount / price / Config.MIN_TRADE_UNIT) * Config.MIN_TRADE_UNIT
        amount = shares * price
        return shares, amount


class MovingAverageCrossStrategy(StrategyEngine):
    """均线交叉策略"""

    def __init__(self):
        super().__init__("moving_average")

    def generate_signals(self, data: pd.DataFrame) -> pd.DataFrame:
        df = data.copy()
        fast = self.params.get('fast_period', 10)
        slow = self.params.get('slow_period', 15)
        vol_ratio = self.params.get('volume_ratio', 1.2)

        if 'ma_fast' not in df.columns:
            df['ma_fast'] = df['close'].rolling(fast).mean()
        if 'ma_slow' not in df.columns:
            df['ma_slow'] = df['close'].rolling(slow).mean()
        if 'volume_ma' not in df.columns and 'volume' in df.columns:
            df['volume_ma'] = df['volume'].rolling(5).mean()

        df['signal'] = 0
        for i in range(1, len(df)):
            prev_fast = df['ma_fast'].iloc[i - 1]
            prev_slow = df['ma_slow'].iloc[i - 1]
            curr_fast = df['ma_fast'].iloc[i]
            curr_slow = df['ma_slow'].iloc[i]

            if pd.isna(curr_fast) or pd.isna(curr_slow):
                continue

            # 金叉买入
            if prev_fast <= prev_slow and curr_fast > curr_slow:
                vol = df['volume'].iloc[i] if 'volume' in df.columns else 0
                vol_ma = df['volume_ma'].iloc[i] if 'volume_ma' in df.columns else 0
                if vol_ma == 0 or vol > vol_ma * vol_ratio:
                    df.iloc[i, df.columns.get_loc('signal')] = 1

            # 死叉卖出
            elif prev_fast >= prev_slow and curr_fast < curr_slow:
                df.iloc[i, df.columns.get_loc('signal')] = -1

        return df


class StrategyFactory:
    """策略工厂"""

    _strategies = {
        'moving_average': MovingAverageCrossStrategy,
    }

    @classmethod
    def create_strategy(cls, name: str) -> StrategyEngine:
        strategy_cls = cls._strategies.get(name)
        if strategy_cls is None:
            logger.warning(f"未知策略 '{name}'，使用默认均线交叉策略")
            strategy_cls = MovingAverageCrossStrategy
        return strategy_cls()
