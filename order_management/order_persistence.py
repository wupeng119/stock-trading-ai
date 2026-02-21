"""
订单持久化模块
将订单数据保存到JSON文件，支持恢复和查询
优化：添加写入缓冲、LRU缓存、异步持久化
"""

import json
import os
import logging
from typing import Dict, List, Optional
from datetime import datetime, date
from pathlib import Path
import threading
import shutil
from collections import OrderedDict

from .order import Order, OrderStatus

logger = logging.getLogger(__name__)


class OrderPersistence:
    """
    订单持久化管理器（优化版）

    功能：
    1. 保存订单到JSON文件
    2. 按日期组织订单文件
    3. 支持订单恢复
    4. 支持历史查询
    5. LRU缓存限制内存
    6. 异步写入提升性能
    """

    def __init__(self, data_dir: str = None, max_cache_size: int = 5000, buffer_size: int = 50):
        """
        初始化持久化管理器

        Args:
            data_dir: 数据目录
            max_cache_size: 最大缓存订单数
            buffer_size: 写入缓冲大小
        """
        if data_dir is None:
            data_dir = os.path.join(os.path.dirname(__file__), '..', 'data', 'orders')

        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

        self._lock = threading.RLock()

        # LRU缓存
        self._cache: OrderedDict[str, Order] = OrderedDict()
        self._max_cache_size = max_cache_size

        # 写入缓冲
        self._write_buffer: Dict[date, List[Order]] = {}
        self._buffer_size = buffer_size
        self._flush_thread: Optional[threading.Thread] = None
        self._flush_lock = threading.Lock()

        logger.info(f"订单持久化目录: {self.data_dir}")

    def _add_to_cache(self, order: Order):
        """添加到LRU缓存"""
        # 移动到末尾（最近使用）
        if order.order_id in self._cache:
            self._cache.move_to_end(order.order_id)
        else:
            self._cache[order.order_id] = order

        # 超过限制时移除最旧的
        while len(self._cache) > self._max_cache_size:
            self._cache.popitem(last=False)

    def _get_from_cache(self, order_id: str) -> Optional[Order]:
        """从缓存获取并更新LRU"""
        if order_id in self._cache:
            self._cache.move_to_end(order_id)
            return self._cache[order_id]
        return None

    def _get_date_file(self, dt: date = None) -> Path:
        """获取指定日期的订单文件路径"""
        if dt is None:
            dt = date.today()
        return self.data_dir / f"orders_{dt.strftime('%Y%m%d')}.json"

    def _load_date_orders(self, dt: date = None) -> Dict[str, dict]:
        """加载指定日期的订单数据"""
        file_path = self._get_date_file(dt)
        if not file_path.exists():
            return {}

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"加载订单文件失败 {file_path}: {e}")
            return {}

    def _save_date_orders(self, orders: Dict[str, dict], dt: date = None) -> bool:
        """保存订单数据到指定日期文件"""
        file_path = self._get_date_file(dt)

        try:
            # 先写入临时文件，再重命名（原子操作）
            temp_file = file_path.with_suffix('.tmp')
            with open(temp_file, 'w', encoding='utf-8') as f:
                json.dump(orders, f, ensure_ascii=False, indent=2)

            shutil.move(str(temp_file), str(file_path))
            return True

        except Exception as e:
            logger.error(f"保存订单文件失败 {file_path}: {e}")
            return False

    def save_order(self, order: Order) -> bool:
        """
        保存单个订单（优化版：使用缓冲）

        Args:
            order: 订单对象

        Returns:
            是否保存成功
        """
        with self._lock:
            dt = order.create_time.date()

            # 添加到写入缓冲
            if dt not in self._write_buffer:
                self._write_buffer[dt] = []
            self._write_buffer[dt].append(order)

            # 更新缓存
            self._add_to_cache(order)

            # 缓冲满时异步刷新
            total_buffered = sum(len(v) for v in self._write_buffer.values())
            if total_buffered >= self._buffer_size:
                self._flush_async()

            return True

    def _flush_async(self):
        """异步刷新缓冲到磁盘"""
        with self._flush_lock:
            if self._flush_thread and self._flush_thread.is_alive():
                return
            self._flush_thread = threading.Thread(target=self._do_flush, daemon=True)
            self._flush_thread.start()

    def _do_flush(self):
        """执行刷新操作"""
        with self._lock:
            if not self._write_buffer:
                return

            buffer_copy = self._write_buffer.copy()
            self._write_buffer.clear()

        for dt, orders in buffer_copy.items():
            try:
                existing = self._load_date_orders(dt)
                for order in orders:
                    existing[order.order_id] = order.to_dict()
                self._save_date_orders(existing, dt)
                logger.debug(f"刷新 {len(orders)} 个订单到 {dt}")
            except Exception as e:
                logger.error(f"刷新订单失败: {e}")

    def flush(self):
        """强制刷新缓冲（同步）"""
        self._do_flush()

    def save_orders(self, orders: List[Order]) -> int:
        """
        批量保存订单

        Args:
            orders: 订单列表

        Returns:
            成功保存的数量
        """
        if not orders:
            return 0

        with self._lock:
            # 按日期分组
            date_orders: Dict[date, Dict[str, dict]] = {}
            for order in orders:
                dt = order.create_time.date()
                if dt not in date_orders:
                    date_orders[dt] = self._load_date_orders(dt)
                date_orders[dt][order.order_id] = order.to_dict()
                self._add_to_cache(order)

            # 保存各日期文件
            saved = 0
            for dt, order_dict in date_orders.items():
                if self._save_date_orders(order_dict, dt):
                    saved += len([o for o in orders if o.create_time.date() == dt])

            logger.info(f"批量保存订单: {saved}/{len(orders)}")
            return saved

    def load_order(self, order_id: str, dt: date = None) -> Optional[Order]:
        """
        加载单个订单

        Args:
            order_id: 订单ID
            dt: 订单日期（可选，不提供则搜索最近7天）

        Returns:
            订单对象，不存在返回None
        """
        # 先查缓存
        cached = self._get_from_cache(order_id)
        if cached:
            return cached

        with self._lock:
            if dt:
                orders = self._load_date_orders(dt)
                if order_id in orders:
                    order = Order.from_dict(orders[order_id])
                    self._add_to_cache(order)
                    return order
            else:
                # 搜索最近7天
                from datetime import timedelta
                for i in range(7):
                    search_date = date.today() - timedelta(days=i)
                    orders = self._load_date_orders(search_date)
                    if order_id in orders:
                        order = Order.from_dict(orders[order_id])
                        self._add_to_cache(order)
                        return order

        return None

    def load_today_orders(self) -> List[Order]:
        """加载今日所有订单"""
        return self.load_orders_by_date(date.today())

    def load_orders_by_date(self, dt: date) -> List[Order]:
        """
        加载指定日期的所有订单

        Args:
            dt: 日期

        Returns:
            订单列表
        """
        with self._lock:
            orders_dict = self._load_date_orders(dt)
            orders = []
            for order_data in orders_dict.values():
                try:
                    order = Order.from_dict(order_data)
                    orders.append(order)
                    self._add_to_cache(order)
                except Exception as e:
                    logger.error(f"解析订单失败: {e}")

            return orders

    def load_active_orders(self, dt: date = None) -> List[Order]:
        """
        加载活跃订单（未完结的订单）

        Args:
            dt: 日期，默认今天

        Returns:
            活跃订单列表
        """
        orders = self.load_orders_by_date(dt or date.today())
        return [o for o in orders if o.is_active]

    def load_orders_by_status(self, status: OrderStatus, dt: date = None) -> List[Order]:
        """
        按状态加载订单

        Args:
            status: 订单状态
            dt: 日期，默认今天

        Returns:
            订单列表
        """
        orders = self.load_orders_by_date(dt or date.today())
        return [o for o in orders if o.status == status]

    def load_orders_by_symbol(self, symbol: str, dt: date = None) -> List[Order]:
        """
        按标的加载订单

        Args:
            symbol: 证券代码
            dt: 日期，默认今天

        Returns:
            订单列表
        """
        orders = self.load_orders_by_date(dt or date.today())
        return [o for o in orders if o.symbol == symbol]

    def delete_order(self, order_id: str, dt: date = None) -> bool:
        """
        删除订单

        Args:
            order_id: 订单ID
            dt: 订单日期

        Returns:
            是否删除成功
        """
        with self._lock:
            if dt is None:
                # 从缓存获取日期
                if order_id in self._cache:
                    dt = self._cache[order_id].create_time.date()
                else:
                    dt = date.today()

            orders = self._load_date_orders(dt)
            if order_id in orders:
                del orders[order_id]
                self._cache.pop(order_id, None)
                return self._save_date_orders(orders, dt)

        return False

    def get_statistics(self, dt: date = None) -> Dict:
        """
        获取订单统计信息

        Args:
            dt: 日期，默认今天

        Returns:
            统计信息字典
        """
        orders = self.load_orders_by_date(dt or date.today())

        stats = {
            'total': len(orders),
            'by_status': {},
            'by_side': {'buy': 0, 'sell': 0},
            'filled_amount': 0.0,
            'filled_quantity': 0
        }

        for order in orders:
            # 按状态统计
            status = order.status.value
            stats['by_status'][status] = stats['by_status'].get(status, 0) + 1

            # 按方向统计
            stats['by_side'][order.side.value] += 1

            # 成交统计
            stats['filled_amount'] += order.filled_amount
            stats['filled_quantity'] += order.filled_quantity

        return stats

    def cleanup_old_orders(self, days: int = 30) -> int:
        """
        清理旧订单文件

        Args:
            days: 保留天数

        Returns:
            删除的文件数
        """
        deleted = 0
        cutoff = date.today()

        for file_path in self.data_dir.glob("orders_*.json"):
            try:
                # 从文件名解析日期
                date_str = file_path.stem.replace("orders_", "")
                file_date = datetime.strptime(date_str, "%Y%m%d").date()

                if (cutoff - file_date).days > days:
                    file_path.unlink()
                    deleted += 1
                    logger.info(f"删除旧订单文件: {file_path}")

            except Exception as e:
                logger.error(f"清理文件失败 {file_path}: {e}")

        return deleted

    def export_to_csv(self, output_path: str, start_date: date = None, end_date: date = None) -> bool:
        """
        导出订单到CSV

        Args:
            output_path: 输出文件路径
            start_date: 开始日期
            end_date: 结束日期

        Returns:
            是否导出成功
        """
        try:
            import csv

            if start_date is None:
                start_date = date.today()
            if end_date is None:
                end_date = date.today()

            all_orders = []
            current = start_date
            while current <= end_date:
                all_orders.extend(self.load_orders_by_date(current))
                # 下一天
                current = date(current.year, current.month, current.day + 1)

            if not all_orders:
                logger.warning("没有订单可导出")
                return False

            # 写入CSV
            fieldnames = [
                'order_id', 'entrust_no', 'symbol', 'side', 'order_type',
                'quantity', 'price', 'status', 'filled_quantity', 'filled_price',
                'filled_amount', 'create_time', 'fill_time', 'message'
            ]

            with open(output_path, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()

                for order in all_orders:
                    row = order.to_dict()
                    writer.writerow({k: row.get(k, '') for k in fieldnames})

            logger.info(f"导出 {len(all_orders)} 条订单到 {output_path}")
            return True

        except Exception as e:
            logger.error(f"导出CSV失败: {e}")
            return False
