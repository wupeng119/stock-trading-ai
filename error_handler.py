"""
量化交易系统 - 错误处理和重试机制模块
提供统一的错误处理、重试、降级等功能
"""

import time
import logging
import functools
from typing import Callable, Any, Optional, Tuple, Type
from datetime import datetime

logger = logging.getLogger(__name__)


class RetryConfig:
    """重试配置类"""

    def __init__(
        self,
        max_retries: int = 3,
        initial_delay: float = 1.0,
        max_delay: float = 60.0,
        exponential_base: float = 2.0,
        jitter: bool = True
    ):
        """
        初始化重试配置

        参数:
            max_retries: 最大重试次数
            initial_delay: 初始延迟（秒）
            max_delay: 最大延迟（秒）
            exponential_base: 指数退避基数
            jitter: 是否添加随机抖动
        """
        self.max_retries = max_retries
        self.initial_delay = initial_delay
        self.max_delay = max_delay
        self.exponential_base = exponential_base
        self.jitter = jitter

    def get_delay(self, attempt: int) -> float:
        """
        计算延迟时间（指数退避）

        参数:
            attempt: 当前尝试次数（从0开始）

        返回:
            float: 延迟时间（秒）
        """
        delay = min(
            self.initial_delay * (self.exponential_base ** attempt),
            self.max_delay
        )

        # 添加随机抖动（避免雷鸣羊群效应）
        if self.jitter:
            import random
            delay = delay * (0.5 + random.random())

        return delay


class RetryableError(Exception):
    """可重试的错误"""
    pass


class NonRetryableError(Exception):
    """不可重试的错误"""
    pass


def retry_on_exception(
    config: Optional[RetryConfig] = None,
    exceptions: Tuple[Type[Exception], ...] = (Exception,),
    on_retry: Optional[Callable[[Exception, int], None]] = None,
    on_failure: Optional[Callable[[Exception], Any]] = None,
    fallback_value: Any = None
):
    """
    装饰器：在异常时自动重试

    参数:
        config: 重试配置（默认使用默认配置）
        exceptions: 需要重试的异常类型元组
        on_retry: 重试时的回调函数 (exception, attempt) -> None
        on_failure: 最终失败时的回调函数 (exception) -> Any
        fallback_value: 失败时的降级返回值

    示例:
        @retry_on_exception(
            config=RetryConfig(max_retries=3),
            exceptions=(ConnectionError, TimeoutError)
        )
        def fetch_data():
            # 可能失败的操作
            pass
    """
    if config is None:
        config = RetryConfig()

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None

            for attempt in range(config.max_retries + 1):
                try:
                    return func(*args, **kwargs)

                except NonRetryableError as e:
                    # 不可重试的错误，直接抛出
                    logger.error(f"{func.__name__} 遇到不可重试错误: {e}")
                    if on_failure:
                        return on_failure(e)
                    if fallback_value is not None:
                        return fallback_value
                    raise

                except exceptions as e:
                    last_exception = e

                    if attempt < config.max_retries:
                        delay = config.get_delay(attempt)
                        logger.warning(
                            f"{func.__name__} 失败 (尝试 {attempt + 1}/{config.max_retries + 1}): {e}. "
                            f"将在 {delay:.2f} 秒后重试..."
                        )

                        # 调用重试回调
                        if on_retry:
                            on_retry(e, attempt)

                        time.sleep(delay)
                    else:
                        logger.error(
                            f"{func.__name__} 在 {config.max_retries + 1} 次尝试后仍然失败: {e}"
                        )

                except Exception as e:
                    # 未预期的异常，不重试
                    logger.error(f"{func.__name__} 遇到未预期的异常: {e}", exc_info=True)
                    if on_failure:
                        return on_failure(e)
                    if fallback_value is not None:
                        return fallback_value
                    raise

            # 所有重试都失败
            if on_failure:
                return on_failure(last_exception)

            if fallback_value is not None:
                logger.warning(f"{func.__name__} 使用降级值: {fallback_value}")
                return fallback_value

            raise last_exception

        return wrapper
    return decorator


