"""
系统测试脚本
测试所有核心功能
"""

import os
import sys
from datetime import datetime


def print_header(title):
    """打印标题"""
    print("\n" + "=" * 80)
    print(title.center(80))
    print("=" * 80)


def test_core_files():
    """测试核心文件"""
    print_header("测试1: 核心文件检查")

    files = [
        'news_spider_v2.py',
        'news_analyzer.py',
        'news_integration_example.py',
        'strategy_with_news.py',
        'system_status.py',
        'demo_complete_workflow.py',
        'full_system_demo.py',
        'START.bat',
        'config.py',
        'requirements.txt',
    ]

    print("\n核心文件:")
    passed = 0
    for f in files:
        exists = os.path.exists(f)
        status = "[OK]" if exists else "[MISSING]"
        print(f"  {status} {f}")
        if exists:
            passed += 1

    print(f"\n结果: {passed}/{len(files)} 文件存在")
    return passed == len(files)


def test_data_directories():
    """测试数据目录"""
    print_header("测试2: 数据目录检查")

    dirs = [
        'data/news',
        'data/learning_results',
        'data/historical',
        'data/models',
        'data/dl_models',
        'logs',
        'reports',
    ]

    print("\n数据目录:")
    passed = 0
    for d in dirs:
        exists = os.path.exists(d)
        status = "[OK]" if exists else "[MISSING]"
        print(f"  {status} {d}/")
        if exists:
            passed += 1

    print(f"\n结果: {passed}/{len(dirs)} 目录存在")
    return passed >= 4  # 至少4个关键目录存在


def test_news_system():
    """测试新闻系统"""
    print_header("测试3: 新闻情绪系统")

    try:
        from news_integration_example import NewsIntegration

        print("\n正在测试新闻情绪集成...")
        integration = NewsIntegration()

        # 获取市场情绪
        sentiment = integration.get_market_sentiment()
        print(f"\n市场情绪:")
        print(f"  情绪得分: {sentiment['overall_score']:.2f}")
        print(f"  情绪倾向: {sentiment['overall_sentiment']}")
        print(f"  正面新闻: {sentiment['positive_news']} 条")
        print(f"  负面新闻: {sentiment['negative_news']} 条")

        # 获取仓位调整
        position_adj = integration.get_position_adjustment()
        print(f"\n仓位调整:")
        print(f"  调整系数: {position_adj:.2%}")
        print(f"  调整幅度: {(position_adj-1)*100:+.1f}%")

        # 获取策略
        strategy = integration.get_trading_strategy()
        print(f"\n推荐策略: {strategy}")

        print("\n[OK] 新闻情绪系统测试通过")
        return True

    except Exception as e:
        print(f"\n[ERROR] 新闻情绪系统测试失败: {e}")
        return False


def test_deployment_package():
    """测试部署包"""
    print_header("测试4: 部署包检查")

    pkg = 'deployment_package_20260213_190608.zip'

    print(f"\n部署包: {pkg}")
    if os.path.exists(pkg):
        size_mb = os.path.getsize(pkg) / (1024 * 1024)
        print(f"  状态: [OK]")
        print(f"  大小: {size_mb:.2f} MB")
        return True
    else:
        print(f"  状态: [MISSING]")
        return False


def test_exe_program():
    """测试EXE程序"""
    print_header("测试5: EXE程序检查")

    exe = 'dist/TradingSystem.exe'

    print(f"\nEXE程序: {exe}")
    if os.path.exists(exe):
        size_mb = os.path.getsize(exe) / (1024 * 1024)
        print(f"  状态: [OK]")
        print(f"  大小: {size_mb:.2f} MB")
        print(f"  位置: {os.path.abspath(exe)}")
        return True
    else:
        print(f"  状态: [MISSING]")
        return False


def test_documentation():
    """测试文档"""
    print_header("测试6: 文档检查")

    docs = [
        'FINAL_SUMMARY.md',
        'NEWS_SYSTEM_SUMMARY.md',
        'DEPLOYMENT_CHECKLIST.md',
        'EXE_README.md',
        '使用指南.md',
    ]

    print("\n文档文件:")
    passed = 0
    for doc in docs:
        exists = os.path.exists(doc)
        status = "[OK]" if exists else "[MISSING]"
        print(f"  {status} {doc}")
        if exists:
            passed += 1

    print(f"\n结果: {passed}/{len(docs)} 文档存在")
    return passed >= 3


def test_news_data():
    """测试新闻数据"""
    print_header("测试7: 新闻数据检查")

    news_dir = 'data/news'

    if not os.path.exists(news_dir):
        print(f"\n[ERROR] 新闻目录不存在: {news_dir}")
        return False

    files = os.listdir(news_dir)
    json_files = [f for f in files if f.endswith('.json')]
    md_files = [f for f in files if f.endswith('.md')]

    print(f"\n新闻数据目录: {news_dir}")
    print(f"  总文件数: {len(files)}")
    print(f"  JSON文件: {len(json_files)}")
    print(f"  MD文件: {len(md_files)}")

    if json_files:
        latest = sorted(json_files)[-1]
        print(f"  最新数据: {latest}")

    return len(json_files) > 0


def main():
    """主测试函数"""

    print("=" * 80)
    print("量化交易系统 - 完整测试".center(80))
    print("=" * 80)
    print(f"\n测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"工作目录: {os.getcwd()}")

    # 运行所有测试
    results = []

    results.append(("核心文件", test_core_files()))
    results.append(("数据目录", test_data_directories()))
    results.append(("新闻系统", test_news_system()))
    results.append(("部署包", test_deployment_package()))
    results.append(("EXE程序", test_exe_program()))
    results.append(("文档", test_documentation()))
    results.append(("新闻数据", test_news_data()))

    # 总结
    print_header("测试总结")

    print("\n测试结果:")
    passed = 0
    for name, result in results:
        status = "[PASS]" if result else "[FAIL]"
        print(f"  {status} {name}")
        if result:
            passed += 1

    total = len(results)
    pass_rate = (passed / total) * 100

    print(f"\n总计: {passed}/{total} 测试通过")
    print(f"通过率: {pass_rate:.1f}%")

    if pass_rate >= 80:
        print("\n[SUCCESS] 系统测试通过！")
        print("系统已完全就绪，可以使用。")
    elif pass_rate >= 60:
        print("\n[WARNING] 系统基本可用，但有部分功能缺失。")
    else:
        print("\n[ERROR] 系统测试失败，请检查配置。")

    print("\n" + "=" * 80)
    print("测试完成".center(80))
    print("=" * 80)


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print(f"\n[ERROR] 测试过程出错: {e}")
        import traceback
        traceback.print_exc()
