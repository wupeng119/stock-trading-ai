"""
网络请求速率限制器
功能：控制请求频率，避免触发反爬虫机制
"""

import time
import threading
from collections import deque
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


class RateLimiter:
    """请求速率限制器"""

    def __init__(self, max_requests=10, time_window=60):
        """
        初始化速率限制器

        参数:
            max_requests: 时间窗口内最大请求数
            time_window: 时间窗口（秒）
        """
        self.max_requests = max_requests
        self.time_window = time_window
        self.requests = deque()
        self.lock = threading.Lock()

    def wait_if_needed(self):
        """如果需要，等待直到可以发送请求"""
        with self.lock:
            now = datetime.now()

            # 移除时间窗口外的请求记录
            while self.requests and (now - self.requests[0]) > timedelta(seconds=self.time_window):
                self.requests.popleft()

            # 如果达到限制，等待
            if len(self.requests) >= self.max_requests:
                oldest_request = self.requests[0]
                wait_time = (oldest_request + timedelta(seconds=self.time_window) - now).total_seconds()

                if wait_time > 0:
                    logger.info(f"达到速率限制，等待 {wait_time:.2f} 秒...")
                    time.sleep(wait_time + 0.1)  # 额外等待0.1秒确保安全

                    # 重新清理
                    now = datetime.now()
                    while self.requests and (now - self.requests[0]) > timedelta(seconds=self.time_window):
                        self.requests.popleft()

            # 记录本次请求
            self.requests.append(now)

    def __call__(self, func):
        """装饰器用法"""
        def wrapper(*args, **kwargs):
            self.wait_if_needed()
            return func(*args, **kwargs)
        return wrapper


class AdaptiveRateLimiter:
    """自适应速率限制器（根据失败率动态调整）"""

    def __init__(self, initial_rate=10, time_window=60, min_rate=2, max_rate=20):
        """
        初始化自适应速率限制器

        参数:
            initial_rate: 初始请求速率
            time_window: 时间窗口（秒）
            min_rate: 最小请求速率
            max_rate: 最大请求速率
        """
        self.current_rate = initial_rate
        self.time_window = time_window
        self.min_rate = min_rate
        self.max_rate = max_rate
        self.requests = deque()
        self.failures = deque()
        self.lock = threading.Lock()

    def wait_if_needed(self):
        """等待并自适应调整速率"""
        with self.lock:
            now = datetime.now()

            # 清理过期记录
            while self.requests and (now - self.requests[0]) > timedelta(seconds=self.time_window):
                self.requests.popleft()
            while self.failures and (now - self.failures[0]) > timedelta(seconds=self.time_window):
                self.failures.popleft()

            # 计算失败率
            if len(self.requests) > 0:
                failure_rate = len(self.failures) / len(self.requests)

                # 根据失败率调整速率
                if failure_rate > 0.3:  # 失败率超过30%
                    self.current_rate = max(self.min_rate, self.current_rate * 0.7)
                    logger.warning(f"失败率过高 ({failure_rate:.1%})，降低速率至 {self.current_rate:.1f} req/min")
                elif failure_rate < 0.1 and len(self.requests) >= self.current_rate:  # 失败率低于10%
                    self.current_rate = min(self.max_rate, self.current_rate * 1.2)
                    logger.info(f"失败率较低 ({failure_rate:.1%})，提高速率至 {self.current_rate:.1f} req/min")

            # 速率限制
            if len(self.requests) >= self.current_rate:
                oldest_request = self.requests[0]
                wait_time = (oldest_request + timedelta(seconds=self.time_window) - now).total_seconds()

                if wait_time > 0:
                    logger.info(f"速率限制，等待 {wait_time:.2f} 秒...")
                    time.sleep(wait_time + 0.1)

                    # 重新清理
                    now = datetime.now()
                    while self.requests and (now - self.requests[0]) > timedelta(seconds=self.time_window):
                        self.requests.popleft()

            # 记录请求
            self.requests.append(now)

    def record_failure(self):
        """记录失败的请求"""
        with self.lock:
            self.failures.append(datetime.now())

    def record_success(self):
        """记录成功的请求（可选）"""
        pass


# 全局速率限制器实例
# 默认：每分钟最多5个请求（更保守）
global_rate_limiter = RateLimiter(max_requests=5, time_window=60)

# 自适应速率限制器
adaptive_rate_limiter = AdaptiveRateLimiter(
    initial_rate=5,
    time_window=60,
    min_rate=2,
    max_rate=10
)


def rate_limited(limiter=None):
    """
    速率限制装饰器

    参数:
        limiter: 速率限制器实例，默认使用全局限制器
    """
    if limiter is None:
        limiter = global_rate_limiter

    def decorator(func):
        def wrapper(*args, **kwargs):
            limiter.wait_if_needed()
            try:
                result = func(*args, **kwargs)
                if hasattr(limiter, 'record_success'):
                    limiter.record_success()
                return result
            except Exception as e:
                if hasattr(limiter, 'record_failure'):
                    limiter.record_failure()
                raise e
        return wrapper
    return decorator


if __name__ == "__main__":
    # 测试代码
    logging.basicConfig(level=logging.INFO)

    print("测试速率限制器...")

    limiter = RateLimiter(max_requests=5, time_window=10)

    @rate_limited(limiter)
    def test_request(i):
        print(f"请求 {i} 在 {datetime.now().strftime('%H:%M:%S')}")
        return i

    # 发送10个请求，应该会触发速率限制
    for i in range(10):
        test_request(i)

    print("\n测试自适应速率限制器...")

    adaptive = AdaptiveRateLimiter(initial_rate=5, time_window=10)

    @rate_limited(adaptive)
    def test_adaptive_request(i):
        print(f"自适应请求 {i} 在 {datetime.now().strftime('%H:%M:%S')}")
        # 模拟部分失败
        if i % 3 == 0:
            adaptive.record_failure()
        return i

    for i in range(10):
        test_adaptive_request(i)
