"""
监控告警系统
提供系统监控、性能指标收集、告警通知功能
"""

import os
import time
import psutil
import threading
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable
from collections import deque
import json
from pathlib import Path

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MetricsCollector:
    """指标收集器"""

    def __init__(self, history_size: int = 1000):
        self.history_size = history_size
        self.metrics = {}  # {metric_name: deque of (timestamp, value)}
        self._lock = threading.Lock()

    def record(self, name: str, value: float, tags: Dict = None):
        """记录指标"""
        with self._lock:
            if name not in self.metrics:
                self.metrics[name] = deque(maxlen=self.history_size)

            self.metrics[name].append({
                'timestamp': datetime.now().isoformat(),
                'value': value,
                'tags': tags or {}
            })

    def get_latest(self, name: str) -> Optional[Dict]:
        """获取最新指标值"""
        with self._lock:
            if name in self.metrics and self.metrics[name]:
                return self.metrics[name][-1]
        return None

    def get_history(self, name: str, minutes: int = 60) -> List[Dict]:
        """获取历史指标"""
        with self._lock:
            if name not in self.metrics:
                return []

            cutoff = datetime.now() - timedelta(minutes=minutes)
            return [
                m for m in self.metrics[name]
                if datetime.fromisoformat(m['timestamp']) > cutoff
            ]

    def get_average(self, name: str, minutes: int = 5) -> Optional[float]:
        """获取平均值"""
        history = self.get_history(name, minutes)
        if not history:
            return None
        return sum(m['value'] for m in history) / len(history)

    def get_all_metrics(self) -> Dict:
        """获取所有指标的最新值"""
        result = {}
        with self._lock:
            for name, values in self.metrics.items():
                if values:
                    result[name] = values[-1]
        return result


class SystemMonitor:
    """系统监控器"""

    def __init__(self, collector: MetricsCollector = None, interval: int = 10):
        self.collector = collector or MetricsCollector()
        self.interval = interval
        self._running = False
        self._thread = None

    def start(self):
        """启动监控"""
        if self._running:
            return

        self._running = True
        self._thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._thread.start()
        logger.info("System monitor started")

    def stop(self):
        """停止监控"""
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
        logger.info("System monitor stopped")

    def _monitor_loop(self):
        """监控循环"""
        while self._running:
            try:
                self._collect_system_metrics()
            except Exception as e:
                logger.error(f"Error collecting metrics: {e}")
            time.sleep(self.interval)

    def _collect_system_metrics(self):
        """收集系统指标"""
        # CPU使用率
        cpu_percent = psutil.cpu_percent(interval=1)
        self.collector.record('system.cpu.percent', cpu_percent)

        # 内存使用
        memory = psutil.virtual_memory()
        self.collector.record('system.memory.percent', memory.percent)
        self.collector.record('system.memory.used_gb', memory.used / (1024**3))
        self.collector.record('system.memory.available_gb', memory.available / (1024**3))

        # 磁盘使用
        disk = psutil.disk_usage('/')
        self.collector.record('system.disk.percent', disk.percent)

        # 网络IO
        net_io = psutil.net_io_counters()
        self.collector.record('system.network.bytes_sent', net_io.bytes_sent)
        self.collector.record('system.network.bytes_recv', net_io.bytes_recv)

    def get_system_status(self) -> Dict:
        """获取系统状态"""
        return {
            'cpu_percent': self.collector.get_latest('system.cpu.percent'),
            'memory_percent': self.collector.get_latest('system.memory.percent'),
            'disk_percent': self.collector.get_latest('system.disk.percent'),
            'timestamp': datetime.now().isoformat()
        }


class AlertRule:
    """告警规则"""

    def __init__(self,
                 name: str,
                 metric: str,
                 condition: str,  # 'gt', 'lt', 'eq', 'gte', 'lte'
                 threshold: float,
                 duration_minutes: int = 1,
                 severity: str = 'warning'):  # 'info', 'warning', 'critical'
        self.name = name
        self.metric = metric
        self.condition = condition
        self.threshold = threshold
        self.duration_minutes = duration_minutes
        self.severity = severity
        self.triggered = False
        self.last_triggered = None

    def check(self, value: float) -> bool:
        """检查是否触发告警"""
        conditions = {
            'gt': lambda v, t: v > t,
            'lt': lambda v, t: v < t,
            'eq': lambda v, t: v == t,
            'gte': lambda v, t: v >= t,
            'lte': lambda v, t: v <= t
        }
        return conditions.get(self.condition, lambda v, t: False)(value, self.threshold)


