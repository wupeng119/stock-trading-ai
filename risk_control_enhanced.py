"""
量化交易系统 - 增强版风控管理器
整合基础风控和高级风控功能，提供完整的风险管理解决方案

主要功能：
1. 基础风控：事前/事中/事后检查
2. 动态调整：根据市场状态自动调整参数
3. 风险指标：VaR、CVaR、夏普比率等
4. 风险预算：基于风险的科学仓位分配
5. 压力测试：多场景风险评估
6. 流动性管理：市场冲击成本控制
7. 风险归因：识别风险来源
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import logging
import os
import config

# 导入基础模块
from risk_control import RiskController
from risk_control_advanced import (
    DynamicRiskAdjuster,
    RiskMetricsCalculator,
    RiskBudgetManager,
    StressTester
)

# 配置日志
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format=config.LOG_FORMAT,
    datefmt=config.LOG_DATE_FORMAT
)
logger = logging.getLogger(__name__)


class LiquidityRiskManager:
    """流动性风险管理器"""

    def __init__(self):
        self.max_volume_ratio = 0.10  # 最大成交量占比
        self.warning_volume_ratio = 0.05  # 警告成交量占比

    def calculate_market_impact(self, order_size: float, daily_volume: float,
                               bid_ask_spread: float = 0.001) -> Dict:
        """
        计算市场冲击成本

        参数:
            order_size: 订单数量
            daily_volume: 日成交量
            bid_ask_spread: 买卖价差（默认0.1%）

        返回:
            dict: 冲击成本详情
        """
        if daily_volume == 0:
            return {
                'total_impact': 0.0,
                'temporary': 0.0,
                'permanent': 0.0,
                'volume_ratio': 0.0,
                'warning': '成交量数据异常'
            }

        # 成交量占比
        volume_ratio = order_size / daily_volume

        # 临时冲击（立即影响，使用平方根模型）
        temporary_impact = bid_ask_spread * 0.5 * (volume_ratio ** 0.6)

        # 永久冲击（持续影响）
        permanent_impact = 0.1 * (volume_ratio ** 0.5)

        # 总冲击
        total_impact = temporary_impact + permanent_impact

        return {
            'total_impact': total_impact,
            'temporary': temporary_impact,
            'permanent': permanent_impact,
            'volume_ratio': volume_ratio,
            'warning': self._get_liquidity_warning(volume_ratio)
        }

    def check_liquidity_risk(self, order_size: float, daily_volume: float) -> Tuple[bool, str]:
        """
        检查流动性风险

        参数:
            order_size: 订单数量
            daily_volume: 日成交量

        返回:
            tuple: (是否通过, 原因)
        """
        if daily_volume == 0:
            return False, "成交量数据异常，无法评估流动性风险"

        volume_ratio = order_size / daily_volume

        if volume_ratio > self.max_volume_ratio:
            return False, f"流动性风险过高: 订单量占比{volume_ratio*100:.2f}% > {self.max_volume_ratio*100}%"
        elif volume_ratio > self.warning_volume_ratio:
            logger.warning(f"流动性风险警告: 订单量占比{volume_ratio*100:.2f}%较高")
            return True, f"流动性风险警告: 订单量占比{volume_ratio*100:.2f}%"
        else:
            return True, "流动性风险正常"

    def _get_liquidity_warning(self, volume_ratio: float) -> str:
        """获取流动性警告信息"""
        if volume_ratio > self.max_volume_ratio:
            return "严重: 流动性风险过高"
        elif volume_ratio > self.warning_volume_ratio:
            return "警告: 流动性风险较高"
        else:
            return "正常"


class RiskAttributionAnalyzer:
    """风险归因分析器"""

    def __init__(self):
        self.market_beta = 1.0  # 市场贝塔系数

    def decompose_portfolio_risk(self, positions: Dict[str, Dict],
                                market_volatility: float = 0.20) -> Dict:
        """
        分解组合风险

        参数:
            positions: 持仓信息 {symbol: {'value': xxx, 'volatility': xxx}}
            market_volatility: 市场波动率

        返回:
            dict: 风险分解结果
        """
        if not positions:
            return {
                'total_risk': 0.0,
                'market_risk': 0.0,
                'specific_risk': 0.0,
                'market_risk_pct': 0.0,
                'specific_risk_pct': 0.0
            }

        # 计算总持仓价值
        total_value = sum(p['value'] for p in positions.values())

        # 计算加权波动率
        weighted_volatility = 0.0
        for symbol, pos in positions.items():
            weight = pos['value'] / total_value
            volatility = pos.get('volatility', market_volatility)
            weighted_volatility += weight * volatility

        # 市场风险（系统性风险）
        # 假设市场风险占总风险的60-70%
        market_risk = weighted_volatility * 0.65 * self.market_beta

        # 个股风险（非系统性风险）
        # 剩余部分为个股特有风险
        specific_risk = weighted_volatility * 0.35

        # 总风险（简化计算）
        total_risk = np.sqrt(market_risk**2 + specific_risk**2)

        return {
            'total_risk': total_risk,
            'market_risk': market_risk,
            'specific_risk': specific_risk,
            'market_risk_pct': market_risk / total_risk if total_risk > 0 else 0,
            'specific_risk_pct': specific_risk / total_risk if total_risk > 0 else 0,
            'weighted_volatility': weighted_volatility
        }


class EnhancedRiskController(RiskController):
    """
    增强版风控管理器

    整合基础风控和高级风控功能
    """

    def __init__(self, initial_cash=None):
        """初始化增强版风控管理器"""
        super().__init__(initial_cash)

        # 初始化高级模块
        self.adjuster = DynamicRiskAdjuster(lookback_period=20)
        self.calculator = RiskMetricsCalculator(confidence_level=0.95)
        self.risk_manager = RiskBudgetManager(total_risk_budget=0.10)
        self.stress_tester = StressTester()
        self.liquidity_manager = LiquidityRiskManager()
        self.attribution_analyzer = RiskAttributionAnalyzer()

        # 增强配置
        self.enable_dynamic_adjustment = True  # 启用动态调整
        self.enable_risk_budget = True  # 启用风险预算
        self.enable_liquidity_check = True  # 启用流动性检查

        # 历史数据缓存
        self.price_history = {}  # {symbol: pd.Series}
        self.return_history = {}  # {symbol: pd.Series}

        logger.info("增强版风控管理器初始化完成")

    def check_pre_trade_enhanced(self, broker, data, order_type='buy',
                                size=None, symbol=None) -> Tuple[bool, str, Dict]:
        """
        增强版事前风控检查

        参数:
            broker: 经纪商对象
            data: 数据对象
            order_type: 订单类型
            size: 交易数量
            symbol: 标的代码

        返回:
            tuple: (是否通过, 原因, 详细信息)
        """
        details = {}

        # 1. 基础风控检查
        passed, reason = self.check_pre_trade(broker, data, order_type, size)
        if not passed:
            return False, reason, details

        # 2. 动态参数调整
        if self.enable_dynamic_adjustment and len(data) >= 20:
            try:
                # 计算市场指标
                prices = pd.Series([data.close[-i] for i in range(min(20, len(data)), 0, -1)])
                volatility = self.adjuster.calculate_volatility(prices)
                trend_strength = self.adjuster.calculate_trend_strength(prices)

                # 调整止损
                base_stop_loss = config.STOP_LOSS_PCT if hasattr(config, 'STOP_LOSS_PCT') else 0.05
                adjusted_stop_loss = self.adjust_stop_loss_safe(
                    base_stop_loss, volatility, trend_strength
                )

                # 调整仓位
                base_position = config.MAX_SINGLE_POSITION
                account_drawdown = self.total_drawdown
                adjusted_position = self.adjuster.adjust_position_size(
                    base_position, volatility, account_drawdown
                )

                details['dynamic_adjustment'] = {
                    'volatility': volatility,
                    'trend_strength': trend_strength,
                    'adjusted_stop_loss': adjusted_stop_loss,
                    'adjusted_position': adjusted_position
                }

                logger.info(f"动态调整: 止损={adjusted_stop_loss:.2%}, 仓位={adjusted_position:.2%}")

            except Exception as e:
                logger.warning(f"动态调整失败: {e}")

        # 3. 风险预算检查
        if self.enable_risk_budget and order_type == 'buy':
            try:
                account_value = broker.getvalue()
                current_price = data.close[0]

                # 计算波动率
                if len(data) >= 20:
                    prices = pd.Series([data.close[-i] for i in range(min(20, len(data)), 0, -1)])
                    volatility = self.adjuster.calculate_volatility(prices)
                else:
                    volatility = 0.20  # 默认20%

                # 计算建议仓位
                stop_loss_pct = details.get('dynamic_adjustment', {}).get('adjusted_stop_loss', 0.05)
                suggested_position = self.risk_manager.allocate_position_size(
                    account_value=account_value,
                    symbol=symbol or 'UNKNOWN',
                    volatility=volatility,
                    stop_loss_pct=stop_loss_pct,
                    risk_allocation=0.02  # 单标的风险预算2%
                )

                # 检查是否超过建议仓位
                order_value = size * current_price
                if order_value > suggested_position * 1.5:  # 允许50%偏差
                    logger.warning(f"订单金额{order_value:.2f}超过建议仓位{suggested_position:.2f}")

                details['risk_budget'] = {
                    'suggested_position': suggested_position,
                    'order_value': order_value,
                    'volatility': volatility
                }

            except Exception as e:
                logger.warning(f"风险预算检查失败: {e}")

        # 4. 流动性风险检查
        if self.enable_liquidity_check and order_type == 'buy':
            try:
                daily_volume = data.volume[0]
                passed_liquidity, liquidity_reason = self.liquidity_manager.check_liquidity_risk(
                    size, daily_volume
                )

                if not passed_liquidity:
                    return False, liquidity_reason, details

                # 计算市场冲击
                impact = self.liquidity_manager.calculate_market_impact(
                    size, daily_volume
                )

                details['liquidity'] = impact
                logger.info(f"流动性检查: {liquidity_reason}, 冲击成本={impact['total_impact']:.4f}")

            except Exception as e:
                logger.warning(f"流动性检查失败: {e}")

        # 5. 极端情况检查
        extreme_check = self.check_extreme_situation(data)
        if extreme_check['is_extreme']:
            logger.warning(f"极端情况: {extreme_check['reason']}")
            details['extreme_situation'] = extreme_check
            # 不阻止交易，但记录警告

        return True, "通过增强风控检查", details

    def adjust_stop_loss_safe(self, base_stop_loss: float, volatility: float,
                              trend_strength: float) -> float:
        """
        安全的动态止损调整（优化版）

        参数:
            base_stop_loss: 基础止损比例
            volatility: 当前波动率
            trend_strength: 趋势强度

        返回:
            float: 调整后的止损比例
        """
        # 1. 波动率调整（降低影响，从2倍降至1倍）
        volatility_factor = 1.0 + (volatility - 0.2) * 1.0
        volatility_factor = max(0.7, min(1.5, volatility_factor))  # 收窄范围

        # 2. 回撤保护
        if self.total_drawdown < -0.10:  # 回撤超过10%
            volatility_factor *= 0.8  # 收紧止损20%
            logger.info("回撤保护: 收紧止损20%")

        # 3. 趋势调整（降低影响）
        trend_factor = 1.0 + (trend_strength - 0.5) * 0.3  # 从0.5降至0.3
        trend_factor = max(0.85, min(1.2, trend_factor))

        # 4. 计算调整后止损
        adjusted_stop_loss = base_stop_loss * volatility_factor * trend_factor

        # 5. 严格限制范围
        adjusted_stop_loss = max(0.03, min(0.10, adjusted_stop_loss))

        return adjusted_stop_loss

    def calculate_portfolio_metrics(self, broker, positions: Dict) -> Dict:
        """
        计算组合风险指标

        参数:
            broker: 经纪商对象
            positions: 持仓信息

        返回:
            dict: 风险指标
        """
        metrics = {}

        try:
            # 1. 计算VaR和CVaR
            if self.return_history:
                all_returns = pd.concat(self.return_history.values())
                if len(all_returns) > 0:
                    var = self.calculator.calculate_var(all_returns)
                    cvar = self.calculator.calculate_cvar(all_returns)
                    sharpe = self.calculator.calculate_sharpe_ratio(all_returns)

                    metrics['var_95'] = var
                    metrics['cvar'] = cvar
                    metrics['sharpe_ratio'] = sharpe

            # 2. 风险归因
            if positions:
                attribution = self.attribution_analyzer.decompose_portfolio_risk(positions)
                metrics['risk_attribution'] = attribution

            # 3. 最大回撤
            if self.daily_records:
                equity_curve = pd.Series([r['total_value'] for r in self.daily_records])
                max_dd, dd_duration = self.calculator.calculate_max_drawdown(equity_curve)
                metrics['max_drawdown'] = max_dd
                metrics['drawdown_duration'] = dd_duration

        except Exception as e:
            logger.error(f"计算组合指标失败: {e}")

        return metrics

    def run_stress_test_comprehensive(self, broker, positions: Dict) -> List[Dict]:
        """
        运行综合压力测试

        参数:
            broker: 经纪商对象
            positions: 持仓信息 {symbol: value}

        返回:
            list: 压力测试结果列表
        """
        portfolio_value = broker.getvalue()

        # 运行所有预定义场景
        results = []
        for scenario_name in ['2008金融危机', '2015股灾', '2020疫情', '闪崩']:
            try:
                result = self.stress_tester.run_stress_test(
                    portfolio_value, positions, scenario_name
                )
                results.append(result)
            except Exception as e:
                logger.error(f"压力测试失败 [{scenario_name}]: {e}")

        return results

    def generate_enhanced_report(self, broker, positions: Dict) -> str:
        """
        生成增强版风控报告

        参数:
            broker: 经纪商对象
            positions: 持仓信息

        返回:
            str: 报告内容
        """
        report = self.generate_daily_report()

        # 添加增强指标
        report += "\n\n" + "=" * 60 + "\n"
        report += "【增强风险指标】\n"
        report += "=" * 60 + "\n\n"

        # 1. 组合指标
        metrics = self.calculate_portfolio_metrics(broker, positions)
        if 'var_95' in metrics:
            report += f"VaR (95%): {metrics['var_95']:.2%}\n"
            report += f"CVaR: {metrics['cvar']:.2%}\n"
            report += f"夏普比率: {metrics['sharpe_ratio']:.2f}\n\n"

        # 2. 风险归因
        if 'risk_attribution' in metrics:
            attr = metrics['risk_attribution']
            report += "【风险归因】\n"
            report += f"总风险: {attr['total_risk']:.2%}\n"
            report += f"市场风险: {attr['market_risk']:.2%} ({attr['market_risk_pct']*100:.1f}%)\n"
            report += f"个股风险: {attr['specific_risk']:.2%} ({attr['specific_risk_pct']*100:.1f}%)\n\n"

        # 3. 压力测试
        if positions:
            report += "【压力测试结果】\n"
            stress_results = self.run_stress_test_comprehensive(broker, positions)
            for result in stress_results:
                report += f"{result['scenario']}: 损失 {result['loss_pct']:.2%}\n"

        report += "\n" + "=" * 60

        return report

    def update_price_history(self, symbol: str, data) -> None:
        """
        更新价格历史数据

        参数:
            symbol: 标的代码
            data: 数据对象
        """
        try:
            if len(data) >= 20:
                prices = pd.Series([data.close[-i] for i in range(min(100, len(data)), 0, -1)])
                self.price_history[symbol] = prices

                # 计算收益率
                returns = prices.pct_change().dropna()
                self.return_history[symbol] = returns
        except Exception as e:
            logger.warning(f"更新价格历史失败 [{symbol}]: {e}")


# ==================== 便捷函数 ====================
def create_enhanced_risk_controller(initial_cash=None):
    """创建增强版风控管理器实例"""
    return EnhancedRiskController(initial_cash)


# ==================== 测试代码 ====================
if __name__ == '__main__':
    import sys
    import io

    if sys.platform == 'win32':
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

    print("=" * 60)
    print("增强版风控管理器测试")
    print("=" * 60)

    # 创建增强版风控管理器
    erc = EnhancedRiskController(initial_cash=100000)

    print("\n✓ 增强版风控管理器创建成功")
    print(f"  - 动态调整: {'启用' if erc.enable_dynamic_adjustment else '禁用'}")
    print(f"  - 风险预算: {'启用' if erc.enable_risk_budget else '禁用'}")
    print(f"  - 流动性检查: {'启用' if erc.enable_liquidity_check else '禁用'}")

    # 测试流动性管理
    print("\n[测试] 流动性风险管理")
    impact = erc.liquidity_manager.calculate_market_impact(
        order_size=10000,
        daily_volume=200000,
        bid_ask_spread=0.001
    )
    print(f"  订单量占比: {impact['volume_ratio']*100:.2f}%")
    print(f"  总冲击成本: {impact['total_impact']:.4f}")
    print(f"  风险等级: {impact['warning']}")

    # 测试风险归因
    print("\n[测试] 风险归因分析")
    positions = {
        '510300': {'value': 30000, 'volatility': 0.20},
        '510050': {'value': 20000, 'volatility': 0.18}
    }
    attribution = erc.attribution_analyzer.decompose_portfolio_risk(positions)
    print(f"  总风险: {attribution['total_risk']:.2%}")
    print(f"  市场风险: {attribution['market_risk']:.2%} ({attribution['market_risk_pct']*100:.1f}%)")
    print(f"  个股风险: {attribution['specific_risk']:.2%} ({attribution['specific_risk_pct']*100:.1f}%)")

    print("\n✓ 增强版风控管理器测试完成")
