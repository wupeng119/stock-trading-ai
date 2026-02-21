"""
健康检查模块
提供系统健康状态监控和HTTP端点
"""

import logging
import threading
import time
from datetime import datetime
from typing import Dict, Any, Optional
from dataclasses import dataclass, asdict
from enum import Enum

logger = logging.getLogger(__name__)


class HealthStatus(Enum):
    """健康状态枚举"""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    CRITICAL = "critical"
    UNKNOWN = "unknown"


@dataclass
class ComponentHealth:
    """组件健康状态"""
    status: str
    message: str = ""
    last_check: str = ""
    details: Dict[str, Any] = None

    def __post_init__(self):
        if self.details is None:
            self.details = {}
        if not self.last_check:
            self.last_check = datetime.now().isoformat()


class HealthChecker:
    """
    系统健康检查器

    功能：
    1. 检查券商连接状态
    2. 检查系统资源
    3. 检查交易状态
    4. 提供健康检查端点
    """

    def __init__(self, engine=None):
        self.engine = engine
        self.start_time = datetime.now()
        self._last_check_time = None
        self._cached_status = None
        self._cache_ttl = 5  # 缓存5秒

    def set_engine(self, engine):
        """设置交易引擎"""
        self.engine = engine

    def get_health(self, use_cache: bool = True) -> Dict[str, Any]:
        """
        获取完整健康状态

        Args:
            use_cache: 是否使用缓存

        Returns:
            健康状态字典
        """
        now = time.time()

        # 使用缓存
        if use_cache and self._cached_status and self._last_check_time:
            if now - self._last_check_time < self._cache_ttl:
                return self._cached_status

        # 执行检查
        components = {
            'broker': self._check_broker(),
            'system': self._check_system(),
            'trading': self._check_trading(),
        }

        # 计算整体状态
        overall = self._calculate_overall_status(components)

        status = {
            'status': overall,
            'timestamp': datetime.now().isoformat(),
            'uptime_seconds': (datetime.now() - self.start_time).total_seconds(),
            'components': {k: asdict(v) if isinstance(v, ComponentHealth) else v
                          for k, v in components.items()}
        }

        # 更新缓存
        self._cached_status = status
        self._last_check_time = now

        return status

    def _calculate_overall_status(self, components: Dict[str, ComponentHealth]) -> str:
        """计算整体状态"""
        statuses = [c.status for c in components.values() if isinstance(c, ComponentHealth)]

        if all(s == HealthStatus.HEALTHY.value for s in statuses):
            return HealthStatus.HEALTHY.value
        elif any(s == HealthStatus.CRITICAL.value for s in statuses):
            return HealthStatus.CRITICAL.value
        elif any(s == HealthStatus.DEGRADED.value for s in statuses):
            return HealthStatus.DEGRADED.value
        else:
            return HealthStatus.UNKNOWN.value

    def _check_broker(self) -> ComponentHealth:
        """检查券商连接"""
        try:
            if not self.engine:
                return ComponentHealth(
                    status=HealthStatus.UNKNOWN.value,
                    message="Engine not initialized"
                )

            if self.engine.mode == 'simulation':
                return ComponentHealth(
                    status=HealthStatus.HEALTHY.value,
                    message="Simulation mode",
                    details={'mode': 'simulation'}
                )

            if self.engine.broker and self.engine.broker.is_connected():
                return ComponentHealth(
                    status=HealthStatus.HEALTHY.value,
                    message="Connected",
                    details={
                        'connected': True,
                        'broker_type': str(self.engine.broker.broker_type.value)
                    }
                )
            else:
                return ComponentHealth(
                    status=HealthStatus.CRITICAL.value,
                    message="Broker not connected",
                    details={'connected': False}
                )

        except Exception as e:
            return ComponentHealth(
                status=HealthStatus.CRITICAL.value,
                message=f"Check failed: {str(e)}"
            )

    def _check_system(self) -> ComponentHealth:
        """检查系统资源"""
        try:
            import psutil

            cpu_percent = psutil.cpu_percent(interval=0.1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')

            details = {
                'cpu_percent': cpu_percent,
                'memory_percent': memory.percent,
                'memory_available_gb': round(memory.available / (1024**3), 2),
                'disk_percent': disk.percent,
                'disk_free_gb': round(disk.free / (1024**3), 2)
            }

            # 判断状态
            if cpu_percent > 95 or memory.percent > 95 or disk.percent > 95:
                status = HealthStatus.CRITICAL.value
                message = "Resource critical"
            elif cpu_percent > 80 or memory.percent > 85 or disk.percent > 90:
                status = HealthStatus.DEGRADED.value
                message = "Resource warning"
            else:
                status = HealthStatus.HEALTHY.value
                message = "Resources OK"

            return ComponentHealth(status=status, message=message, details=details)

        except ImportError:
            return ComponentHealth(
                status=HealthStatus.UNKNOWN.value,
                message="psutil not installed"
            )
        except Exception as e:
            return ComponentHealth(
                status=HealthStatus.UNKNOWN.value,
                message=f"Check failed: {str(e)}"
            )

    def _check_trading(self) -> ComponentHealth:
        """检查交易状态"""
        try:
            if not self.engine:
                return ComponentHealth(
                    status=HealthStatus.UNKNOWN.value,
                    message="Engine not initialized"
                )

            account = self.engine.account_info
            positions = self.engine.positions
            active_orders = []

            if hasattr(self.engine, 'get_active_orders'):
                active_orders = self.engine.get_active_orders()

            details = {
                'is_running': self.engine.is_running,
                'mode': self.engine.mode,
                'total_value': account.get('total_value', 0),
                'cash': account.get('cash', 0),
                'positions_count': len(positions),
                'active_orders_count': len(active_orders),
                'trade_count': len(self.engine.trade_log)
            }

            if self.engine.is_running or self.engine.mode == 'simulation':
                return ComponentHealth(
                    status=HealthStatus.HEALTHY.value,
                    message="Trading active",
                    details=details
                )
            else:
                return ComponentHealth(
                    status=HealthStatus.DEGRADED.value,
                    message="Trading stopped",
                    details=details
                )

        except Exception as e:
            return ComponentHealth(
                status=HealthStatus.DEGRADED.value,
                message=f"Check failed: {str(e)}"
            )

    def is_healthy(self) -> bool:
        """快速健康检查"""
        status = self.get_health()
        return status['status'] in [HealthStatus.HEALTHY.value, HealthStatus.DEGRADED.value]

    def get_metrics(self) -> Dict[str, Any]:
        """获取性能指标"""
        metrics = {
            'timestamp': datetime.now().isoformat(),
            'uptime_seconds': (datetime.now() - self.start_time).total_seconds(),
        }

        if self.engine:
            metrics.update({
                'total_trades': len(self.engine.trade_log),
                'account_value': self.engine.account_info.get('total_value', 0),
                'positions_count': len(self.engine.positions),
            })

            if hasattr(self.engine, 'order_tracker'):
                stats = self.engine.order_tracker.get_stats()
                metrics['order_stats'] = stats

            if hasattr(self.engine, 'frequency_limiter'):
                stats = self.engine.frequency_limiter.get_stats()
                metrics['frequency_stats'] = stats

        return metrics


# 简单的HTTP健康检查服务器
class HealthCheckServer:
    """轻量级健康检查HTTP服务器"""

    def __init__(self, health_checker: HealthChecker, port: int = 8080):
        self.health_checker = health_checker
        self.port = port
        self._server = None
        self._thread = None

    def start(self):
        """启动健康检查服务器"""
        from http.server import HTTPServer, BaseHTTPRequestHandler
        import json

        checker = self.health_checker

        class HealthHandler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path == '/health':
                    status = checker.get_health()
                    code = 200 if status['status'] != 'critical' else 503
                    self._send_json(code, status)
                elif self.path == '/health/live':
                    self._send_json(200, {'status': 'alive'})
                elif self.path == '/health/ready':
                    if checker.is_healthy():
                        self._send_json(200, {'status': 'ready'})
                    else:
                        self._send_json(503, {'status': 'not ready'})
                elif self.path == '/metrics':
                    self._send_json(200, checker.get_metrics())
                else:
                    self._send_json(404, {'error': 'Not found'})

            def _send_json(self, code, data):
                self.send_response(code)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))

            def log_message(self, format, *args):
                pass  # 禁用默认日志

        self._server = HTTPServer(('0.0.0.0', self.port), HealthHandler)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        logger.info(f"健康检查服务器启动: http://0.0.0.0:{self.port}/health")

    def stop(self):
        """停止服务器"""
        if self._server:
            self._server.shutdown()
            logger.info("健康检查服务器已停止")


# 全局健康检查器实例
health_checker = HealthChecker()