class AlertManager:
    """告警管理器"""

    def __init__(self, collector: MetricsCollector):
        self.collector = collector
        self.rules: List[AlertRule] = []
        self.alerts: List[Dict] = []
        self.handlers: List[Callable] = []
        self._running = False
        self._thread = None

        # 默认规则
        self._add_default_rules()

    def _add_default_rules(self):
        """添加默认告警规则"""
        self.add_rule(AlertRule(
            name='High CPU Usage',
            metric='system.cpu.percent',
            condition='gt',
            threshold=90,
            severity='warning'
        ))
        self.add_rule(AlertRule(
            name='High Memory Usage',
            metric='system.memory.percent',
            condition='gt',
            threshold=85,
            severity='warning'
        ))
        self.add_rule(AlertRule(
            name='Critical Memory Usage',
            metric='system.memory.percent',
            condition='gt',
            threshold=95,
            severity='critical'
        ))
        self.add_rule(AlertRule(
            name='High Disk Usage',
            metric='system.disk.percent',
            condition='gt',
            threshold=90,
            severity='warning'
        ))

    def add_rule(self, rule: AlertRule):
        """添加告警规则"""
        self.rules.append(rule)
        logger.info(f"Added alert rule: {rule.name}")

    def add_handler(self, handler: Callable):
        """添加告警处理器"""
        self.handlers.append(handler)

    def start(self):
        """启动告警检查"""
        if self._running:
            return

        self._running = True
        self._thread = threading.Thread(target=self._check_loop, daemon=True)
        self._thread.start()
        logger.info("Alert manager started")

    def stop(self):
        """停止告警检查"""
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
        logger.info("Alert manager stopped")

    def _check_loop(self):
        """告警检查循环"""
        while self._running:
            try:
                self._check_rules()
            except Exception as e:
                logger.error(f"Error checking alerts: {e}")
            time.sleep(30)  # 每30秒检查一次

    def _check_rules(self):
        """检查所有规则"""
        for rule in self.rules:
            latest = self.collector.get_latest(rule.metric)
            if latest is None:
                continue

            value = latest['value']
            triggered = rule.check(value)

            if triggered and not rule.triggered:
                # 新触发的告警
                rule.triggered = True
                rule.last_triggered = datetime.now()
                self._fire_alert(rule, value)

            elif not triggered and rule.triggered:
                # 告警恢复
                rule.triggered = False
                self._fire_recovery(rule, value)

    def _fire_alert(self, rule: AlertRule, value: float):
        """触发告警"""
        alert = {
            'rule': rule.name,
            'metric': rule.metric,
            'value': value,
            'threshold': rule.threshold,
            'severity': rule.severity,
            'timestamp': datetime.now().isoformat(),
            'status': 'firing'
        }
        self.alerts.append(alert)
        logger.warning(f"ALERT [{rule.severity.upper()}]: {rule.name} - {rule.metric}={value} (threshold: {rule.threshold})")

        # 调用处理器
        for handler in self.handlers:
            try:
                handler(alert)
            except Exception as e:
                logger.error(f"Error in alert handler: {e}")

    def _fire_recovery(self, rule: AlertRule, value: float):
        """告警恢复"""
        recovery = {
            'rule': rule.name,
            'metric': rule.metric,
            'value': value,
            'timestamp': datetime.now().isoformat(),
            'status': 'resolved'
        }
        logger.info(f"RESOLVED: {rule.name} - {rule.metric}={value}")

    def get_active_alerts(self) -> List[Dict]:
        """获取活跃告警"""
        return [a for a in self.alerts if a.get('status') == 'firing']


class MonitoringService:
    """监控服务（整合所有监控功能）"""

    def __init__(self):
        self.collector = MetricsCollector()
        self.system_monitor = SystemMonitor(self.collector)
        self.alert_manager = AlertManager(self.collector)

        # 应用指标
        self.request_count = 0
        self.error_count = 0
        self.prediction_count = 0

    def start(self):
        """启动监控服务"""
        self.system_monitor.start()
        self.alert_manager.start()
        logger.info("Monitoring service started")

    def stop(self):
        """停止监控服务"""
        self.system_monitor.stop()
        self.alert_manager.stop()
        logger.info("Monitoring service stopped")

    def record_request(self, endpoint: str, duration_ms: float, status_code: int):
        """记录API请求"""
        self.request_count += 1
        self.collector.record('api.request.count', self.request_count)
        self.collector.record('api.request.duration_ms', duration_ms, {'endpoint': endpoint})
        self.collector.record('api.request.status', status_code, {'endpoint': endpoint})

        if status_code >= 400:
            self.error_count += 1
            self.collector.record('api.error.count', self.error_count)

    def record_prediction(self, stock_code: str, prediction: float, confidence: float):
        """记录预测"""
        self.prediction_count += 1
        self.collector.record('model.prediction.count', self.prediction_count)
        self.collector.record('model.prediction.confidence', confidence, {'stock': stock_code})

    def get_dashboard_data(self) -> Dict:
        """获取仪表板数据"""
        return {
            'system': self.system_monitor.get_system_status(),
            'api': {
                'total_requests': self.request_count,
                'total_errors': self.error_count,
                'error_rate': self.error_count / max(1, self.request_count) * 100
            },
            'model': {
                'total_predictions': self.prediction_count
            },
            'alerts': self.alert_manager.get_active_alerts(),
            'timestamp': datetime.now().isoformat()
        }

    def add_alert_handler(self, handler: Callable):
        """添加告警处理器"""
        self.alert_manager.add_handler(handler)


# 全局监控实例
_monitoring_service = None


def get_monitoring_service() -> MonitoringService:
    """获取监控服务实例"""
    global _monitoring_service
    if _monitoring_service is None:
        _monitoring_service = MonitoringService()
    return _monitoring_service


if __name__ == '__main__':
    # 测试监控服务
    service = get_monitoring_service()
    service.start()

    print("Monitoring service running...")
    print("Press Ctrl+C to stop")

    try:
        while True:
            time.sleep(5)
            data = service.get_dashboard_data()
            print(f"\nDashboard: {json.dumps(data, indent=2, default=str)}")
    except KeyboardInterrupt:
        service.stop()
        print("\nStopped")
