"""
量化交易系统 - 高级风控模块
提供更复杂的风险管理功能

新增功能:
1. 动态风控参数调整 - 根据市场波动率自动调整
2. 多维度风险评估 - VaR、CVaR、夏普比率
3. 风险预算管理 - 基于风险预算的仓位分配
4. 压力测试 - 模拟极端市场情况
5. 风险归因分析 - 分析风险来源
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import logging
import config

# 配置日志
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format=config.LOG_FORMAT,
    datefmt=config.LOG_DATE_FORMAT
)
logger = logging.getLogger(__name__)


class DynamicRiskAdjuster:
    """
    动态风控参数调整器

    根据市场波动率、趋势强度等因素动态调整风控参数
    """

    def __init__(self, lookback_period: int = 20):
        """
        初始化动态风控调整器

        参数:
            lookback_period: 回看周期
        """
        self.lookback_period = lookback_period
        self.volatility_history = []
        self.trend_strength_history = []

    def calculate_volatility(self, prices: pd.Series) -> float:
        """
        计算历史波动率

        参数:
            prices: 价格序列

        返回:
            float: 年化波动率
        """
        if len(prices) < 2:
            return 0.0

        returns = prices.pct_change().dropna()
        volatility = returns.std() * np.sqrt(252)  # 年化
        return volatility

    def calculate_trend_strength(self, prices: pd.Series) -> float:
        """
        计算趋势强度 (ADX指标简化版)

        参数:
            prices: 价格序列

        返回:
            float: 趋势强度 (0-1)
        """
        if len(prices) < self.lookback_period:
            return 0.5

        # 计算移动平均线斜率
        ma = prices.rolling(window=self.lookback_period).mean()

        # 检查是否有足够的数据
        if len(ma.dropna()) < self.lookback_period:
            return 0.5

        # 获取有效的移动平均值
        ma_valid = ma.dropna()
        if len(ma_valid) < self.lookback_period:
            return 0.5

        slope = (ma_valid.iloc[-1] - ma_valid.iloc[-self.lookback_period]) / self.lookback_period

        # 检查slope是否为NaN
        if pd.isna(slope) or np.isnan(slope):
            return 0.5

        # 归一化到0-1
        normalized_slope = np.tanh(slope * 100)  # tanh将值压缩到-1到1
        trend_strength = (normalized_slope + 1) / 2  # 转换到0-1

        return trend_strength

    def adjust_stop_loss(self, base_stop_loss: float, volatility: float,
                        trend_strength: float) -> float:
        """
        动态调整止损比例

        参数:
            base_stop_loss: 基础止损比例
            volatility: 当前波动率
            trend_strength: 趋势强度

        返回:
            float: 调整后的止损比例
        """
        # 波动率越高，止损越宽
        volatility_factor = 1.0 + (volatility - 0.2) * 2  # 假设基准波动率20%
        volatility_factor = max(0.5, min(2.0, volatility_factor))  # 限制在0.5-2倍

        # 趋势越强，止损可以稍宽（给趋势更多空间）
        trend_factor = 1.0 + (trend_strength - 0.5) * 0.5
        trend_factor = max(0.8, min(1.3, trend_factor))

        adjusted_stop_loss = base_stop_loss * volatility_factor * trend_factor

        # 限制在合理范围
        adjusted_stop_loss = max(0.02, min(0.15, adjusted_stop_loss))

        logger.info(f"动态止损调整: {base_stop_loss:.2%} -> {adjusted_stop_loss:.2%} "
                   f"(波动率: {volatility:.2%}, 趋势: {trend_strength:.2f})")

        return adjusted_stop_loss

    def adjust_position_size(self, base_position: float, volatility: float,
                            account_drawdown: float) -> float:
        """
        动态调整仓位大小

        参数:
            base_position: 基础仓位比例
            volatility: 当前波动率
            account_drawdown: 账户回撤

        返回:
            float: 调整后的仓位比例
        """
        # 波动率越高，仓位越小
        volatility_factor = 1.0 - (volatility - 0.2) * 2
        volatility_factor = max(0.3, min(1.2, volatility_factor))

        # 回撤越大，仓位越小
        drawdown_factor = 1.0 - abs(account_drawdown) * 3
        drawdown_factor = max(0.2, min(1.0, drawdown_factor))

        adjusted_position = base_position * volatility_factor * drawdown_factor

        # 限制在合理范围
        adjusted_position = max(0.05, min(0.50, adjusted_position))

        logger.info(f"动态仓位调整: {base_position:.2%} -> {adjusted_position:.2%} "
                   f"(波动率: {volatility:.2%}, 回撤: {account_drawdown:.2%})")

        return adjusted_position


class RiskMetricsCalculator:
    """
    风险指标计算器

    计算VaR、CVaR、夏普比率等风险指标
    """

    def __init__(self, confidence_level: float = 0.95):
        """
        初始化风险指标计算器

        参数:
            confidence_level: 置信水平 (默认95%)
        """
        self.confidence_level = confidence_level

    def calculate_var(self, returns: pd.Series, method: str = 'historical') -> float:
        """
        计算VaR (Value at Risk)

        参数:
            returns: 收益率序列
            method: 计算方法 ('historical', 'parametric')

        返回:
            float: VaR值
        """
        if len(returns) == 0:
            return 0.0

        if method == 'historical':
            # 历史模拟法
            var = np.percentile(returns, (1 - self.confidence_level) * 100)
        elif method == 'parametric':
            # 参数法（假设正态分布）
            mean = returns.mean()
            std = returns.std()
            from scipy import stats
            var = mean + std * stats.norm.ppf(1 - self.confidence_level)
        else:
            raise ValueError(f"不支持的方法: {method}")

        return var

    def calculate_cvar(self, returns: pd.Series) -> float:
        """
        计算CVaR (Conditional Value at Risk) / ES (Expected Shortfall)

        参数:
            returns: 收益率序列

        返回:
            float: CVaR值
        """
        if len(returns) == 0:
            return 0.0

        var = self.calculate_var(returns, method='historical')
        # CVaR是超过VaR的损失的平均值
        cvar = returns[returns <= var].mean()

        return cvar

    def calculate_sharpe_ratio(self, returns: pd.Series, risk_free_rate: float = 0.03) -> float:
        """
        计算夏普比率

        参数:
            returns: 收益率序列
            risk_free_rate: 无风险利率 (年化)

        返回:
            float: 夏普比率
        """
        if len(returns) == 0 or returns.std() == 0:
            return 0.0

        # 年化收益率
        annual_return = returns.mean() * 252

        # 年化波动率
        annual_volatility = returns.std() * np.sqrt(252)

        # 夏普比率
        sharpe = (annual_return - risk_free_rate) / annual_volatility

        return sharpe

    def calculate_sortino_ratio(self, returns: pd.Series, risk_free_rate: float = 0.03) -> float:
        """
        计算索提诺比率 (只考虑下行波动)

        参数:
            returns: 收益率序列
            risk_free_rate: 无风险利率

        返回:
            float: 索提诺比率
        """
        if len(returns) == 0:
            return 0.0

        # 年化收益率
        annual_return = returns.mean() * 252

        # 下行波动率
        downside_returns = returns[returns < 0]
        if len(downside_returns) == 0:
            return float('inf')

        downside_volatility = downside_returns.std() * np.sqrt(252)

        if downside_volatility == 0:
            return float('inf')

        # 索提诺比率
        sortino = (annual_return - risk_free_rate) / downside_volatility

        return sortino

    def calculate_max_drawdown(self, equity_curve: pd.Series) -> Tuple[float, int]:
        """
        计算最大回撤

        参数:
            equity_curve: 权益曲线

        返回:
            tuple: (最大回撤, 回撤持续天数)
        """
        if len(equity_curve) == 0:
            return 0.0, 0

        # 计算累计最高点
        cummax = equity_curve.cummax()

        # 计算回撤
        drawdown = (equity_curve - cummax) / cummax

        # 最大回撤
        max_dd = drawdown.min()

        # 回撤持续天数
        dd_duration = 0
        current_duration = 0
        for dd in drawdown:
            if dd < 0:
                current_duration += 1
                dd_duration = max(dd_duration, current_duration)
            else:
                current_duration = 0

        return max_dd, dd_duration


class RiskBudgetManager:
    """风险预算管理器 - 基于风险预算分配仓位"""

    def __init__(self, total_risk_budget: float = 0.10):
        self.total_risk_budget = total_risk_budget
        self.allocated_risk = {}

    def allocate_position_size(self, account_value: float, symbol: str,
                              volatility: float, stop_loss_pct: float,
                              risk_allocation: float = 0.02) -> float:
        """基于风险预算分配仓位大小"""
        symbol_risk_budget = account_value * risk_allocation
        risk_factor = volatility + stop_loss_pct
        if risk_factor == 0:
            return 0.0

        position_value = symbol_risk_budget / risk_factor
        max_position_value = account_value * 0.40
        position_value = min(position_value, max_position_value)

        logger.info(f"{symbol} 风险预算分配: 建议仓位={position_value:.2f}")
        return position_value

    def allocate_risk(self, symbol: str, risk_amount: float) -> bool:
        """
        分配风险预算给指定标的

        参数:
            symbol: 标的代码
            risk_amount: 风险分配量

        返回:
            bool: 是否分配成功
        """
        # 检查是否超出总风险预算
        current_total = sum(self.allocated_risk.values())
        if current_total + risk_amount > self.total_risk_budget:
            logger.warning(f"风险预算不足: 当前={current_total:.2%}, 请求={risk_amount:.2%}, 总预算={self.total_risk_budget:.2%}")
            return False

        self.allocated_risk[symbol] = risk_amount
        logger.info(f"风险分配成功: {symbol} = {risk_amount:.2%}")
        return True

    def release_risk(self, symbol: str) -> None:
        """
        释放指定标的的风险预算

        参数:
            symbol: 标的代码
        """
        if symbol in self.allocated_risk:
            released_amount = self.allocated_risk.pop(symbol)
            logger.info(f"风险释放: {symbol} = {released_amount:.2%}")
        else:
            logger.warning(f"未找到标的 {symbol} 的风险分配")

    def check_risk_budget_available(self, symbol: str, risk_amount: float) -> bool:
        """
        检查是否有足够的风险预算

        参数:
            symbol: 标的代码
            risk_amount: 需要的风险量

        返回:
            bool: 是否有足够预算
        """
        current_total = sum(self.allocated_risk.values())
        available = self.total_risk_budget - current_total

        if risk_amount <= available:
            return True
        else:
            logger.info(f"风险预算不足: 可用={available:.2%}, 需要={risk_amount:.2%}")
            return False

    def get_available_risk_budget(self) -> float:
        """
        获取可用的风险预算

        返回:
            float: 可用风险预算
        """
        current_total = sum(self.allocated_risk.values())
        return self.total_risk_budget - current_total


class StressTester:
    """压力测试器 - 模拟极端市场情况"""

    def __init__(self):
        self.scenarios = {
            '2008金融危机': {'price_change': -0.40, 'volatility_multiplier': 3.0},
            '2015股灾': {'price_change': -0.45, 'volatility_multiplier': 4.0},
            '2020疫情': {'price_change': -0.30, 'volatility_multiplier': 2.5},
            '闪崩': {'price_change': -0.10, 'volatility_multiplier': 5.0},
        }

    def run_stress_test(self, portfolio_value: float, positions: Dict[str, float],
                       scenario_name: str) -> Dict:
        """运行压力测试"""
        if scenario_name not in self.scenarios:
            raise ValueError(f"未知场景: {scenario_name}")

        scenario = self.scenarios[scenario_name]
        total_loss = sum(v * abs(scenario['price_change']) for v in positions.values())
        stressed_value = portfolio_value - total_loss
        loss_pct = -total_loss / portfolio_value if portfolio_value > 0 else 0  # 损失应为负数

        logger.info(f"压力测试 [{scenario_name}]: 损失={loss_pct:.2%}")

        return {
            'scenario': scenario_name,
            'original_value': portfolio_value,
            'stressed_value': stressed_value,
            'loss_pct': loss_pct,
        }


# ==================== 测试代码 ====================
if __name__ == '__main__':
    import sys
    import io

    if sys.platform == 'win32':
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

    print("=" * 60)
    print("高级风控模块测试")
    print("=" * 60)

    # 测试1: 动态风控调整
    print("\n[测试1] 动态风控参数调整")
    adjuster = DynamicRiskAdjuster()

    prices = pd.Series([100, 102, 101, 103, 105, 104, 106, 108, 107, 110])
    volatility = adjuster.calculate_volatility(prices)
    trend_strength = adjuster.calculate_trend_strength(prices)

    print(f"  波动率: {volatility:.2%}")
    print(f"  趋势强度: {trend_strength:.2f}")

    adjusted_stop = adjuster.adjust_stop_loss(0.05, volatility, trend_strength)
    print(f"  调整后止损: {adjusted_stop:.2%}")

    adjusted_position = adjuster.adjust_position_size(0.30, volatility, 0.05)
    print(f"  调整后仓位: {adjusted_position:.2%}")

    # 测试2: 风险指标计算
    print("\n[测试2] 风险指标计算")
    calculator = RiskMetricsCalculator()

    returns = pd.Series(np.random.randn(100) * 0.02)
    var = calculator.calculate_var(returns)
    cvar = calculator.calculate_cvar(returns)
    sharpe = calculator.calculate_sharpe_ratio(returns)

    print(f"  VaR (95%): {var:.2%}")
    print(f"  CVaR: {cvar:.2%}")
    print(f"  夏普比率: {sharpe:.2f}")

    # 测试3: 风险预算管理
    print("\n[测试3] 风险预算管理")
    risk_manager = RiskBudgetManager(total_risk_budget=0.10)

    position_size = risk_manager.allocate_position_size(
        account_value=100000,
        symbol='510300',
        volatility=0.20,
        stop_loss_pct=0.05,
        risk_allocation=0.02
    )
    print(f"  建议仓位: {position_size:.2f} ({position_size/100000:.2%})")

    # 测试4: 压力测试
    print("\n[测试4] 压力测试")
    stress_tester = StressTester()

    portfolio_value = 100000
    positions = {'510300': 30000, '510050': 20000}

    result = stress_tester.run_stress_test(portfolio_value, positions, '2020疫情')
    print(f"  场景: {result['scenario']}")
    print(f"  原始价值: {result['original_value']:.2f}")
    print(f"  压力后价值: {result['stressed_value']:.2f}")
    print(f"  损失: {result['loss_pct']:.2%}")

    print("\n✓ 高级风控模块测试完成")