def safe_execute(
    func: Callable,
    *args,
    default_value: Any = None,
    error_message: str = "操作失败",
    log_traceback: bool = True,
    **kwargs
) -> Tuple[bool, Any]:
    """
    安全执行函数，捕获所有异常

    参数:
        func: 要执行的函数
        *args: 函数参数
        default_value: 失败时的默认返回值
        error_message: 错误日志消息
        log_traceback: 是否记录完整堆栈
        **kwargs: 函数关键字参数

    返回:
        tuple: (是否成功, 返回值或默认值)

    示例:
        success, data = safe_execute(
            fetch_data,
            symbol='510300',
            default_value=None,
            error_message="数据获取失败"
        )
        if success:
            print(f"获取到数据: {data}")
        else:
            print("使用默认值")
    """
    try:
        result = func(*args, **kwargs)
        return True, result
    except Exception as e:
        if log_traceback:
            logger.error(f"{error_message}: {e}", exc_info=True)
        else:
            logger.error(f"{error_message}: {e}")
        return False, default_value


class CircuitBreaker:
    """
    熔断器模式实现
    当错误率超过阈值时，暂时停止调用，避免雪崩效应
    """

    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
        expected_exception: Type[Exception] = Exception
    ):
        """
        初始化熔断器

        参数:
            failure_threshold: 失败次数阈值
            recovery_timeout: 恢复超时时间（秒）
            expected_exception: 预期的异常类型
        """
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.expected_exception = expected_exception

        self.failure_count = 0
        self.last_failure_time = None
        self.state = 'closed'  # closed, open, half_open

    def call(self, func: Callable, *args, **kwargs) -> Any:
        """
        通过熔断器调用函数

        参数:
            func: 要调用的函数
            *args: 函数参数
            **kwargs: 函数关键字参数

        返回:
            函数返回值

        异常:
            Exception: 如果熔断器打开，抛出异常
        """
        if self.state == 'open':
            # 检查是否可以尝试恢复
            if self.last_failure_time and \
               (time.time() - self.last_failure_time) > self.recovery_timeout:
                self.state = 'half_open'
                logger.info("熔断器进入半开状态，尝试恢复")
            else:
                raise Exception("熔断器已打开，拒绝调用")

        try:
            result = func(*args, **kwargs)

            # 调用成功，重置计数
            if self.state == 'half_open':
                self.state = 'closed'
                self.failure_count = 0
                logger.info("熔断器已关闭，恢复正常")

            return result

        except self.expected_exception as e:
            self.failure_count += 1
            self.last_failure_time = time.time()

            if self.failure_count >= self.failure_threshold:
                self.state = 'open'
                logger.error(
                    f"熔断器已打开（失败次数: {self.failure_count}），"
                    f"将在 {self.recovery_timeout} 秒后尝试恢复"
                )

            raise


def circuit_breaker(
    failure_threshold: int = 5,
    recovery_timeout: float = 60.0,
    expected_exception: Type[Exception] = Exception
):
    """
    熔断器装饰器

    参数:
        failure_threshold: 失败次数阈值
        recovery_timeout: 恢复超时时间（秒）
        expected_exception: 预期的异常类型

    示例:
        @circuit_breaker(failure_threshold=3, recovery_timeout=30)
        def fetch_data():
            # 可能失败的操作
            pass
    """
    breaker = CircuitBreaker(failure_threshold, recovery_timeout, expected_exception)

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            return breaker.call(func, *args, **kwargs)
        return wrapper
    return decorator


