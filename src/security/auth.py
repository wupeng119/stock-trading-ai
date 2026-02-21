"""
安全认证模块
提供JWT认证、请求频率限制、IP白名单等安全功能
"""

import os
import time
import hashlib
import secrets
from datetime import datetime, timedelta
from functools import wraps
from typing import Optional, Dict, List
import logging
import json
from pathlib import Path

from flask import request, jsonify, g
import jwt

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SecurityConfig:
    """安全配置"""
    # JWT配置
    SECRET_KEY = os.environ.get('JWT_SECRET_KEY', secrets.token_hex(32))
    TOKEN_EXPIRE_HOURS = 24
    ALGORITHM = 'HS256'

    # 频率限制配置
    RATE_LIMIT_REQUESTS = 100  # 每分钟最大请求数
    RATE_LIMIT_WINDOW = 60  # 时间窗口（秒）

    # IP白名单
    IP_WHITELIST_ENABLED = False
    IP_WHITELIST = ['127.0.0.1', 'localhost']

    # API密钥
    API_KEYS_FILE = 'config/api_keys.json'


class JWTAuth:
    """JWT认证管理"""

    def __init__(self, secret_key: str = None):
        self.secret_key = secret_key or SecurityConfig.SECRET_KEY
        self.algorithm = SecurityConfig.ALGORITHM

    def generate_token(self, user_id: str, extra_data: dict = None) -> str:
        """生成JWT令牌"""
        payload = {
            'user_id': user_id,
            'exp': datetime.utcnow() + timedelta(hours=SecurityConfig.TOKEN_EXPIRE_HOURS),
            'iat': datetime.utcnow(),
            'jti': secrets.token_hex(16)  # JWT ID
        }
        if extra_data:
            payload.update(extra_data)

        token = jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
        logger.info(f"Generated token for user: {user_id}")
        return token

    def verify_token(self, token: str) -> Optional[Dict]:
        """验证JWT令牌"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return payload
        except jwt.ExpiredSignatureError:
            logger.warning("Token expired")
            return None
        except jwt.InvalidTokenError as e:
            logger.warning(f"Invalid token: {e}")
            return None

    def refresh_token(self, token: str) -> Optional[str]:
        """刷新令牌"""
        payload = self.verify_token(token)
        if payload:
            return self.generate_token(payload['user_id'])
        return None


class RateLimiter:
    """请求频率限制器"""

    def __init__(self, max_requests: int = None, window: int = None):
        self.max_requests = max_requests or SecurityConfig.RATE_LIMIT_REQUESTS
        self.window = window or SecurityConfig.RATE_LIMIT_WINDOW
        self.requests = {}  # {ip: [(timestamp, count), ...]}

    def is_allowed(self, client_ip: str) -> bool:
        """检查是否允许请求"""
        now = time.time()

        # 清理过期记录
        if client_ip in self.requests:
            self.requests[client_ip] = [
                (ts, count) for ts, count in self.requests[client_ip]
                if now - ts < self.window
            ]

        # 计算当前窗口内的请求数
        if client_ip not in self.requests:
            self.requests[client_ip] = []

        total_requests = sum(count for _, count in self.requests[client_ip])

        if total_requests >= self.max_requests:
            logger.warning(f"Rate limit exceeded for IP: {client_ip}")
            return False

        # 记录请求
        self.requests[client_ip].append((now, 1))
        return True

    def get_remaining(self, client_ip: str) -> int:
        """获取剩余请求数"""
        now = time.time()
        if client_ip not in self.requests:
            return self.max_requests

        valid_requests = [
            count for ts, count in self.requests[client_ip]
            if now - ts < self.window
        ]
        return max(0, self.max_requests - sum(valid_requests))


class IPWhitelist:
    """IP白名单管理"""

    def __init__(self, enabled: bool = None, whitelist: List[str] = None):
        self.enabled = enabled if enabled is not None else SecurityConfig.IP_WHITELIST_ENABLED
        self.whitelist = set(whitelist or SecurityConfig.IP_WHITELIST)

    def add_ip(self, ip: str):
        """添加IP到白名单"""
        self.whitelist.add(ip)
        logger.info(f"Added IP to whitelist: {ip}")

    def remove_ip(self, ip: str):
        """从白名单移除IP"""
        self.whitelist.discard(ip)
        logger.info(f"Removed IP from whitelist: {ip}")

    def is_allowed(self, ip: str) -> bool:
        """检查IP是否在白名单中"""
        if not self.enabled:
            return True
        return ip in self.whitelist


class APIKeyManager:
    """API密钥管理"""

    def __init__(self, keys_file: str = None):
        self.keys_file = Path(keys_file or SecurityConfig.API_KEYS_FILE)
        self.keys = {}
        self._load_keys()

    def _load_keys(self):
        """加载API密钥"""
        if self.keys_file.exists():
            with open(self.keys_file, 'r') as f:
                self.keys = json.load(f)
            logger.info(f"Loaded {len(self.keys)} API keys")

    def _save_keys(self):
        """保存API密钥"""
        self.keys_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.keys_file, 'w') as f:
            json.dump(self.keys, f, indent=2)

    def generate_key(self, name: str, permissions: List[str] = None) -> str:
        """生成新的API密钥"""
        api_key = f"qts_{secrets.token_hex(24)}"
        key_hash = hashlib.sha256(api_key.encode()).hexdigest()

        self.keys[key_hash] = {
            'name': name,
            'permissions': permissions or ['read'],
            'created_at': datetime.now().isoformat(),
            'last_used': None
        }
        self._save_keys()

        logger.info(f"Generated API key for: {name}")
        return api_key

    def verify_key(self, api_key: str) -> Optional[Dict]:
        """验证API密钥"""
        key_hash = hashlib.sha256(api_key.encode()).hexdigest()
        if key_hash in self.keys:
            self.keys[key_hash]['last_used'] = datetime.now().isoformat()
            self._save_keys()
            return self.keys[key_hash]
        return None

    def revoke_key(self, api_key: str) -> bool:
        """撤销API密钥"""
        key_hash = hashlib.sha256(api_key.encode()).hexdigest()
        if key_hash in self.keys:
            del self.keys[key_hash]
            self._save_keys()
            logger.info("API key revoked")
            return True
        return False


# 全局实例
jwt_auth = JWTAuth()
rate_limiter = RateLimiter()
ip_whitelist = IPWhitelist()
api_key_manager = APIKeyManager()


# Flask装饰器
def require_auth(f):
    """需要JWT认证的装饰器"""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None

        # 从Header获取token
        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization']
            if auth_header.startswith('Bearer '):
                token = auth_header[7:]

        if not token:
            return jsonify({'error': 'Token required'}), 401

        payload = jwt_auth.verify_token(token)
        if not payload:
            return jsonify({'error': 'Invalid or expired token'}), 401

        g.user_id = payload['user_id']
        return f(*args, **kwargs)

    return decorated


def require_api_key(f):
    """需要API密钥的装饰器"""
    @wraps(f)
    def decorated(*args, **kwargs):
        api_key = request.headers.get('X-API-Key')

        if not api_key:
            return jsonify({'error': 'API key required'}), 401

        key_info = api_key_manager.verify_key(api_key)
        if not key_info:
            return jsonify({'error': 'Invalid API key'}), 401

        g.api_key_info = key_info
        return f(*args, **kwargs)

    return decorated


def rate_limit(f):
    """频率限制装饰器"""
    @wraps(f)
    def decorated(*args, **kwargs):
        client_ip = request.remote_addr

        if not rate_limiter.is_allowed(client_ip):
            return jsonify({
                'error': 'Rate limit exceeded',
                'retry_after': SecurityConfig.RATE_LIMIT_WINDOW
            }), 429

        return f(*args, **kwargs)

    return decorated


def check_ip_whitelist(f):
    """IP白名单检查装饰器"""
    @wraps(f)
    def decorated(*args, **kwargs):
        client_ip = request.remote_addr

        if not ip_whitelist.is_allowed(client_ip):
            logger.warning(f"IP not in whitelist: {client_ip}")
            return jsonify({'error': 'Access denied'}), 403

        return f(*args, **kwargs)

    return decorated


# 测试
if __name__ == '__main__':
    print("=" * 60)
    print("Security Module Test")
    print("=" * 60)

    # 测试JWT
    print("\n1. JWT Test:")
    token = jwt_auth.generate_token('test_user', {'role': 'admin'})
    print(f"   Token: {token[:50]}...")
    payload = jwt_auth.verify_token(token)
    print(f"   Payload: {payload}")

    # 测试API密钥
    print("\n2. API Key Test:")
    api_key = api_key_manager.generate_key('test_app', ['read', 'write'])
    print(f"   API Key: {api_key}")
    key_info = api_key_manager.verify_key(api_key)
    print(f"   Key Info: {key_info}")

    # 测试频率限制
    print("\n3. Rate Limiter Test:")
    for i in range(5):
        allowed = rate_limiter.is_allowed('127.0.0.1')
        remaining = rate_limiter.get_remaining('127.0.0.1')
        print(f"   Request {i+1}: allowed={allowed}, remaining={remaining}")

    print("\n" + "=" * 60)
    print("Security module ready!")
    print("=" * 60)
