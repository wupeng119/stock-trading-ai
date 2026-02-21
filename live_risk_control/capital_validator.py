"""
实时资金校验器
在下单前验证资金是否充足，防止超额下单
"""

import logging
from typing import Dict, Optional, Tuple
from datetime import datetime
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class CapitalCheckResult:
    """资金校验结果"""
    passed: bool                # 是否通过
    reason: str = ""            # 拒绝原因
    available_cash: float = 0   # 可用资金
    required_cash: float = 0    # 所需资金
    margin: float = 0           # 余量


class CapitalValidator:
    """
    实时资金校验器

    功能：
    1. 下单前资金充足性检查
    2. 预留资金保护
    3. 单笔金额限制
    4. 持仓集中度检查
    """

    def __init__(
        self,
        reserve_ratio: float = 0.05,
        max_single_order_ratio: float = 0.3,
        max_position_ratio: float = 0.8,
        min_reserve_amount: float = 1000
    ):
        """
        初始化资金校验器

        Args:
            reserve_ratio: 预留资金比例（默认5%）
            max_single_order_ratio: 单笔订单最大占比（默认30%）
            max_position_ratio: 最大持仓比例（默认80%）
            min_reserve_amount: 最小预留金额（默认1000元）
        """
        self.reserve_ratio = reserve_ratio
        self.max_single_order_ratio = max_single_order_ratio
        self.max_position_ratio = max_position_ratio
        self.min_reserve_amount = min_reserve_amount

        # 缓存账户信息
        self._cached_account: Optional[Dict] = None
        self._cache_time: Optional[datetime] = None
        self._cache_ttl = 5  # 缓存有效期（秒）

    def update_account_info(self, account_info: Dict):
        """
        更新账户信息缓存

        Args:
            account_info: 账户信息字典，包含：
                - total_assets: 总资产
                - available_cash: 可用资金
                - market_value: 持仓市值
        """
        self._cached_account = account_info
        self._cache_time = datetime.now()

    def _get_account_info(self) -> Optional[Dict]:
        """获取账户信息（带缓存检查）"""
        if self._cached_account is None:
            return None

        if self._cache_time:
            elapsed = (datetime.now() - self._cache_time).total_seconds()
            if elapsed > self._cache_ttl:
                logger.warning("账户信息缓存已过期")
                # 仍然返回缓存数据，但记录警告

        return self._cached_account

    def calculate_required_cash(
        self,
        price: float,
        quantity: int,
        commission_rate: float = 0.0003
    ) -> float:
        """
        计算下单所需资金

        Args:
            price: 价格
            quantity: 数量
            commission_rate: 佣金率

        Returns:
            所需资金（含佣金）
        """
        amount = price * quantity
        commission = max(amount * commission_rate, 5)  # 最低5元
        return amount + commission

    def check_buy_order(
        self,
        price: float,
        quantity: int,
        symbol: str = None,
        account_info: Dict = None
    ) -> CapitalCheckResult:
        """
        检查买入订单资金是否充足

        Args:
            price: 买入价格
            quantity: 买入数量
            symbol: 证券代码（可选）
            account_info: 账户信息（可选，不提供则使用缓存）

        Returns:
            资金校验结果
        """
        # 获取账户信息
        if account_info:
            self.update_account_info(account_info)
        account = self._get_account_info()

        if not account:
            return CapitalCheckResult(
                passed=False,
                reason="无法获取账户信息"
            )

        total_assets = account.get('total_assets', 0)
        available_cash = account.get('available_cash', 0)
        market_value = account.get('market_value', 0)

        # 计算所需资金
        required_cash = self.calculate_required_cash(price, quantity)

        # 计算预留资金
        reserve_amount = max(
            total_assets * self.reserve_ratio,
            self.min_reserve_amount
        )

        # 实际可用资金（扣除预留）
        actual_available = available_cash - reserve_amount

        # 检查1：资金是否充足
        if required_cash > actual_available:
            return CapitalCheckResult(
                passed=False,
                reason=f"资金不足: 需要{required_cash:.2f}元, 可用{actual_available:.2f}元(已预留{reserve_amount:.2f}元)",
                available_cash=available_cash,
                required_cash=required_cash,
                margin=actual_available - required_cash
            )

        # 检查2：单笔金额限制
        max_single_amount = total_assets * self.max_single_order_ratio
        if required_cash > max_single_amount:
            return CapitalCheckResult(
                passed=False,
                reason=f"单笔金额超限: {required_cash:.2f}元 > 最大{max_single_amount:.2f}元({self.max_single_order_ratio*100}%)",
                available_cash=available_cash,
                required_cash=required_cash
            )

        # 检查3：总持仓比例限制
        new_market_value = market_value + required_cash
        position_ratio = new_market_value / total_assets if total_assets > 0 else 0

        if position_ratio > self.max_position_ratio:
            return CapitalCheckResult(
                passed=False,
                reason=f"持仓比例超限: 买入后将达{position_ratio*100:.1f}% > 最大{self.max_position_ratio*100}%",
                available_cash=available_cash,
                required_cash=required_cash
            )

        # 通过所有检查
        return CapitalCheckResult(
            passed=True,
            available_cash=available_cash,
            required_cash=required_cash,
            margin=actual_available - required_cash
        )

    def check_sell_order(
        self,
        symbol: str,
        quantity: int,
        positions: Dict = None
    ) -> CapitalCheckResult:
        """
        检查卖出订单持仓是否充足

        Args:
            symbol: 证券代码
            quantity: 卖出数量
            positions: 持仓信息字典

        Returns:
            校验结果
        """
        if not positions:
            return CapitalCheckResult(
                passed=False,
                reason="无法获取持仓信息"
            )

        position = positions.get(symbol)
        if not position:
            return CapitalCheckResult(
                passed=False,
                reason=f"无{symbol}持仓"
            )

        available_qty = position.get('available_quantity', 0)
        if quantity > available_qty:
            return CapitalCheckResult(
                passed=False,
                reason=f"可卖数量不足: 需要{quantity}, 可卖{available_qty}"
            )

        return CapitalCheckResult(passed=True)

    def get_max_buy_quantity(
        self,
        price: float,
        symbol: str = None,
        account_info: Dict = None,
        lot_size: int = 100
    ) -> int:
        """
        计算最大可买数量

        Args:
            price: 买入价格
            symbol: 证券代码
            account_info: 账户信息
            lot_size: 最小交易单位（默认100股）

        Returns:
            最大可买数量（已取整到lot_size）
        """
        if account_info:
            self.update_account_info(account_info)
        account = self._get_account_info()

        if not account or price <= 0:
            return 0

        total_assets = account.get('total_assets', 0)
        available_cash = account.get('available_cash', 0)
        market_value = account.get('market_value', 0)

        # 计算预留资金
        reserve_amount = max(
            total_assets * self.reserve_ratio,
            self.min_reserve_amount
        )

        # 实际可用资金
        actual_available = available_cash - reserve_amount

        # 考虑单笔限制
        max_single_amount = total_assets * self.max_single_order_ratio
        actual_available = min(actual_available, max_single_amount)

        # 考虑总持仓限制
        max_new_position = total_assets * self.max_position_ratio - market_value
        actual_available = min(actual_available, max_new_position)

        if actual_available <= 0:
            return 0

        # 计算可买数量（考虑佣金）
        # 简化计算：amount + amount * 0.0003 = available
        # amount = available / 1.0003
        max_amount = actual_available / 1.0003
        max_quantity = int(max_amount / price)

        # 取整到lot_size
        max_quantity = (max_quantity // lot_size) * lot_size

        return max(0, max_quantity)

    def validate_order(
        self,
        side: str,
        symbol: str,
        price: float,
        quantity: int,
        account_info: Dict = None,
        positions: Dict = None
    ) -> CapitalCheckResult:
        """
        统一订单校验入口

        Args:
            side: 'buy' 或 'sell'
            symbol: 证券代码
            price: 价格
            quantity: 数量
            account_info: 账户信息
            positions: 持仓信息

        Returns:
            校验结果
        """
        if side.lower() == 'buy':
            return self.check_buy_order(price, quantity, symbol, account_info)
        else:
            return self.check_sell_order(symbol, quantity, positions)
