"""
量化交易系统 - 综合测试套件
运行所有测试并生成完整报告
"""

import sys
import io
import unittest
import time
from datetime import datetime
from pathlib import Path

# 设置UTF-8编码
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# 测试模块列表
TEST_MODULES = [
    'test_config',
    'test_error_handler',
    'test_data_get',
    'test_strategy',
    'test_risk_control',
    'test_performance',
]


class ComprehensiveTestRunner:
    """综合测试运行器"""

    def __init__(self):
        self.results = {}
        self.start_time = None
        self.end_time = None

    def run_all_tests(self):
        """运行所有测试"""
        print("=" * 70)
        print("量化交易系统 - 综合测试")
        print("=" * 70)
        print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"测试模块数: {len(TEST_MODULES)}")
        print("=" * 70)

        self.start_time = time.time()

        for i, module_name in enumerate(TEST_MODULES, 1):
            print(f"\n[{i}/{len(TEST_MODULES)}] 测试模块: {module_name}")
            print("-" * 70)

            result = self._run_module(module_name)
            self.results[module_name] = result

            self._print_module_result(result)

        self.end_time = time.time()

        self._print_summary()
        self._generate_report()

    def _run_module(self, module_name):
        """运行单个测试模块"""
        try:
            # 动态导入测试模块
            module = __import__(module_name)

            # 创建测试套件
            loader = unittest.TestLoader()
            suite = loader.loadTestsFromModule(module)

            # 运行测试
            runner = unittest.TextTestRunner(verbosity=0, stream=io.StringIO())
            test_result = runner.run(suite)

            return {
                'success': test_result.wasSuccessful(),
                'tests_run': test_result.testsRun,
                'failures': len(test_result.failures),
                'errors': len(test_result.errors),
                'skipped': len(test_result.skipped),
                'time': 0,  # 简化版不计时
            }

        except Exception as e:
            return {
                'success': False,
                'tests_run': 0,
                'failures': 0,
                'errors': 1,
                'skipped': 0,
                'time': 0,
                'error_msg': str(e)
            }

    def _print_module_result(self, result):
        """打印模块测试结果"""
        if result['success']:
            status = "✓ 通过"
            symbol = "✓"
        else:
            status = "✗ 失败"
            symbol = "✗"

        print(f"  {symbol} 测试数: {result['tests_run']}")
        print(f"  {symbol} 失败: {result['failures']}")
        print(f"  {symbol} 错误: {result['errors']}")
        print(f"  {symbol} 跳过: {result['skipped']}")
        print(f"  状态: {status}")

    def _print_summary(self):
        """打印测试摘要"""
        print("\n" + "=" * 70)
        print("测试摘要")
        print("=" * 70)

        total_tests = sum(r['tests_run'] for r in self.results.values())
        total_failures = sum(r['failures'] for r in self.results.values())
        total_errors = sum(r['errors'] for r in self.results.values())
        total_skipped = sum(r['skipped'] for r in self.results.values())
        passed_modules = sum(1 for r in self.results.values() if r['success'])

        print(f"\n模块统计:")
        print(f"  总模块数: {len(TEST_MODULES)}")
        print(f"  通过模块: {passed_modules}")
        print(f"  失败模块: {len(TEST_MODULES) - passed_modules}")

        print(f"\n测试统计:")
        print(f"  总测试数: {total_tests}")
        print(f"  通过: {total_tests - total_failures - total_errors}")
        print(f"  失败: {total_failures}")
        print(f"  错误: {total_errors}")
        print(f"  跳过: {total_skipped}")

        pass_rate = ((total_tests - total_failures - total_errors) / total_tests * 100) if total_tests > 0 else 0
        print(f"\n通过率: {pass_rate:.1f}%")

        elapsed = self.end_time - self.start_time
        print(f"总耗时: {elapsed:.2f}秒")

        print("\n" + "=" * 70)

        if passed_modules == len(TEST_MODULES):
            print("✓ 所有测试通过！")
        else:
            print("✗ 部分测试失败，请查看详细报告")

        print("=" * 70)

    def _generate_report(self):
        """生成测试报告"""
        report_dir = Path('reports')
        report_dir.mkdir(exist_ok=True)

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_file = report_dir / f'test_report_{timestamp}.txt'

        with open(report_file, 'w', encoding='utf-8') as f:
            f.write("=" * 70 + "\n")
            f.write("量化交易系统 - 测试报告\n")
            f.write("=" * 70 + "\n")
            f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"测试模块数: {len(TEST_MODULES)}\n")
            f.write("=" * 70 + "\n\n")

            # 详细结果
            for module_name, result in self.results.items():
                f.write(f"模块: {module_name}\n")
                f.write(f"  测试数: {result['tests_run']}\n")
                f.write(f"  失败: {result['failures']}\n")
                f.write(f"  错误: {result['errors']}\n")
                f.write(f"  跳过: {result['skipped']}\n")
                f.write(f"  状态: {'通过' if result['success'] else '失败'}\n")
                f.write("\n")

            # 总结
            total_tests = sum(r['tests_run'] for r in self.results.values())
            total_failures = sum(r['failures'] for r in self.results.values())
            total_errors = sum(r['errors'] for r in self.results.values())
            pass_rate = ((total_tests - total_failures - total_errors) / total_tests * 100) if total_tests > 0 else 0

            f.write("=" * 70 + "\n")
            f.write("总结\n")
            f.write("=" * 70 + "\n")
            f.write(f"总测试数: {total_tests}\n")
            f.write(f"通过: {total_tests - total_failures - total_errors}\n")
            f.write(f"失败: {total_failures}\n")
            f.write(f"错误: {total_errors}\n")
            f.write(f"通过率: {pass_rate:.1f}%\n")
            f.write(f"总耗时: {self.end_time - self.start_time:.2f}秒\n")

        print(f"\n测试报告已保存: {report_file}")


if __name__ == '__main__':
    runner = ComprehensiveTestRunner()
    runner.run_all_tests()
