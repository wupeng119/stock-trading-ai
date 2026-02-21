"""
增强券商接口模块
- 统一接口抽象
- 自动重连机制
- 订单状态管理
- 故障恢复
"""

import logging
import time
import threading
from abc import ABC, abstractmethod
from typing import Dict, List, Optional
from datetime import datetime
from dataclasses import dataclass, field
from enum import Enum
import json
from pathlib import Path

logger = logging.getLogger(__name__)


class OrderStatus(Enum):
    """订单状态"""
    PENDING = 'pending'
    SUBMITTED = 'submitted'
    PARTIAL = 'partial'
    FILLED = 'filled'
    CANCELLED = 'cancelled'
    REJECTED = 'rejected'
    FAILED = 'failed'


class OrderSide(Enum):
    """订单方向"""
    BUY = 'buy'
    SELL = 'sell'


@dataclass
class Order:
    """订单数据类"""
    order_id: str
    symbol: str
    side: OrderSide
    quantity: int
    price: float
    order_type: str = 'limit'
    status: OrderStatus = OrderStatus.PENDING
    filled_quantity: int = 0
    filled_price: float = 0
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    message: str = ''

    def to_dict(self) -> Dict:
        return {
            'order_id': self.order_id,
            'symbol': self.symbol,
            'side': self.side.value,
            'quantity': self.quantity,
            'price': self.price,
            'order_type': self.order_type,
            'status': self.status.value,
            'filled_quantity': self.filled_quantity,
            'filled_price': self.filled_price,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
            'message': self.message
        }