class ErrorHandler:
    """
    统一错误处理器
    提供错误分类、记录、通知等功能
    """

    def __init__(self, enable_notification: bool = False):
        """
        初始化错误处理器

        参数:
            enable_notification: 是否启用错误通知
        """
        self.enable_notification = enable_notification
        self.error_counts = {}
        self.last_errors = {}

    def handle_error(
        self,
        error: Exception,
        context: str = "",
        severity: str = "ERROR",
        notify: bool = False
    ):
        """
        处理错误

        参数:
            error: 异常对象
            context: 错误上下文
            severity: 严重程度 (DEBUG, INFO, WARNING, ERROR, CRITICAL)
            notify: 是否发送通知
        """
        error_type = type(error).__name__
        error_message = str(error)

        # 记录错误次数
        if error_type not in self.error_counts:
            self.error_counts[error_type] = 0
        self.error_counts[error_type] += 1

        # 记录最后一次错误
        self.last_errors[error_type] = {
            'message': error_message,
            'context': context,
            'time': datetime.now(),
            'count': self.error_counts[error_type]
        }

        # 记录日志
        log_message = f"[{context}] {error_type}: {error_message}"
        if severity == "CRITICAL":
            logger.critical(log_message, exc_info=True)
        elif severity == "ERROR":
            logger.error(log_message, exc_info=True)
        elif severity == "WARNING":
            logger.warning(log_message)
        else:
            logger.info(log_message)

        # 发送通知（如果启用）
        if notify and self.enable_notification:
            self._send_notification(error_type, error_message, context, severity)

    def _send_notification(
        self,
        error_type: str,
        error_message: str,
        context: str,
        severity: str
    ):
        """
        发送错误通知

        参数:
            error_type: 错误类型
            error_message: 错误消息
            context: 错误上下文
            severity: 严重程度
        """
        try:
            import config
            if config.ENABLE_NOTIFICATIONS:
                from notifier import NotificationManager

                notifier = NotificationManager()
                title = f"[{severity}] {error_type}"
                message = f"上下文: {context}\n错误: {error_message}"

                notifier.send(title, message, level=severity)
        except Exception as e:
            logger.error(f"发送错误通知失败: {e}")

    def get_error_summary(self) -> dict:
        """
        获取错误摘要

        返回:
            dict: 错误统计信息
        """
        return {
            'total_errors': sum(self.error_counts.values()),
            'error_types': len(self.error_counts),
            'error_counts': self.error_counts.copy(),
            'last_errors': self.last_errors.copy()
        }


# 全局错误处理器实例
_global_error_handler = None


def get_error_handler() -> ErrorHandler:
    """获取全局错误处理器"""
    global _global_error_handler
    if _global_error_handler is None:
        try:
            import config
            _global_error_handler = ErrorHandler(
                enable_notification=config.ENABLE_NOTIFICATIONS
            )
        except:
            _global_error_handler = ErrorHandler(enable_notification=False)
    return _global_error_handler


# 便捷函数
def handle_error(error: Exception, context: str = "", severity: str = "ERROR", notify: bool = False):
    """便捷的错误处理函数"""
    handler = get_error_handler()
    handler.handle_error(error, context, severity, notify)


if __name__ == '__main__':
    import sys
    # 设置控制台输出编码为UTF-8
    if sys.platform == 'win32':
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

    # 测试代码
    print("=" * 60)
    print("错误处理和重试机制测试")
    print("=" * 60)

    # 测试1: 重试机制
    print("\n[测试1] 重试机制")

    attempt_count = [0]

    @retry_on_exception(
        config=RetryConfig(max_retries=3, initial_delay=0.5),
        exceptions=(ValueError,)
    )
    def flaky_function():
        attempt_count[0] += 1
        print(f"  尝试 {attempt_count[0]}")
        if attempt_count[0] < 3:
            raise ValueError("模拟失败")
        return "成功"

    try:
        result = flaky_function()
        print(f"  结果: {result}")
    except Exception as e:
        print(f"  最终失败: {e}")

    # 测试2: 安全执行
    print("\n[测试2] 安全执行")

    def risky_function():
        raise RuntimeError("模拟错误")

    success, result = safe_execute(
        risky_function,
        default_value="默认值",
        error_message="操作失败",
        log_traceback=False
    )
    print(f"  成功: {success}, 结果: {result}")

    # 测试3: 错误处理器
    print("\n[测试3] 错误处理器")

    handler = ErrorHandler()
    handler.handle_error(ValueError("测试错误1"), context="测试模块", severity="WARNING")
    handler.handle_error(TypeError("测试错误2"), context="测试模块", severity="ERROR")
    handler.handle_error(ValueError("测试错误3"), context="测试模块", severity="ERROR")

    summary = handler.get_error_summary()
    print(f"  总错误数: {summary['total_errors']}")
    print(f"  错误类型数: {summary['error_types']}")
    print(f"  错误统计: {summary['error_counts']}")

    print("\n[OK] 测试完成")
