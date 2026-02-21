"""
下单频率限制器
防止短时间内发送过多订单，保护账户安全
优化：定期清理、内存限制
"""

import logging
import time
import threading
from typing import Dict, Optional
from datetime import datetime, timedelta
from collections import deque
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class FrequencyRule:
    """频率规则"""
    max_count: int          # 最大次数
    time_window: int        # 时间窗口（秒）
    description: str = ""   # 规则描述


class FrequencyLimiter:
    """
    下单频率限制器（优化版）

    功能：
    1. 限制每秒/每分钟/每日下单次数
    2. 限制单标的下单频率
    3. 限制撤单频率
    4. 支持自定义规则
    5. 定期清理过期记录
    """

    # 默认规则
    DEFAULT_RULES = {
        'order_per_second': FrequencyRule(2, 1, "每秒最多下单2次"),
        'order_per_minute': FrequencyRule(20, 60, "每分钟最多下单20次"),
        'order_per_day': FrequencyRule(500, 86400, "每日最多下单500次"),
        'cancel_per_minute': FrequencyRule(10, 60, "每分钟最多撤单10次"),
        'cancel_per_day': FrequencyRule(100, 86400, "每日最多撤单100次"),
        'symbol_per_minute': FrequencyRule(5, 60, "单标的每分钟最多下单5次"),
    }

    def __init__(self, rules: Dict[str, FrequencyRule] = None, cleanup_interval: int = 300):
        """
        初始化频率限制器

        Args:
            rules: 自定义规则，不提供则使用默认规则
            cleanup_interval: 清理间隔（秒）
        """
        self.rules = rules or self.DEFAULT_RULES.copy()
        self._lock = threading.RLock()
        self._cleanup_interval = cleanup_interval
        self._last_cleanup_time = time.time()

        # 记录时间戳队列（使用maxlen限制内存）
        self._order_times: deque = deque(maxlen=10000)
        self._cancel_times: deque = deque(maxlen=5000)
        self._symbol_times: Dict[str, deque] = {}

        # 统计信息
        self._blocked_count = 0
        self._total_checks = 0

    def _periodic_cleanup(self):
        """定期清理过期记录"""
        current_time = time.time()
        if current_time - self._last_cleanup_time < self._cleanup_interval:
            return

        # 清理主队列中的过期记录
        max_window = max(r.time_window for r in self.rules.values())
        self._clean_old_records(self._order_times, max_window)
        self._clean_old_records(self._cancel_times, max_window)

        # 清理空的symbol记录
        empty_symbols = [s for s, q in self._symbol_times.items() if not q]
        for symbol in empty_symbols:
            del self._symbol_times[symbol]

        self._last_cleanup_time = current_time

    def update_rule(self, rule_name: str, rule: FrequencyRule):
        """更新规则"""
        with self._lock:
            self.rules[rule_name] = rule
            logger.info(f"更新频率规则: {rule_name} -> {rule}")

    def _clean_old_records(self, records: deque, time_window: int):
        """清理过期记录"""
        cutoff = time.time() - time_window
        while records and records[0] < cutoff:
            records.popleft()

    def _check_limit(self, records: deque, rule: FrequencyRule) -> bool:
        """
        检查是否超过限制

        Returns:
            True: 未超限，可以继续
            False: 已超限，需要阻止
        """
        self._clean_old_records(records, rule.time_window)
        return len(records) < rule.max_count

    def can_place_order(self, symbol: str = None) -> tuple:
        """
        检查是否可以下单

        Args:
            symbol: 证券代码（可选，用于检查单标的频率）

        Returns:
            (can_order, reason): 是否可以下单，拒绝原因
        """
        with self._lock:
            self._periodic_cleanup()
            self._total_checks += 1

            # 检查每秒限制
            if 'order_per_second' in self.rules:
                rule = self.rules['order_per_second']
                if not self._check_limit(self._order_times, rule):
                    self._blocked_count += 1
                    return False, f"触发频率限制: {rule.description}"

            # 检查每分钟限制
            if 'order_per_minute' in self.rules:
                rule = self.rules['order_per_minute']
                if not self._check_limit(self._order_times, rule):
                    self._blocked_count += 1
                    return False, f"触发频率限制: {rule.description}"

            # 检查每日限制
            if 'order_per_day' in self.rules:
                rule = self.rules['order_per_day']
                if not self._check_limit(self._order_times, rule):
                    self._blocked_count += 1
                    return False, f"触发频率限制: {rule.description}"

            # 检查单标的限制
            if symbol and 'symbol_per_minute' in self.rules:
                rule = self.rules['symbol_per_minute']
                if symbol not in self._symbol_times:
                    self._symbol_times[symbol] = deque()
                if not self._check_limit(self._symbol_times[symbol], rule):
                    self._blocked_count += 1
                    return False, f"触发频率限制: {symbol} {rule.description}"

            return True, ""

    def record_order(self, symbol: str = None):
        """记录一次下单"""
        with self._lock:
            now = time.time()
            self._order_times.append(now)

            if symbol:
                if symbol not in self._symbol_times:
                    self._symbol_times[symbol] = deque()
                self._symbol_times[symbol].append(now)

    def can_cancel_order(self) -> tuple:
        """
        检查是否可以撤单

        Returns:
            (can_cancel, reason): 是否可以撤单，拒绝原因
        """
        with self._lock:
            self._total_checks += 1

            # 检查每分钟撤单限制
            if 'cancel_per_minute' in self.rules:
                rule = self.rules['cancel_per_minute']
                if not self._check_limit(self._cancel_times, rule):
                    self._blocked_count += 1
                    return False, f"触发频率限制: {rule.description}"

            # 检查每日撤单限制
            if 'cancel_per_day' in self.rules:
                rule = self.rules['cancel_per_day']
                if not self._check_limit(self._cancel_times, rule):
                    self._blocked_count += 1
                    return False, f"触发频率限制: {rule.description}"

            return True, ""

    def record_cancel(self):
        """记录一次撤单"""
        with self._lock:
            self._cancel_times.append(time.time())

    def get_wait_time(self, action: str = 'order') -> float:
        """
        获取需要等待的时间

        Args:
            action: 'order' 或 'cancel'

        Returns:
            需要等待的秒数，0表示无需等待
        """
        with self._lock:
            if action == 'order':
                records = self._order_times
                rule = self.rules.get('order_per_second')
            else:
                records = self._cancel_times
                rule = self.rules.get('cancel_per_minute')

            if not rule or not records:
                return 0

            self._clean_old_records(records, rule.time_window)

            if len(records) < rule.max_count:
                return 0

            # 计算最早记录过期的时间
            oldest = records[0]
            wait_time = oldest + rule.time_window - time.time()
            return max(0, wait_time)

    def wait_if_needed(self, symbol: str = None, action: str = 'order') -> bool:
        """
        如果需要则等待

        Args:
            symbol: 证券代码
            action: 'order' 或 'cancel'

        Returns:
            True: 等待后可以继续
            False: 等待超时或无法继续
        """
        max_wait = 30  # 最大等待30秒

        start_time = time.time()
        while time.time() - start_time < max_wait:
            if action == 'order':
                can_do, reason = self.can_place_order(symbol)
            else:
                can_do, reason = self.can_cancel_order()

            if can_do:
                return True

            wait_time = self.get_wait_time(action)
            if wait_time > 0:
                logger.debug(f"频率限制，等待 {wait_time:.1f} 秒")
                time.sleep(min(wait_time, 1))
            else:
                time.sleep(0.1)

        return False

    def get_stats(self) -> Dict:
        """获取统计信息"""
        with self._lock:
            return {
                'total_checks': self._total_checks,
                'blocked_count': self._blocked_count,
                'block_rate': self._blocked_count / max(1, self._total_checks),
                'recent_orders': len(self._order_times),
                'recent_cancels': len(self._cancel_times),
            }

    def reset(self):
        """重置所有记录"""
        with self._lock:
            self._order_times.clear()
            self._cancel_times.clear()
            self._symbol_times.clear()
            self._blocked_count = 0
            self._total_checks = 0
            logger.info("频率限制器已重置")

    def reset_daily(self):
        """每日重置（保留短期记录）"""
        with self._lock:
            # 只清理超过1小时的记录
            cutoff = time.time() - 3600
            while self._order_times and self._order_times[0] < cutoff:
                self._order_times.popleft()
            while self._cancel_times and self._cancel_times[0] < cutoff:
                self._cancel_times.popleft()

            for symbol in list(self._symbol_times.keys()):
                records = self._symbol_times[symbol]
                while records and records[0] < cutoff:
                    records.popleft()
                if not records:
                    del self._symbol_times[symbol]

            logger.info("频率限制器每日重置完成")