class EnhancedBroker(ABC):
    """增强券商接口基类"""

    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.connected = False
        self.reconnect_attempts = 0
        self.max_reconnect_attempts = self.config.get('max_reconnect', 5)
        self.reconnect_interval = self.config.get('reconnect_interval', 5)

        # 订单管理
        self.orders: Dict[str, Order] = {}
        self.order_lock = threading.Lock()

        # 持久化路径
        self.data_dir = Path(self.config.get('data_dir', 'data/broker'))
        self.data_dir.mkdir(parents=True, exist_ok=True)

        # 心跳线程
        self.heartbeat_thread = None
        self.heartbeat_interval = self.config.get('heartbeat_interval', 30)
        self.running = False

    @abstractmethod
    def _connect(self) -> bool:
        """实际连接实现"""
        pass

    @abstractmethod
    def _disconnect(self):
        """实际断开实现"""
        pass

    @abstractmethod
    def _get_balance(self) -> Dict:
        """获取余额实现"""
        pass

    @abstractmethod
    def _get_positions(self) -> List[Dict]:
        """获取持仓实现"""
        pass

    @abstractmethod
    def _place_order(self, order: Order) -> bool:
        """下单实现"""
        pass

    @abstractmethod
    def _cancel_order(self, order_id: str) -> bool:
        """撤单实现"""
        pass

    @abstractmethod
    def _query_order(self, order_id: str) -> Optional[Dict]:
        """查询订单实现"""
        pass

    def connect(self) -> bool:
        """连接券商（带重连）"""
        while self.reconnect_attempts < self.max_reconnect_attempts:
            try:
                logger.info(f"尝试连接券商 (第{self.reconnect_attempts + 1}次)...")
                if self._connect():
                    self.connected = True
                    self.reconnect_attempts = 0
                    self._start_heartbeat()
                    self._load_orders()
                    logger.info("券商连接成功")
                    return True
            except Exception as e:
                logger.error(f"连接失败: {e}")

            self.reconnect_attempts += 1
            if self.reconnect_attempts < self.max_reconnect_attempts:
                wait_time = self.reconnect_interval * (2 ** (self.reconnect_attempts - 1))
                logger.info(f"等待 {wait_time} 秒后重试...")
                time.sleep(wait_time)

        logger.error(f"连接失败，已达最大重试次数 {self.max_reconnect_attempts}")
        return False

    def disconnect(self):
        """断开连接"""
        self.running = False
        if self.heartbeat_thread:
            self.heartbeat_thread.join(timeout=5)
        self._save_orders()
        self._disconnect()
        self.connected = False
        logger.info("券商已断开")

    def _start_heartbeat(self):
        """启动心跳线程"""
        self.running = True
        self.heartbeat_thread = threading.Thread(target=self._heartbeat_loop, daemon=True)
        self.heartbeat_thread.start()

    def _heartbeat_loop(self):
        """心跳循环"""
        while self.running:
            try:
                # 检查连接状态
                if not self._check_connection():
                    logger.warning("连接断开，尝试重连...")
                    self.connected = False
                    self.connect()
            except Exception as e:
                logger.error(f"心跳检查失败: {e}")

            time.sleep(self.heartbeat_interval)

    def _check_connection(self) -> bool:
        """检查连接状态"""
        try:
            self._get_balance()
            return True
        except:
            return False

    def get_balance(self) -> Dict:
        """获取账户余额"""
        if not self.connected:
            raise ConnectionError("未连接券商")
        return self._get_balance()

    def get_positions(self) -> List[Dict]:
        """获取持仓"""
        if not self.connected:
            raise ConnectionError("未连接券商")
        return self._get_positions()

    def place_order(self, symbol: str, side: str, quantity: int,
                    price: float = None, order_type: str = 'limit') -> Optional[Order]:
        """
        下单

        参数:
            symbol: 股票代码
            side: 'buy' 或 'sell'
            quantity: 数量
            price: 价格（限价单必填）
            order_type: 'limit' 或 'market'

        返回:
            Order对象
        """
        if not self.connected:
            raise ConnectionError("未连接券商")

        # 创建订单
        order = Order(
            order_id=self._generate_order_id(),
            symbol=symbol,
            side=OrderSide(side),
            quantity=quantity,
            price=price or 0,
            order_type=order_type
        )

        with self.order_lock:
            self.orders[order.order_id] = order

        # 提交订单
        try:
            if self._place_order(order):
                order.status = OrderStatus.SUBMITTED
                order.updated_at = datetime.now()
                logger.info(f"订单提交成功: {order.order_id}")
                self._save_orders()
                return order
            else:
                order.status = OrderStatus.FAILED
                order.message = "提交失败"
                return None
        except Exception as e:
            order.status = OrderStatus.FAILED
            order.message = str(e)
            logger.error(f"下单失败: {e}")
            return None

    def cancel_order(self, order_id: str) -> bool:
        """撤单"""
        if not self.connected:
            raise ConnectionError("未连接券商")

        with self.order_lock:
            if order_id not in self.orders:
                logger.warning(f"订单不存在: {order_id}")
                return False

            order = self.orders[order_id]
            if order.status not in [OrderStatus.PENDING, OrderStatus.SUBMITTED, OrderStatus.PARTIAL]:
                logger.warning(f"订单状态不可撤销: {order.status}")
                return False

        try:
            if self._cancel_order(order_id):
                with self.order_lock:
                    order.status = OrderStatus.CANCELLED
                    order.updated_at = datetime.now()
                logger.info(f"订单已撤销: {order_id}")
                self._save_orders()
                return True
        except Exception as e:
            logger.error(f"撤单失败: {e}")

        return False

    def query_order(self, order_id: str) -> Optional[Order]:
        """查询订单状态"""
        with self.order_lock:
            if order_id not in self.orders:
                return None

            order = self.orders[order_id]

        # 从券商查询最新状态
        try:
            result = self._query_order(order_id)
            if result:
                with self.order_lock:
                    order.status = OrderStatus(result.get('status', order.status.value))
                    order.filled_quantity = result.get('filled_quantity', order.filled_quantity)
                    order.filled_price = result.get('filled_price', order.filled_price)
                    order.updated_at = datetime.now()
        except Exception as e:
            logger.error(f"查询订单失败: {e}")

        return order

    def get_pending_orders(self) -> List[Order]:
        """获取未完成订单"""
        with self.order_lock:
            return [o for o in self.orders.values()
                    if o.status in [OrderStatus.PENDING, OrderStatus.SUBMITTED, OrderStatus.PARTIAL]]

    def _generate_order_id(self) -> str:
        """生成订单ID"""
        return f"ORD_{datetime.now().strftime('%Y%m%d%H%M%S%f')}"

    def _save_orders(self):
        """保存订单到文件"""
        orders_file = self.data_dir / 'orders.json'
        with self.order_lock:
            orders_data = {oid: o.to_dict() for oid, o in self.orders.items()}

        with open(orders_file, 'w', encoding='utf-8') as f:
            json.dump(orders_data, f, ensure_ascii=False, indent=2)

    def _load_orders(self):
        """从文件加载订单"""
        orders_file = self.data_dir / 'orders.json'
        if not orders_file.exists():
            return

        try:
            with open(orders_file, 'r', encoding='utf-8') as f:
                orders_data = json.load(f)

            with self.order_lock:
                for oid, data in orders_data.items():
                    self.orders[oid] = Order(
                        order_id=data['order_id'],
                        symbol=data['symbol'],
                        side=OrderSide(data['side']),
                        quantity=data['quantity'],
                        price=data['price'],
                        order_type=data['order_type'],
                        status=OrderStatus(data['status']),
                        filled_quantity=data['filled_quantity'],
                        filled_price=data['filled_price'],
                        created_at=datetime.fromisoformat(data['created_at']),
                        updated_at=datetime.fromisoformat(data['updated_at']),
                        message=data.get('message', '')
                    )

            logger.info(f"加载了 {len(self.orders)} 个历史订单")
        except Exception as e:
            logger.error(f"加载订单失败: {e}")


