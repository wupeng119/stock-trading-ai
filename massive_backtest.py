"""
大规模回测和优化系统
使用本地金融数据进行批量回测和参数优化

功能:
1. 批量回测多只股票
2. 测试多种策略
3. 参数优化
4. 性能对比分析
5. 生成详细报告
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import pandas as pd
import numpy as np
from datetime import datetime
import logging
from typing import Dict, List
import json

from financial_data_loader import FinancialDataLoader
from ml_data_integrator import MLDataIntegrator
import backtrader as bt
from strategy import get_strategy
import config

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class MassiveBacktestSystem:
    """大规模回测系统"""

    def __init__(self, data_root="D:\\BaiduNetdiskDownload\\金融数据"):
        """初始化"""
        self.loader = FinancialDataLoader(data_root)
        self.integrator = MLDataIntegrator(data_root)

        # 结果存储
        self.results = {
            'backtest_results': {},
            'optimization_results': {},
            'performance_summary': {}
        }

        logger.info("大规模回测系统初始化完成")

    def run_single_backtest(self, symbol: str, start_date: str, end_date: str,
                           strategy: str, **params) -> Dict:
        """
        运行单次回测

        参数:
            symbol: 股票代码
            start_date: 开始日期
            end_date: 结束日期
            strategy: 策略名称
            **params: 策略参数

        返回:
            回测结果字典
        """
        try:
            # 准备数据
            data = self.integrator.prepare_data_for_backtest(symbol, start_date, end_date)

            if data.empty:
                logger.warning(f"股票 {symbol} 数据为空，跳过")
                return None

            # 创建回测引擎
            cerebro = bt.Cerebro()

            # 添加数据
            data_feed = bt.feeds.PandasData(dataname=data)
            cerebro.adddata(data_feed)

            # 添加策略
            strategy_class = get_strategy(strategy)
            cerebro.addstrategy(strategy_class, **params)

            # 设置初始资金
            cerebro.broker.setcash(config.INITIAL_CASH)

            # 设置手续费
            cerebro.broker.setcommission(commission=config.COMMISSION_RATE)

            # 记录初始资金
            start_value = cerebro.broker.getvalue()

            # 运行回测
            results = cerebro.run()

            # 记录最终资金
            end_value = cerebro.broker.getvalue()

            # 计算收益
            total_return = (end_value - start_value) / start_value

            # 获取策略统计
            strat = results[0]

            result = {
                'symbol': symbol,
                'strategy': strategy,
                'start_date': start_date,
                'end_date': end_date,
                'start_value': start_value,
                'end_value': end_value,
                'total_return': total_return,
                'total_return_pct': total_return * 100,
                'records': len(data),
                'params': params
            }

            return result

        except Exception as e:
            logger.error(f"回测 {symbol} 失败: {e}")
            return None

    def batch_backtest_stocks(self, symbols: List[str], start_date: str, end_date: str,
                              strategies: List[str] = None) -> Dict:
        """
        批量回测多只股票

        参数:
            symbols: 股票代码列表
            start_date: 开始日期
            end_date: 结束日期
            strategies: 策略列表，None表示测试所有策略

        返回:
            批量回测结果
        """
        if strategies is None:
            strategies = ['ma_cross', 'bollinger', 'macd', 'kdj', 'turtle']

        logger.info("=" * 70)
        logger.info(f"批量回测开始")
        logger.info(f"股票数量: {len(symbols)}")
        logger.info(f"策略数量: {len(strategies)}")
        logger.info(f"日期范围: {start_date} 至 {end_date}")
        logger.info("=" * 70)

        results = {}
        total_tests = len(symbols) * len(strategies)
        completed = 0

        for symbol in symbols:
            results[symbol] = {}

            for strategy in strategies:
                completed += 1
                logger.info(f"\n[{completed}/{total_tests}] 回测 {symbol} - {strategy}")
                logger.info("-" * 70)

                result = self.run_single_backtest(symbol, start_date, end_date, strategy)

                if result:
                    results[symbol][strategy] = result
                    logger.info(f"  收益率: {result['total_return_pct']:.2f}%")
                else:
                    results[symbol][strategy] = None
                    logger.warning(f"  回测失败")

        # 统计
        success_count = sum(1 for s in results.values()
                          for r in s.values() if r is not None)

        logger.info("=" * 70)
        logger.info(f"批量回测完成")
        logger.info(f"成功: {success_count}/{total_tests}")
        logger.info("=" * 70)

        self.results['backtest_results'] = results
        return results

    def find_best_performers(self, results: Dict, top_n: int = 10) -> List[Dict]:
        """
        找出表现最好的股票和策略组合

        参数:
            results: 回测结果
            top_n: 返回前N个

        返回:
            最佳表现列表
        """
        performances = []

        for symbol, strategies in results.items():
            for strategy, result in strategies.items():
                if result and result['total_return_pct'] > 0:
                    performances.append({
                        'symbol': symbol,
                        'strategy': strategy,
                        'return': result['total_return_pct'],
                        'result': result
                    })

        # 按收益率排序
        performances.sort(key=lambda x: x['return'], reverse=True)

        return performances[:top_n]

    def optimize_parameters(self, symbol: str, start_date: str, end_date: str,
                           strategy: str, param_ranges: Dict) -> Dict:
        """
        优化策略参数

        参数:
            symbol: 股票代码
            start_date: 开始日期
            end_date: 结束日期
            strategy: 策略名称
            param_ranges: 参数范围字典

        返回:
            优化结果
        """
        logger.info(f"\n优化 {symbol} - {strategy}")
        logger.info("-" * 70)

        # 准备数据
        data = self.integrator.prepare_data_for_backtest(symbol, start_date, end_date)

        if data.empty:
            logger.warning(f"数据为空，跳过优化")
            return None

        # 生成参数组合
        import itertools

        param_names = list(param_ranges.keys())
        param_values = [param_ranges[name] for name in param_names]
        param_combinations = list(itertools.product(*param_values))

        logger.info(f"参数组合数: {len(param_combinations)}")

        best_result = None
        best_return = -float('inf')

        for i, params in enumerate(param_combinations, 1):
            if i % 10 == 0:
                logger.info(f"  进度: {i}/{len(param_combinations)}")

            # 构建参数字典
            param_dict = dict(zip(param_names, params))

            # 运行回测
            result = self.run_single_backtest(symbol, start_date, end_date,
                                             strategy, **param_dict)

            if result and result['total_return'] > best_return:
                best_return = result['total_return']
                best_result = result

        logger.info(f"  最佳收益率: {best_return * 100:.2f}%")
        logger.info(f"  最佳参数: {best_result['params']}")

        return best_result

    def generate_performance_report(self, results: Dict) -> pd.DataFrame:
        """
        生成性能报告

        参数:
            results: 回测结果

        返回:
            性能报告DataFrame
        """
        report_data = []

        for symbol, strategies in results.items():
            for strategy, result in strategies.items():
                if result:
                    report_data.append({
                        '股票代码': symbol,
                        '策略': strategy,
                        '收益率(%)': result['total_return_pct'],
                        '初始资金': result['start_value'],
                        '最终资金': result['end_value'],
                        '数据条数': result['records'],
                        '日期范围': f"{result['start_date']} 至 {result['end_date']}"
                    })

        df = pd.DataFrame(report_data)

        if not df.empty:
            # 排序
            df = df.sort_values('收益率(%)', ascending=False)

        return df

    def save_results(self, filename: str = None):
        """保存结果到文件"""
        if filename is None:
            filename = f"backtest_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

        output_dir = Path(__file__).parent / 'results'
        output_dir.mkdir(exist_ok=True)

        output_file = output_dir / filename

        # 转换为可序列化格式
        serializable_results = {}
        for symbol, strategies in self.results['backtest_results'].items():
            serializable_results[symbol] = {}
            for strategy, result in strategies.items():
                if result:
                    serializable_results[symbol][strategy] = {
                        k: float(v) if isinstance(v, (np.integer, np.floating)) else v
                        for k, v in result.items()
                    }

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(serializable_results, f, indent=2, ensure_ascii=False)

        logger.info(f"结果已保存到: {output_file}")
        return output_file


def main():
    """主函数"""
    print("=" * 70)
    print("大规模回测和优化系统")
    print("=" * 70)
    print()

    # 创建系统
    system = MassiveBacktestSystem()

    # 定义测试股票（银行股 + 白酒股）
    test_stocks = [
        'sh600000',  # 浦发银行
        'sh600036',  # 招商银行
        'sh601318',  # 中国平安
        'sh600519',  # 贵州茅台
    ]

    # 定义测试策略
    test_strategies = ['ma_cross', 'macd', 'kdj']

    # 定义测试期间
    start_date = '2025-01-01'
    end_date = '2025-12-31'

    # 步骤1: 批量回测
    print("\n[步骤1] 批量回测")
    print("=" * 70)

    results = system.batch_backtest_stocks(
        test_stocks,
        start_date,
        end_date,
        test_strategies
    )

    # 步骤2: 生成性能报告
    print("\n[步骤2] 生成性能报告")
    print("=" * 70)

    report = system.generate_performance_report(results)

    if not report.empty:
        print("\n性能报告:")
        print(report.to_string(index=False))

        # 保存报告
        report_file = Path(__file__).parent / 'results' / f'performance_report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
        report_file.parent.mkdir(exist_ok=True)
        report.to_csv(report_file, index=False, encoding='utf-8-sig')
        print(f"\n报告已保存到: {report_file}")

    # 步骤3: 找出最佳表现
    print("\n[步骤3] 最佳表现")
    print("=" * 70)

    best_performers = system.find_best_performers(results, top_n=5)

    if best_performers:
        print("\nTop 5 最佳表现:")
        for i, perf in enumerate(best_performers, 1):
            print(f"{i}. {perf['symbol']} - {perf['strategy']}: {perf['return']:.2f}%")

    # 步骤4: 参数优化（针对最佳股票）
    if best_performers:
        print("\n[步骤4] 参数优化")
        print("=" * 70)

        best = best_performers[0]
        print(f"\n优化最佳组合: {best['symbol']} - {best['strategy']}")

        # 定义参数范围
        if best['strategy'] == 'ma_cross':
            param_ranges = {
                'short_period': [3, 5, 7, 10],
                'long_period': [15, 20, 25, 30]
            }
        elif best['strategy'] == 'macd':
            param_ranges = {
                'fast': [8, 12, 16],
                'slow': [20, 26, 32],
                'signal': [7, 9, 11]
            }
        else:
            param_ranges = {}

        if param_ranges:
            optimized = system.optimize_parameters(
                best['symbol'],
                start_date,
                end_date,
                best['strategy'],
                param_ranges
            )

    # 步骤5: 保存结果
    print("\n[步骤5] 保存结果")
    print("=" * 70)

    system.save_results()

    print("\n" + "=" * 70)
    print("大规模回测完成")
    print("=" * 70)


if __name__ == '__main__':
    main()
