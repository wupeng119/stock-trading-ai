"""
订单数据模型
定义订单状态枚举和Order数据类
"""

from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Dict, Any
import uuid


class OrderStatus(Enum):
    """订单状态枚举"""
    PENDING = "pending"              # 待提交
    SUBMITTED = "submitted"          # 已提交
    ACCEPTED = "accepted"            # 已接受（券商确认）
    PARTIAL_FILLED = "partial_filled"  # 部分成交
    FILLED = "filled"                # 全部成交
    CANCELING = "canceling"          # 撤单中
    CANCELED = "canceled"            # 已撤单
    REJECTED = "rejected"            # 已拒绝
    EXPIRED = "expired"              # 已过期
    FAILED = "failed"                # 失败


class OrderSide(Enum):
    """订单方向"""
    BUY = "buy"
    SELL = "sell"


class OrderType(Enum):
    """订单类型"""
    LIMIT = "limit"          # 限价单
    MARKET = "market"        # 市价单


@dataclass
class Order:
    """订单数据模型"""
    # 基本信息
    symbol: str                      # 证券代码
    side: OrderSide                  # 买卖方向
    quantity: int                    # 委托数量
    price: float                     # 委托价格
    order_type: OrderType = OrderType.LIMIT  # 订单类型

    # 订单标识
    order_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    entrust_no: str = ""             # 券商委托编号

    # 状态信息
    status: OrderStatus = OrderStatus.PENDING
    filled_quantity: int = 0         # 已成交数量
    filled_price: float = 0.0        # 成交均价
    filled_amount: float = 0.0       # 成交金额

    # 时间戳
    create_time: datetime = field(default_factory=datetime.now)
    submit_time: Optional[datetime] = None
    update_time: Optional[datetime] = None
    fill_time: Optional[datetime] = None

    # 附加信息
    message: str = ""                # 状态消息
    strategy_name: str = ""          # 策略名称
    signal_source: str = ""          # 信号来源
    extra: Dict[str, Any] = field(default_factory=dict)

    @property
    def unfilled_quantity(self) -> int:
        """未成交数量"""
        return self.quantity - self.filled_quantity

    @property
    def is_active(self) -> bool:
        """订单是否活跃（可能还会有状态变化）"""
        return self.status in [
            OrderStatus.PENDING,
            OrderStatus.SUBMITTED,
            OrderStatus.ACCEPTED,
            OrderStatus.PARTIAL_FILLED,
            OrderStatus.CANCELING
        ]

    @property
    def is_finished(self) -> bool:
        """订单是否已完结"""
        return self.status in [
            OrderStatus.FILLED,
            OrderStatus.CANCELED,
            OrderStatus.REJECTED,
            OrderStatus.EXPIRED,
            OrderStatus.FAILED
        ]

    @property
    def is_success(self) -> bool:
        """订单是否成功（全部或部分成交）"""
        return self.status in [OrderStatus.FILLED, OrderStatus.PARTIAL_FILLED]

    def update_status(self, new_status: OrderStatus, message: str = ""):
        """更新订单状态"""
        self.status = new_status
        self.update_time = datetime.now()
        if message:
            self.message = message

    def update_fill(self, filled_qty: int, filled_price: float):
        """更新成交信息"""
        self.filled_quantity = filled_qty
        self.filled_price = filled_price
        self.filled_amount = filled_qty * filled_price
        self.update_time = datetime.now()

        if self.filled_quantity >= self.quantity:
            self.status = OrderStatus.FILLED
            self.fill_time = datetime.now()
        elif self.filled_quantity > 0:
            self.status = OrderStatus.PARTIAL_FILLED

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'order_id': self.order_id,
            'entrust_no': self.entrust_no,
            'symbol': self.symbol,
            'side': self.side.value,
            'order_type': self.order_type.value,
            'quantity': self.quantity,
            'price': self.price,
            'status': self.status.value,
            'filled_quantity': self.filled_quantity,
            'filled_price': self.filled_price,
            'filled_amount': self.filled_amount,
            'unfilled_quantity': self.unfilled_quantity,
            'create_time': self.create_time.isoformat(),
            'submit_time': self.submit_time.isoformat() if self.submit_time else None,
            'update_time': self.update_time.isoformat() if self.update_time else None,
            'fill_time': self.fill_time.isoformat() if self.fill_time else None,
            'message': self.message,
            'strategy_name': self.strategy_name,
            'signal_source': self.signal_source,
            'extra': self.extra
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Order':
        """从字典创建订单"""
        order = cls(
            symbol=data['symbol'],
            side=OrderSide(data['side']),
            quantity=data['quantity'],
            price=data['price'],
            order_type=OrderType(data.get('order_type', 'limit')),
            order_id=data.get('order_id', str(uuid.uuid4())),
            entrust_no=data.get('entrust_no', ''),
            status=OrderStatus(data.get('status', 'pending')),
            filled_quantity=data.get('filled_quantity', 0),
            filled_price=data.get('filled_price', 0.0),
            filled_amount=data.get('filled_amount', 0.0),
            message=data.get('message', ''),
            strategy_name=data.get('strategy_name', ''),
            signal_source=data.get('signal_source', ''),
            extra=data.get('extra', {})
        )

        # 解析时间字段
        if data.get('create_time'):
            order.create_time = datetime.fromisoformat(data['create_time'])
        if data.get('submit_time'):
            order.submit_time = datetime.fromisoformat(data['submit_time'])
        if data.get('update_time'):
            order.update_time = datetime.fromisoformat(data['update_time'])
        if data.get('fill_time'):
            order.fill_time = datetime.fromisoformat(data['fill_time'])

        return order

    def __str__(self) -> str:
        return (
            f"Order({self.order_id[:8]}... {self.side.value} {self.symbol} "
            f"{self.quantity}@{self.price} [{self.status.value}] "
            f"filled:{self.filled_quantity}/{self.quantity})"
        )

    def __repr__(self) -> str:
        return self.__str__()
