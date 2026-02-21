"""
量化交易系统 - 配置加载器
从环境变量或 .env 文件加载敏感配置
"""

import os
from pathlib import Path


def load_env_file(env_path='.env'):
    """
    加载 .env 文件到环境变量

    参数:
        env_path: .env 文件路径
    """
    env_file = Path(__file__).parent / env_path

    if not env_file.exists():
        return False

    with open(env_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()

            # 跳过空行和注释
            if not line or line.startswith('#'):
                continue

            # 解析 KEY=VALUE
            if '=' in line:
                key, value = line.split('=', 1)
                key = key.strip()
                value = value.strip()

                # 只在环境变量不存在时设置
                if key and not os.getenv(key):
                    os.environ[key] = value

    return True


def get_config(key, default=''):
    """
    获取配置值（优先从环境变量读取）

    参数:
        key: 配置键名
        default: 默认值

    返回:
        str: 配置值
    """
    return os.getenv(key, default)


def get_config_int(key, default=0):
    """
    获取整数配置值

    参数:
        key: 配置键名
        default: 默认值

    返回:
        int: 配置值
    """
    value = os.getenv(key)
    if value is None:
        return default

    try:
        return int(value)
    except ValueError:
        return default


def get_config_bool(key, default=False):
    """
    获取布尔配置值

    参数:
        key: 配置键名
        default: 默认值

    返回:
        bool: 配置值
    """
    value = os.getenv(key)
    if value is None:
        return default

    return value.lower() in ('true', '1', 'yes', 'on')


def validate_sensitive_config():
    """
    验证敏感配置是否已设置

    返回:
        dict: 验证结果 {'valid': bool, 'missing': list, 'warnings': list}
    """
    result = {
        'valid': True,
        'missing': [],
        'warnings': []
    }

    # 必需的配置项
    required_configs = {
        'WECHAT_SENDKEY': '微信通知密钥',
    }

    # 可选但推荐的配置项
    optional_configs = {
        'TUSHARE_TOKEN': 'Tushare数据源Token',
        'EMAIL_PASSWORD': '邮件通知密码',
        'BROKER_ACCOUNT': '券商账户',
        'BROKER_PASSWORD': '券商密码',
    }

    # 检查必需配置
    for key, name in required_configs.items():
        value = get_config(key)
        if not value or value == 'your_sendkey_here' or value.startswith('your_'):
            result['missing'].append(f'{name} ({key})')
            result['valid'] = False

    # 检查可选配置
    for key, name in optional_configs.items():
        value = get_config(key)
        if not value or value.startswith('your_'):
            result['warnings'].append(f'{name} ({key}) 未配置，相关功能将不可用')

    return result


# 自动加载 .env 文件
load_env_file()


if __name__ == '__main__':
    import sys
    # 设置控制台输出编码为UTF-8
    if sys.platform == 'win32':
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

    print("=" * 60)
    print("配置加载器测试")
    print("=" * 60)

    # 测试加载
    loaded = load_env_file()
    status = "[OK] 成功" if loaded else "[FAIL] 未找到"
    print(f"\n.env 文件加载: {status}")

    # 验证配置
    print("\n配置验证:")
    result = validate_sensitive_config()

    if result['valid']:
        print("[OK] 所有必需配置已设置")
    else:
        print("[FAIL] 缺少必需配置:")
        for item in result['missing']:
            print(f"  - {item}")

    if result['warnings']:
        print("\n[WARN] 警告:")
        for warning in result['warnings']:
            print(f"  - {warning}")

    # 显示配置状态（隐藏敏感值）
    print("\n配置状态:")
    configs = [
        'WECHAT_SENDKEY',
        'TUSHARE_TOKEN',
        'EMAIL_PASSWORD',
        'BROKER_ACCOUNT',
        'BROKER_PASSWORD'
    ]

    for key in configs:
        value = get_config(key)
        if value and not value.startswith('your_'):
            # 只显示前6个字符
            masked = value[:6] + '...' if len(value) > 6 else '***'
            print(f"  {key}: {masked}")
        else:
            print(f"  {key}: 未配置")
