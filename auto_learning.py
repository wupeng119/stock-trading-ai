"""
量化交易系统 - 自动学习与优化
功能：
1. 下载最新数据
2. 参数优化
3. 市场风格识别
4. 策略性能评估
5. 自动更新配置
"""

import sys
import os
from datetime import datetime, timedelta
import logging
import json
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

import config
from data_get import get_stock_data
from learn import optimize_parameters, train_market_classifier
from backtest import run_backtest

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/auto_learning.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class AutoLearningSystem:
    """自动学习系统"""

    def __init__(self):
        """初始化"""
        self.results_dir = Path('data/learning_results')
        self.results_dir.mkdir(parents=True, exist_ok=True)

        self.history_file = self.results_dir / 'learning_history.json'
        self.best_params_file = self.results_dir / 'best_parameters.json'

        logger.info("=" * 60)
        logger.info("自动学习系统初始化")
        logger.info("=" * 60)

    def load_history(self):
        """加载学习历史"""
        if self.history_file.exists():
            try:
                with open(self.history_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"加载历史失败: {e}")
        return []

    def save_history(self, history):
        """保存学习历史"""
        try:
            with open(self.history_file, 'w', encoding='utf-8') as f:
                json.dump(history, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"保存历史失败: {e}")

    def load_best_params(self):
        """加载最佳参数"""
        if self.best_params_file.exists():
            try:
                with open(self.best_params_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"加载最佳参数失败: {e}")
        return None

    def save_best_params(self, params):
        """保存最佳参数"""
        try:
            with open(self.best_params_file, 'w', encoding='utf-8') as f:
                json.dump(params, f, ensure_ascii=False, indent=2)
            logger.info(f"✓ 最佳参数已保存")
        except Exception as e:
            logger.error(f"保存最佳参数失败: {e}")

    def download_data(self, symbol=None, days=365):
        """
        下载最新数据

        参数:
            symbol: 股票代码
            days: 天数

        返回:
            DataFrame: 股票数据
        """
        logger.info("-" * 60)
        logger.info("步骤1: 下载最新数据")
        logger.info("-" * 60)

        if symbol is None:
            symbol = config.SYMBOL

        try:
            end_date = datetime.now().strftime('%Y-%m-%d')
            start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')

            logger.info(f"标的: {symbol}")
            logger.info(f"时间范围: {start_date} 至 {end_date}")

            data = get_stock_data(
                symbol=symbol,
                start_date=start_date,
                end_date=end_date
            )

            if data is not None and len(data) > 0:
                logger.info(f"✓ 数据下载成功: {len(data)} 条记录")
                logger.info(f"  日期范围: {data.index[0]} 至 {data.index[-1]}")
                return data
            else:
                logger.error("✗ 数据下载失败")
                return None

        except Exception as e:
            logger.error(f"✗ 数据下载异常: {e}")
            import traceback
            traceback.print_exc()
            return None

    def optimize_strategy(self, method='grid', objective='sharpe'):
        """
        优化策略参数

        参数:
            method: 优化方法 ('grid' 或 'genetic')
            objective: 优化目标 ('sharpe', 'return', 'drawdown')

        返回:
            dict: 最佳参数
        """
        logger.info("-" * 60)
        logger.info("步骤2: 策略参数优化")
        logger.info("-" * 60)

        logger.info(f"优化方法: {method}")
        logger.info(f"优化目标: {objective}")

        try:
            best_params = optimize_parameters(
                method=method,
                objective=objective,
                max_iter=20 if method == 'genetic' else None
            )

            if best_params:
                logger.info("✓ 参数优化完成")
                logger.info(f"  最佳参数: {best_params}")
                return best_params
            else:
                logger.error("✗ 参数优化失败")
                return None

        except Exception as e:
            logger.error(f"✗ 参数优化异常: {e}")
            import traceback
            traceback.print_exc()
            return None

    def train_classifier(self):
        """
        训练市场风格分类器

        返回:
            classifier: 训练好的分类器
        """
        logger.info("-" * 60)
        logger.info("步骤3: 市场风格识别")
        logger.info("-" * 60)

        try:
            classifier = train_market_classifier()

            if classifier:
                logger.info("✓ 分类器训练完成")
                return classifier
            else:
                logger.error("✗ 分类器训练失败")
                return None

        except Exception as e:
            logger.error(f"✗ 分类器训练异常: {e}")
            import traceback
            traceback.print_exc()
            return None

    def evaluate_strategy(self, params=None):
        """
        评估策略性能

        参数:
            params: 策略参数

        返回:
            dict: 性能指标
        """
        logger.info("-" * 60)
        logger.info("步骤4: 策略性能评估")
        logger.info("-" * 60)

        try:
            # 使用最佳参数运行回测
            if params:
                # 临时更新配置
                original_params = {}
                for key, value in params.items():
                    if hasattr(config, key):
                        original_params[key] = getattr(config, key)
                        setattr(config, key, value)

            # 运行回测
            engine = run_backtest(
                strategy_name='ma_cross',
                start_date=(datetime.now() - timedelta(days=365)).strftime('%Y-%m-%d'),
                end_date=datetime.now().strftime('%Y-%m-%d'),
                plot=False,
                export=False
            )

            # 恢复原始参数
            if params:
                for key, value in original_params.items():
                    setattr(config, key, value)

            if engine and hasattr(engine, 'metrics'):
                metrics = engine.metrics
                logger.info("✓ 策略评估完成")
                logger.info(f"  年化收益率: {metrics.get('年化收益率', 0):.2f}%")
                logger.info(f"  夏普比率: {metrics.get('夏普比率', 0):.2f}")
                logger.info(f"  最大回撤: {metrics.get('最大回撤', 0):.2f}%")
                return metrics
            else:
                logger.error("✗ 策略评估失败")
                return None

        except Exception as e:
            logger.error(f"✗ 策略评估异常: {e}")
            import traceback
            traceback.print_exc()
            return None

    def update_config(self, params):
        """
        更新配置文件

        参数:
            params: 新参数
        """
        logger.info("-" * 60)
        logger.info("步骤5: 更新配置文件")
        logger.info("-" * 60)

        try:
            config_file = Path('config.py')

            if not config_file.exists():
                logger.error("✗ 配置文件不存在")
                return False

            # 读取配置文件
            with open(config_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()

            # 更新参数
            updated_lines = []
            for line in lines:
                updated = False
                for key, value in params.items():
                    if line.strip().startswith(f"{key} ="):
                        updated_lines.append(f"{key} = {value}\n")
                        logger.info(f"  更新: {key} = {value}")
                        updated = True
                        break

                if not updated:
                    updated_lines.append(line)

            # 写回配置文件
            with open(config_file, 'w', encoding='utf-8') as f:
                f.writelines(updated_lines)

            logger.info("✓ 配置文件已更新")
            return True

        except Exception as e:
            logger.error(f"✗ 更新配置文件失败: {e}")
            return False

    def run_full_learning_cycle(self, optimize_method='grid', update_config_file=False):
        """
        运行完整学习周期

        参数:
            optimize_method: 优化方法
            update_config_file: 是否更新配置文件

        返回:
            dict: 学习结果
        """
        logger.info("=" * 60)
        logger.info("开始自动学习周期")
        logger.info(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("=" * 60)

        results = {
            'timestamp': datetime.now().isoformat(),
            'success': False,
            'data_downloaded': False,
            'params_optimized': False,
            'classifier_trained': False,
            'strategy_evaluated': False,
            'config_updated': False
        }

        # 1. 下载数据
        data = self.download_data()
        if data is not None:
            results['data_downloaded'] = True
            results['data_records'] = len(data)
        else:
            logger.error("数据下载失败，终止学习周期")
            return results

        # 2. 参数优化
        best_params = self.optimize_strategy(method=optimize_method)
        if best_params:
            results['params_optimized'] = True
            results['best_params'] = best_params
            self.save_best_params(best_params)
        else:
            logger.warning("参数优化失败，使用当前参数")

        # 3. 训练分类器
        classifier = self.train_classifier()
        if classifier:
            results['classifier_trained'] = True
        else:
            logger.warning("分类器训练失败")

        # 4. 评估策略
        metrics = self.evaluate_strategy(params=best_params)
        if metrics:
            results['strategy_evaluated'] = True
            results['metrics'] = metrics
        else:
            logger.warning("策略评估失败")

        # 5. 更新配置（可选）
        if update_config_file and best_params:
            if self.update_config(best_params):
                results['config_updated'] = True

        # 保存历史
        history = self.load_history()
        history.append(results)
        self.save_history(history)

        # 总结
        results['success'] = (
            results['data_downloaded'] and
            results['params_optimized'] and
            results['strategy_evaluated']
        )

        logger.info("=" * 60)
        if results['success']:
            logger.info("✓ 自动学习周期完成")
        else:
            logger.info("⚠ 自动学习周期部分完成")
        logger.info("=" * 60)

        return results

    def generate_report(self, results):
        """
        生成学习报告

        参数:
            results: 学习结果
        """
        report = f"# 自动学习报告 - {datetime.now().strftime('%Y年%m月%d日')}\n\n"

        report += "## 执行概况\n\n"
        report += f"- 执行时间: {results.get('timestamp', 'N/A')}\n"
        report += f"- 整体状态: {'✓ 成功' if results.get('success') else '⚠ 部分完成'}\n\n"

        report += "## 执行步骤\n\n"
        report += f"1. 数据下载: {'✓' if results.get('data_downloaded') else '✗'}\n"
        if results.get('data_records'):
            report += f"   - 记录数: {results['data_records']} 条\n"

        report += f"2. 参数优化: {'✓' if results.get('params_optimized') else '✗'}\n"
        if results.get('best_params'):
            report += "   - 最佳参数:\n"
            for key, value in results['best_params'].items():
                report += f"     - {key}: {value}\n"

        report += f"3. 分类器训练: {'✓' if results.get('classifier_trained') else '✗'}\n"
        report += f"4. 策略评估: {'✓' if results.get('strategy_evaluated') else '✗'}\n"

        if results.get('metrics'):
            report += "\n## 策略性能\n\n"
            metrics = results['metrics']
            report += f"- 年化收益率: {metrics.get('年化收益率', 0):.2f}%\n"
            report += f"- 夏普比率: {metrics.get('夏普比率', 0):.2f}\n"
            report += f"- 最大回撤: {metrics.get('最大回撤', 0):.2f}%\n"
            report += f"- 胜率: {metrics.get('胜率', 0):.2f}%\n"

        report += f"\n5. 配置更新: {'✓' if results.get('config_updated') else '✗'}\n"

        # 保存报告
        report_file = f"reports/learning_report_{datetime.now().strftime('%Y%m%d')}.md"
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report)

        logger.info(f"\n✓ 报告已保存: {report_file}")

        return report


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description='自动学习系统')
    parser.add_argument('--method', type=str, default='grid',
                       choices=['grid', 'genetic'],
                       help='优化方法')
    parser.add_argument('--update-config', action='store_true',
                       help='更新配置文件')
    parser.add_argument('--quick', action='store_true',
                       help='快速模式（跳过部分步骤）')

    args = parser.parse_args()

    # 创建学习系统
    system = AutoLearningSystem()

    # 运行学习周期
    results = system.run_full_learning_cycle(
        optimize_method=args.method,
        update_config_file=args.update_config
    )

    # 生成报告
    system.generate_report(results)

    # 显示结果
    print("\n" + "=" * 60)
    print("学习结果:")
    print("=" * 60)
    print(f"数据下载: {'✓' if results.get('data_downloaded') else '✗'}")
    print(f"参数优化: {'✓' if results.get('params_optimized') else '✗'}")
    print(f"分类器训练: {'✓' if results.get('classifier_trained') else '✗'}")
    print(f"策略评估: {'✓' if results.get('strategy_evaluated') else '✗'}")
    print(f"配置更新: {'✓' if results.get('config_updated') else '✗'}")
    print("=" * 60)

    if results.get('metrics'):
        print("\n策略性能:")
        print(f"年化收益率: {results['metrics'].get('年化收益率', 0):.2f}%")
        print(f"夏普比率: {results['metrics'].get('夏普比率', 0):.2f}")
        print(f"最大回撤: {results['metrics'].get('最大回撤', 0):.2f}%")


if __name__ == '__main__':
    main()
