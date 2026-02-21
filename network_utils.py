"""
网络请求工具模块
功能：提供带重试机制和防反爬配置的网络请求功能
"""

import time
import random
import logging
from functools import wraps
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger(__name__)


class NetworkConfig:
    """网络请求配置"""

    # User-Agent池（模拟不同浏览器）
    USER_AGENTS = [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15',
    ]

    # 请求头配置
    HEADERS = {
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        'Accept-Encoding': 'gzip, deflate, br',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
        'Cache-Control': 'max-age=0',
    }

    # 重试配置
    MAX_RETRIES = 3
    BACKOFF_FACTOR = 1.0  # 重试延迟因子
    RETRY_STATUS_CODES = [429, 500, 502, 503, 504]  # 需要重试的HTTP状态码

    # 请求延迟配置（秒）
    MIN_DELAY = 1.0
    MAX_DELAY = 3.0

    # 超时配置（秒）
    CONNECT_TIMEOUT = 30
    READ_TIMEOUT = 60


def get_random_user_agent():
    """获取随机User-Agent"""
    return random.choice(NetworkConfig.USER_AGENTS)


def get_headers():
    """获取请求头（带随机User-Agent）"""
    headers = NetworkConfig.HEADERS.copy()
    headers['User-Agent'] = get_random_user_agent()
    return headers


def create_session_with_retry():
    """
    创建带重试机制的Session

    返回:
        requests.Session: 配置好的Session对象
    """
    session = requests.Session()

    # 配置重试策略
    retry_strategy = Retry(
        total=NetworkConfig.MAX_RETRIES,
        backoff_factor=NetworkConfig.BACKOFF_FACTOR,
        status_forcelist=NetworkConfig.RETRY_STATUS_CODES,
        allowed_methods=["HEAD", "GET", "OPTIONS", "POST"]
    )

    # 配置HTTP适配器
    adapter = HTTPAdapter(
        max_retries=retry_strategy,
        pool_connections=10,
        pool_maxsize=20
    )

    session.mount("http://", adapter)
    session.mount("https://", adapter)

    # 设置默认请求头
    session.headers.update(get_headers())

    return session


def retry_on_failure(max_retries=3, delay=1.0, backoff=2.0):
    """
    装饰器：为函数添加重试机制

    参数:
        max_retries: 最大重试次数
        delay: 初始延迟时间（秒）
        backoff: 延迟倍增因子
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            current_delay = delay
            last_exception = None

            for attempt in range(max_retries):
                try:
                    # 添加随机延迟，避免请求过于规律
                    if attempt > 0:
                        jitter = random.uniform(0, 0.5)  # 添加抖动
                        sleep_time = current_delay + jitter
                        logger.info(f"重试前等待 {sleep_time:.2f} 秒...")
                        time.sleep(sleep_time)
                        current_delay *= backoff

                    # 执行函数
                    result = func(*args, **kwargs)

                    # 成功后添加小延迟，避免请求过快
                    time.sleep(random.uniform(
                        NetworkConfig.MIN_DELAY,
                        NetworkConfig.MAX_DELAY
                    ))

                    return result

                except Exception as e:
                    last_exception = e
                    if attempt < max_retries - 1:
                        logger.warning(
                            f"{func.__name__} 失败 (尝试 {attempt + 1}/{max_retries}): {e}"
                        )
                    else:
                        logger.error(
                            f"{func.__name__} 失败 (已重试{max_retries}次): {e}"
                        )

            # 所有重试都失败
            if last_exception:
                raise last_exception

        return wrapper
    return decorator


def safe_request(url, method='GET', **kwargs):
    """
    安全的HTTP请求（带重试和防反爬）

    参数:
        url: 请求URL
        method: 请求方法
        **kwargs: 其他requests参数

    返回:
        requests.Response: 响应对象
    """
    session = create_session_with_retry()

    # 设置超时
    if 'timeout' not in kwargs:
        kwargs['timeout'] = (
            NetworkConfig.CONNECT_TIMEOUT,
            NetworkConfig.READ_TIMEOUT
        )

    # 添加随机延迟
    time.sleep(random.uniform(
        NetworkConfig.MIN_DELAY,
        NetworkConfig.MAX_DELAY
    ))

    try:
        if method.upper() == 'GET':
            response = session.get(url, **kwargs)
        elif method.upper() == 'POST':
            response = session.post(url, **kwargs)
        else:
            raise ValueError(f"不支持的HTTP方法: {method}")

        response.raise_for_status()
        return response

    except requests.exceptions.RequestException as e:
        logger.error(f"请求失败 {url}: {e}")
        raise


# 全局Session实例（可复用连接）
_global_session = None


def get_global_session():
    """获取全局Session实例"""
    global _global_session
    if _global_session is None:
        _global_session = create_session_with_retry()
    return _global_session


def patch_akshare():
    """
    为akshare添加防反爬配置
    注意：这是一个实验性功能，可能需要根据akshare版本调整
    """
    try:
        import akshare as ak

        # 尝试修改akshare的请求头
        if hasattr(ak, 'stock_zh_a_hist'):
            original_func = ak.stock_zh_a_hist

            @wraps(original_func)
            def wrapped_func(*args, **kwargs):
                # 添加延迟
                time.sleep(random.uniform(0.3, 0.8))
                try:
                    return original_func(*args, **kwargs)
                except Exception as e:
                    logger.warning(f"akshare请求失败: {e}")
                    raise

            ak.stock_zh_a_hist = wrapped_func
            logger.info("akshare防反爬配置已应用")

    except Exception as e:
        logger.warning(f"无法为akshare添加防反爬配置: {e}")


if __name__ == "__main__":
    # 测试代码
    logging.basicConfig(level=logging.INFO)

    print("测试网络工具模块...")
    print(f"随机User-Agent: {get_random_user_agent()}")

    # 测试Session创建
    session = create_session_with_retry()
    print(f"Session创建成功: {session}")

    # 应用akshare补丁
    patch_akshare()
    print("akshare补丁已应用")
