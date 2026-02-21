"""
券商接口抽象基类
定义统一的券商API接口规范
"""

from abc import ABC, abstractmethod
from enum import Enum
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class BrokerType(Enum):
    """券商类型枚举"""
    EASYTRADER_TDX = "tdx"      # 通达信
    EASYTRADER_THS = "ths"      # 同花顺
    EASYTRADER_HT = "ht"        # 华泰
    EASYTRADER_XQ = "xq"        # 雪球
    QMT = "qmt"                  # QMT/MiniQMT
    SIMULATION = "simulation"    # 模拟交易


class ConnectionStatus(Enum):
    """连接状态枚举"""
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    RECONNECTING = "reconnecting"
    ERROR = "error"


class OrderSide(Enum):
    """订单方向"""
    BUY = "buy"
    SELL = "sell"


class OrderType(Enum):
    """订单类型"""
    LIMIT = "limit"          # 限价单
    MARKET = "market"        # 市价单


@dataclass
class AccountInfo:
    """账户信息"""
    total_assets: float       # 总资产
    available_cash: float     # 可用资金
    frozen_cash: float        # 冻结资金
    market_value: float       # 持仓市值
    profit_loss: float        # 盈亏
    profit_loss_pct: float    # 盈亏比例
    update_time: datetime     # 更新时间

    def to_dict(self) -> Dict:
        return {
            'total_assets': self.total_assets,
            'available_cash': self.available_cash,
            'frozen_cash': self.frozen_cash,
            'market_value': self.market_value,
            'profit_loss': self.profit_loss,
            'profit_loss_pct': self.profit_loss_pct,
            'update_time': self.update_time.isoformat()
        }


@dataclass
class Position:
    """持仓信息"""
    symbol: str               # 证券代码
    name: str                 # 证券名称
    quantity: int             # 持仓数量
    available_quantity: int   # 可卖数量
    cost_price: float         # 成本价
    current_price: float      # 当前价
    market_value: float       # 市值
    profit_loss: float        # 盈亏
    profit_loss_pct: float    # 盈亏比例

    def to_dict(self) -> Dict:
        return {
            'symbol': self.symbol,
            'name': self.name,
            'quantity': self.quantity,
            'available_quantity': self.available_quantity,
            'cost_price': self.cost_price,
            'current_price': self.current_price,
            'market_value': self.market_value,
            'profit_loss': self.profit_loss,
            'profit_loss_pct': self.profit_loss_pct
        }


@dataclass
class OrderResult:
    """下单结果"""
    success: bool             # 是否成功
    order_id: str             # 订单ID
    message: str              # 消息
    entrust_no: str = ""      # 委托编号（券商返回）

    def to_dict(self) -> Dict:
        return {
            'success': self.success,
            'order_id': self.order_id,
            'message': self.message,
            'entrust_no': self.entrust_no
        }


class BrokerInterface(ABC):
    """
    券商接口抽象基类
    所有券商实现必须继承此类并实现所有抽象方法
    """

    def __init__(self, broker_type: BrokerType):
        self.broker_type = broker_type
        self.connection_status = ConnectionStatus.DISCONNECTED
        self._on_order_callback: Optional[Callable] = None
        self._on_trade_callback: Optional[Callable] = None
        self._on_disconnect_callback: Optional[Callable] = None
        self._reconnect_attempts = 0
        self._max_reconnect_attempts = 5
        self._reconnect_interval = 5  # 秒

    @abstractmethod
    def connect(self, config: Dict[str, Any]) -> bool:
        """
        连接券商

        Args:
            config: 连接配置，包含账号、密码、路径等

        Returns:
            是否连接成功
        """
        pass

    @abstractmethod
    def disconnect(self) -> bool:
        """
        断开连接

        Returns:
            是否断开成功
        """
        pass

    @abstractmethod
    def is_connected(self) -> bool:
        """
        检查是否已连接

        Returns:
            是否已连接
        """
        pass

    @abstractmethod
    def get_account_info(self) -> Optional[AccountInfo]:
        """
        获取账户信息

        Returns:
            账户信息对象，失败返回None
        """
        pass

    @abstractmethod
    def get_positions(self) -> List[Position]:
        """
        获取持仓列表

        Returns:
            持仓列表
        """
        pass

    @abstractmethod
    def get_position(self, symbol: str) -> Optional[Position]:
        """
        获取指定标的持仓

        Args:
            symbol: 证券代码

        Returns:
            持仓信息，无持仓返回None
        """
        pass

    @abstractmethod
    def place_order(
        self,
        symbol: str,
        side: OrderSide,
        quantity: int,
        price: float,
        order_type: OrderType = OrderType.LIMIT
    ) -> OrderResult:
        """
        下单

        Args:
            symbol: 证券代码
            side: 买卖方向
            quantity: 数量
            price: 价格（市价单可忽略）
            order_type: 订单类型

        Returns:
            下单结果
        """
        pass

    @abstractmethod
    def cancel_order(self, order_id: str, entrust_no: str = "") -> bool:
        """
        撤单

        Args:
            order_id: 订单ID
            entrust_no: 委托编号

        Returns:
            是否撤单成功
        """
        pass

    @abstractmethod
    def get_today_orders(self) -> List[Dict]:
        """
        获取当日委托

        Returns:
            委托列表
        """
        pass

    @abstractmethod
    def get_today_trades(self) -> List[Dict]:
        """
        获取当日成交

        Returns:
            成交列表
        """
        pass

    @abstractmethod
    def query_order_status(self, order_id: str, entrust_no: str = "") -> Optional[Dict]:
        """
        查询订单状态

        Args:
            order_id: 订单ID
            entrust_no: 委托编号

        Returns:
            订单状态信息
        """
        pass

    # 回调设置方法
    def set_order_callback(self, callback: Callable):
        """设置订单状态回调"""
        self._on_order_callback = callback

    def set_trade_callback(self, callback: Callable):
        """设置成交回调"""
        self._on_trade_callback = callback

    def set_disconnect_callback(self, callback: Callable):
        """设置断线回调"""
        self._on_disconnect_callback = callback

    # 重连相关
    def set_reconnect_params(self, max_attempts: int = 5, interval: int = 5):
        """设置重连参数"""
        self._max_reconnect_attempts = max_attempts
        self._reconnect_interval = interval

    def _notify_order_update(self, order_info: Dict):
        """通知订单更新"""
        if self._on_order_callback:
            try:
                self._on_order_callback(order_info)
            except Exception as e:
                logger.error(f"订单回调执行失败: {e}")

    def _notify_trade(self, trade_info: Dict):
        """通知成交"""
        if self._on_trade_callback:
            try:
                self._on_trade_callback(trade_info)
            except Exception as e:
                logger.error(f"成交回调执行失败: {e}")

    def _notify_disconnect(self):
        """通知断线"""
        if self._on_disconnect_callback:
            try:
                self._on_disconnect_callback()
            except Exception as e:
                logger.error(f"断线回调执行失败: {e}")
