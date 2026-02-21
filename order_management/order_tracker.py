"""
订单状态跟踪器
负责跟踪订单状态变化，支持轮询和回调两种模式
优化：智能轮询（指数退避）、自动清理、内存限制
"""

import logging
import threading
import time
from typing import Dict, List, Optional, Callable, Any
from datetime import datetime, timedelta
from collections import defaultdict

from .order import Order, OrderStatus

logger = logging.getLogger(__name__)


class OrderTracker:
    """
    订单状态跟踪器（优化版）

    功能：
    1. 维护活跃订单列表
    2. 智能轮询（指数退避）
    3. 触发状态变化回调
    4. 处理超时订单
    5. 自动清理已完结订单
    """

    def __init__(
        self,
        poll_interval: float = 3.0,
        order_timeout: int = 300,
        max_poll_attempts: int = 100,
        auto_cleanup_interval: int = 3600,
        max_orders: int = 10000
    ):
        """
        初始化订单跟踪器

        Args:
            poll_interval: 轮询间隔（秒）
            order_timeout: 订单超时时间（秒）
            max_poll_attempts: 最大轮询次数
            auto_cleanup_interval: 自动清理间隔（秒）
            max_orders: 最大订单数量
        """
        self.poll_interval = poll_interval
        self.order_timeout = order_timeout
        self.max_poll_attempts = max_poll_attempts
        self._auto_cleanup_interval = auto_cleanup_interval
        self._max_orders = max_orders

        # 订单存储
        self._orders: Dict[str, Order] = {}  # order_id -> Order
        self._entrust_map: Dict[str, str] = {}  # entrust_no -> order_id
        self._active_orders: set = set()  # 活跃订单ID集合

        # 回调函数
        self._on_status_change: Optional[Callable] = None
        self._on_fill: Optional[Callable] = None
        self._on_cancel: Optional[Callable] = None
        self._on_reject: Optional[Callable] = None
        self._on_timeout: Optional[Callable] = None

        # 查询函数（由外部设置）
        self._query_func: Optional[Callable] = None

        # 轮询控制
        self._polling = False
        self._poll_thread: Optional[threading.Thread] = None
        self._lock = threading.RLock()

        # 智能轮询状态
        self._poll_counts: Dict[str, int] = {}
        self._last_poll_time: Dict[str, float] = {}
        self._last_cleanup_time = time.time()

        # 统计信息
        self._stats = defaultdict(int)

    def set_query_function(self, func: Callable[[str, str], Optional[Dict]]):
        """
        设置订单查询函数

        Args:
            func: 查询函数，接收(order_id, entrust_no)，返回订单状态字典
        """
        self._query_func = func

    def set_callbacks(
        self,
        on_status_change: Callable = None,
        on_fill: Callable = None,
        on_cancel: Callable = None,
        on_reject: Callable = None,
        on_timeout: Callable = None
    ):
        """设置回调函数"""
        if on_status_change:
            self._on_status_change = on_status_change
        if on_fill:
            self._on_fill = on_fill
        if on_cancel:
            self._on_cancel = on_cancel
        if on_reject:
            self._on_reject = on_reject
        if on_timeout:
            self._on_timeout = on_timeout

    def add_order(self, order: Order) -> bool:
        """
        添加订单到跟踪器

        Args:
            order: 订单对象

        Returns:
            是否添加成功
        """
        with self._lock:
            if order.order_id in self._orders:
                logger.warning(f"订单已存在: {order.order_id}")
                return False

            self._orders[order.order_id] = order
            if order.entrust_no:
                self._entrust_map[order.entrust_no] = order.order_id

            if order.is_active:
                self._active_orders.add(order.order_id)

            self._stats['total_orders'] += 1
            logger.info(f"添加订单到跟踪器: {order}")
            return True

    def update_entrust_no(self, order_id: str, entrust_no: str):
        """更新订单的委托编号"""
        with self._lock:
            if order_id in self._orders:
                self._orders[order_id].entrust_no = entrust_no
                self._entrust_map[entrust_no] = order_id

    def get_order(self, order_id: str) -> Optional[Order]:
        """获取订单"""
        return self._orders.get(order_id)

    def get_order_by_entrust(self, entrust_no: str) -> Optional[Order]:
        """通过委托编号获取订单"""
        order_id = self._entrust_map.get(entrust_no)
        if order_id:
            return self._orders.get(order_id)
        return None

    def get_active_orders(self) -> List[Order]:
        """获取所有活跃订单"""
        with self._lock:
            return [self._orders[oid] for oid in self._active_orders if oid in self._orders]

    def get_all_orders(self) -> List[Order]:
        """获取所有订单"""
        return list(self._orders.values())

    def update_order_status(
        self,
        order_id: str,
        new_status: OrderStatus,
        filled_qty: int = None,
        filled_price: float = None,
        message: str = ""
    ) -> bool:
        """
        更新订单状态

        Args:
            order_id: 订单ID
            new_status: 新状态
            filled_qty: 成交数量
            filled_price: 成交价格
            message: 状态消息

        Returns:
            是否更新成功
        """
        with self._lock:
            order = self._orders.get(order_id)
            if not order:
                logger.warning(f"订单不存在: {order_id}")
                return False

            old_status = order.status

            # 更新成交信息
            if filled_qty is not None and filled_price is not None:
                order.update_fill(filled_qty, filled_price)
            else:
                order.update_status(new_status, message)

            # 如果订单已完结，从活跃列表移除
            if order.is_finished:
                self._active_orders.discard(order_id)
                self._stats[f'status_{new_status.value}'] += 1

            # 触发回调
            if old_status != order.status:
                self._trigger_callbacks(order, old_status)

            logger.info(f"订单状态更新: {order_id} {old_status.value} -> {order.status.value}")
            return True

    def _trigger_callbacks(self, order: Order, old_status: OrderStatus):
        """触发状态变化回调"""
        try:
            # 通用状态变化回调
            if self._on_status_change:
                self._on_status_change(order, old_status)

            # 特定状态回调
            if order.status == OrderStatus.FILLED and self._on_fill:
                self._on_fill(order)
            elif order.status == OrderStatus.CANCELED and self._on_cancel:
                self._on_cancel(order)
            elif order.status == OrderStatus.REJECTED and self._on_reject:
                self._on_reject(order)

        except Exception as e:
            logger.error(f"回调执行失败: {e}")

    def start_polling(self):
        """启动轮询线程"""
        if self._polling:
            logger.warning("轮询已在运行")
            return

        if not self._query_func:
            logger.error("未设置查询函数，无法启动轮询")
            return

        self._polling = True
        self._poll_thread = threading.Thread(target=self._poll_loop, daemon=True)
        self._poll_thread.start()
        logger.info("订单状态轮询已启动")

    def stop_polling(self):
        """停止轮询线程"""
        self._polling = False
        if self._poll_thread:
            self._poll_thread.join(timeout=5)
            self._poll_thread = None
        logger.info("订单状态轮询已停止")

    def _poll_loop(self):
        """轮询循环（优化版：智能轮询+自动清理）"""
        while self._polling:
            try:
                current_time = time.time()

                # 定期清理已完结订单
                if current_time - self._last_cleanup_time > self._auto_cleanup_interval:
                    self._auto_cleanup()
                    self._last_cleanup_time = current_time

                active_orders = self.get_active_orders()

                for order in active_orders:
                    if not self._polling:
                        break

                    order_id = order.order_id

                    # 智能轮询：指数退避
                    poll_count = self._poll_counts.get(order_id, 0)
                    backoff_interval = min(self.poll_interval * (1.3 ** min(poll_count, 10)), 30)

                    last_time = self._last_poll_time.get(order_id, 0)
                    if current_time - last_time < backoff_interval:
                        continue

                    # 更新轮询状态
                    self._poll_counts[order_id] = poll_count + 1
                    self._last_poll_time[order_id] = current_time

                    # 检查轮询次数
                    if poll_count > self.max_poll_attempts:
                        logger.warning(f"订单轮询超过最大次数: {order_id}")
                        self._handle_timeout(order)
                        self._cleanup_poll_state(order_id)
                        continue

                    # 检查超时
                    if self._is_order_timeout(order):
                        self._handle_timeout(order)
                        self._cleanup_poll_state(order_id)
                        continue

                    # 查询状态
                    self._poll_order(order)

                time.sleep(self.poll_interval)

            except Exception as e:
                logger.error(f"轮询异常: {e}")
                time.sleep(self.poll_interval)

    def _cleanup_poll_state(self, order_id: str):
        """清理订单的轮询状态"""
        self._poll_counts.pop(order_id, None)
        self._last_poll_time.pop(order_id, None)

    def _auto_cleanup(self):
        """自动清理已完结订单"""
        with self._lock:
            # 清理1小时前完结的订单
            cutoff = datetime.now() - timedelta(hours=1)
            to_remove = []

            for order_id, order in self._orders.items():
                if order.is_finished and order.update_time and order.update_time < cutoff:
                    to_remove.append(order_id)

            # 限制最大订单数
            if len(self._orders) > self._max_orders:
                finished_orders = [
                    (oid, o) for oid, o in self._orders.items()
                    if o.is_finished
                ]
                finished_orders.sort(key=lambda x: x[1].update_time or datetime.min)
                excess = len(self._orders) - self._max_orders
                to_remove.extend([oid for oid, _ in finished_orders[:excess]])

            # 执行清理
            for order_id in set(to_remove):
                order = self._orders.pop(order_id, None)
                if order and order.entrust_no in self._entrust_map:
                    del self._entrust_map[order.entrust_no]
                self._cleanup_poll_state(order_id)

            if to_remove:
                logger.info(f"自动清理了 {len(set(to_remove))} 个已完结订单")

    def _poll_order(self, order: Order):
        """轮询单个订单状态"""
        try:
            result = self._query_func(order.order_id, order.entrust_no)
            if not result:
                return

            # 解析状态
            new_status = self._parse_status(result.get('status', ''))
            if new_status and new_status != order.status:
                filled_qty = result.get('filled_quantity', order.filled_quantity)
                filled_price = result.get('filled_price', order.filled_price)
                message = result.get('message', '')

                self.update_order_status(
                    order.order_id,
                    new_status,
                    filled_qty,
                    filled_price,
                    message
                )

        except Exception as e:
            logger.error(f"查询订单状态失败 {order.order_id}: {e}")

    def _parse_status(self, status_str: str) -> Optional[OrderStatus]:
        """解析状态字符串"""
        status_map = {
            '已报': OrderStatus.SUBMITTED,
            '已成': OrderStatus.FILLED,
            '部成': OrderStatus.PARTIAL_FILLED,
            '已撤': OrderStatus.CANCELED,
            '废单': OrderStatus.REJECTED,
            '待报': OrderStatus.PENDING,
            'submitted': OrderStatus.SUBMITTED,
            'filled': OrderStatus.FILLED,
            'partial': OrderStatus.PARTIAL_FILLED,
            'canceled': OrderStatus.CANCELED,
            'rejected': OrderStatus.REJECTED,
        }

        for key, status in status_map.items():
            if key in status_str.lower():
                return status
        return None

    def _is_order_timeout(self, order: Order) -> bool:
        """检查订单是否超时"""
        if not order.submit_time:
            return False
        elapsed = (datetime.now() - order.submit_time).total_seconds()
        return elapsed > self.order_timeout

    def _handle_timeout(self, order: Order):
        """处理超时订单"""
        logger.warning(f"订单超时: {order.order_id}")
        self.update_order_status(order.order_id, OrderStatus.EXPIRED, message="订单超时")

        if self._on_timeout:
            try:
                self._on_timeout(order)
            except Exception as e:
                logger.error(f"超时回调执行失败: {e}")

    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        with self._lock:
            return {
                'total_orders': self._stats['total_orders'],
                'active_orders': len(self._active_orders),
                'filled': self._stats.get('status_filled', 0),
                'canceled': self._stats.get('status_canceled', 0),
                'rejected': self._stats.get('status_rejected', 0),
                'expired': self._stats.get('status_expired', 0),
            }

    def clear_finished_orders(self, before: datetime = None):
        """清理已完结的订单"""
        with self._lock:
            if before is None:
                before = datetime.now() - timedelta(days=1)

            to_remove = []
            for order_id, order in self._orders.items():
                if order.is_finished and order.update_time and order.update_time < before:
                    to_remove.append(order_id)

            for order_id in to_remove:
                order = self._orders.pop(order_id)
                if order.entrust_no in self._entrust_map:
                    del self._entrust_map[order.entrust_no]

            logger.info(f"清理了 {len(to_remove)} 个已完结订单")
            return len(to_remove)