class SimulatedBroker(EnhancedBroker):
    """模拟券商（用于测试）"""

    def __init__(self, config: Dict = None):
        super().__init__(config)
        self.balance = {
            'cash': self.config.get('initial_cash', 100000),
            'frozen': 0,
            'total': self.config.get('initial_cash', 100000)
        }
        self.positions = []

    def _connect(self) -> bool:
        return True

    def _disconnect(self):
        pass

    def _get_balance(self) -> Dict:
        return self.balance.copy()

    def _get_positions(self) -> List[Dict]:
        return self.positions.copy()

    def _place_order(self, order: Order) -> bool:
        # 模拟下单
        if order.side == OrderSide.BUY:
            cost = order.quantity * order.price
            if cost > self.balance['cash']:
                return False
            self.balance['cash'] -= cost
            self.balance['frozen'] += cost
        return True

    def _cancel_order(self, order_id: str) -> bool:
        return True

    def _query_order(self, order_id: str) -> Optional[Dict]:
        # 模拟成交
        if order_id in self.orders:
            order = self.orders[order_id]
            return {
                'status': 'filled',
                'filled_quantity': order.quantity,
                'filled_price': order.price
            }
        return None


def main():
    """测试券商接口"""
    print("=" * 60)
    print("增强券商接口测试")
    print("=" * 60)

    # 创建模拟券商
    broker = SimulatedBroker({'initial_cash': 100000})

    # 连接
    if broker.connect():
        print("连接成功")

        # 查询余额
        balance = broker.get_balance()
        print(f"账户余额: {balance}")

        # 下单
        order = broker.place_order('600000', 'buy', 100, 10.0)
        if order:
            print(f"下单成功: {order.order_id}")

            # 查询订单
            order = broker.query_order(order.order_id)
            print(f"订单状态: {order.status.value}")

        # 断开
        broker.disconnect()
        print("已断开")

    print("\n测试完成!")


if __name__ == '__main__':
    main()
