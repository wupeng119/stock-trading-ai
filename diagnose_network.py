"""
网络连接诊断工具
"""

import requests
import time

def test_network():
    """测试网络连接"""
    print("=" * 60)
    print("网络连接诊断")
    print("=" * 60)

    # 测试基本网络连接
    test_urls = [
        ("百度", "https://www.baidu.com"),
        ("东方财富", "http://quote.eastmoney.com"),
        ("新浪财经", "https://finance.sina.com.cn"),
    ]

    for name, url in test_urls:
        try:
            print(f"\n测试 {name} ({url})...")
            start = time.time()
            response = requests.get(url, timeout=10)
            elapsed = time.time() - start
            print(f"  状态码: {response.status_code}")
            print(f"  响应时间: {elapsed:.2f}秒")
            print(f"  [OK] 连接成功")
        except Exception as e:
            print(f"  [FAIL] 连接失败: {e}")

    # 测试akshare
    print("\n" + "=" * 60)
    print("测试 akshare 数据获取")
    print("=" * 60)

    try:
        import akshare as ak
        print("\n正在获取沪深300成分股...")
        start = time.time()
        df = ak.index_stock_cons(symbol="000300")
        elapsed = time.time() - start
        print(f"  获取成功: {len(df)} 只股票")
        print(f"  耗时: {elapsed:.2f}秒")
        print(f"  [OK] akshare工作正常")
    except Exception as e:
        print(f"  [FAIL] akshare失败: {e}")
        print("\n可能的原因:")
        print("  1. 网络连接不稳定")
        print("  2. 需要配置代理")
        print("  3. akshare服务器限制")
        print("\n建议:")
        print("  1. 检查网络连接")
        print("  2. 尝试使用VPN或代理")
        print("  3. 使用本地数据源")

if __name__ == "__main__":
    test_network()
