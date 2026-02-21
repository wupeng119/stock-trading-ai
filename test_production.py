"""
实盘验证脚本
测试生产环境API服务
"""

import sys
import time
import requests
import numpy as np
from datetime import datetime


API_BASE = "http://localhost:8000"


def test_health():
    """测试健康检查"""
    print("\n[1] 测试健康检查...")
    try:
        resp = requests.get(f"{API_BASE}/health", timeout=5)
        print(f"  状态码: {resp.status_code}")
        print(f"  响应: {resp.json()}")
        return resp.status_code == 200
    except Exception as e:
        print(f"  错误: {e}")
        return False


def test_login():
    """测试登录"""
    print("\n[2] 测试用户登录...")
    try:
        resp = requests.post(
            f"{API_BASE}/auth/login",
            json={"username": "admin", "password": "admin123"},
            timeout=5
        )
        print(f"  状态码: {resp.status_code}")
        if resp.status_code == 200:
            data = resp.json()
            print(f"  Token: {data['access_token'][:50]}...")
            return data['access_token']
        else:
            print(f"  错误: {resp.json()}")
            return None
    except Exception as e:
        print(f"  错误: {e}")
        return None


def test_predict(token: str):
    """测试单个预测"""
    print("\n[3] 测试单个预测...")
    try:
        features = np.random.randn(10).tolist()
        resp = requests.post(
            f"{API_BASE}/predict",
            json={"stock_code": "000001", "features": features},
            headers={"Authorization": f"Bearer {token}"},
            timeout=10
        )
        print(f"  状态码: {resp.status_code}")
        if resp.status_code == 200:
            data = resp.json()
            print(f"  股票: {data['stock_code']}")
            print(f"  预测值: {data['prediction']:.4f}")
            print(f"  置信度: {data['confidence']:.4f}")
            print(f"  信号: {data['signal']}")
            return True
        else:
            print(f"  错误: {resp.json()}")
            return False
    except Exception as e:
        print(f"  错误: {e}")
        return False


def test_batch_predict(token: str):
    """测试批量预测"""
    print("\n[4] 测试批量预测...")
    try:
        predictions = [
            {"stock_code": f"00000{i}", "features": np.random.randn(10).tolist()}
            for i in range(1, 6)
        ]
        resp = requests.post(
            f"{API_BASE}/predict/batch",
            json={"predictions": predictions},
            headers={"Authorization": f"Bearer {token}"},
            timeout=30
        )
        print(f"  状态码: {resp.status_code}")
        if resp.status_code == 200:
            data = resp.json()
            print(f"  预测数量: {data['count']}")
            for p in data['predictions']:
                print(f"    {p['stock_code']}: {p['prediction']:.4f} ({p['signal']})")
            return True
        else:
            print(f"  错误: {resp.json()}")
            return False
    except Exception as e:
        print(f"  错误: {e}")
        return False


def test_dashboard(token: str):
    """测试管理仪表板"""
    print("\n[5] 测试管理仪表板...")
    try:
        resp = requests.get(
            f"{API_BASE}/admin/dashboard",
            headers={"Authorization": f"Bearer {token}"},
            timeout=10
        )
        print(f"  状态码: {resp.status_code}")
        if resp.status_code == 200:
            data = resp.json()
            if 'system' in data:
                sys_data = data['system']
                print(f"  CPU: {sys_data.get('cpu_percent', {}).get('value', 'N/A')}%")
                print(f"  内存: {sys_data.get('memory_percent', {}).get('value', 'N/A')}%")
            if 'api' in data:
                api_data = data['api']
                print(f"  总请求: {api_data.get('total_requests', 0)}")
                print(f"  错误率: {api_data.get('error_rate', 0):.2f}%")
            return True
        else:
            print(f"  错误: {resp.json()}")
            return False
    except Exception as e:
        print(f"  错误: {e}")
        return False


def test_rate_limit(token: str):
    """测试限流"""
    print("\n[6] 测试限流...")
    try:
        success_count = 0
        limited_count = 0

        for i in range(120):
            resp = requests.get(f"{API_BASE}/health", timeout=2)
            if resp.status_code == 200:
                success_count += 1
            elif resp.status_code == 429:
                limited_count += 1
                break

        print(f"  成功请求: {success_count}")
        print(f"  被限流: {limited_count > 0}")
        return True
    except Exception as e:
        print(f"  错误: {e}")
        return False


def run_all_tests():
    """运行所有测试"""
    print("=" * 60)
    print("量化交易系统 - 实盘验证测试")
    print(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"API地址: {API_BASE}")
    print("=" * 60)

    results = {}

    # 健康检查
    results['health'] = test_health()

    if not results['health']:
        print("\n[ERROR] 服务未启动，请先运行:")
        print("  cd quant_trading_pdf")
        print("  python -m uvicorn src.api.production_server:app --reload")
        return results

    # 登录
    token = test_login()
    results['login'] = token is not None

    if token:
        # 预测测试
        results['predict'] = test_predict(token)
        results['batch_predict'] = test_batch_predict(token)
        results['dashboard'] = test_dashboard(token)
        results['rate_limit'] = test_rate_limit(token)

    # 汇总
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    for name, passed in results.items():
        status = "PASS" if passed else "FAIL"
        print(f"  {name}: {status}")

    passed_count = sum(1 for v in results.values() if v)
    total_count = len(results)
    print(f"\n总计: {passed_count}/{total_count} 通过")

    return results


if __name__ == "__main__":
    run_all_tests()
