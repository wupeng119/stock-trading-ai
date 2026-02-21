"""
超大规模回测系统
扩展版本 - 支持更多股票、更长时间、所有策略

功能:
1. 测试20-50只股票
2. 测试所有5种策略
3. 测试多年数据（2020-2025）
4. 并行处理提高效率
5. 详细的性能分析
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
from concurrent.futures import ProcessPoolExecutor, as_completed
import time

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


class UltraMassiveBacktestSystem:
    """超大规模回测系统"""

    def __init__(self, data_root="D:\\BaiduNetdiskDownload\\金融数据"):
        """初始化"""
        self.loader = FinancialDataLoader(data_root)
        self.integrator = MLDataIntegrator(data_root)

        # 结果存储
        self.results = {
            'backtest_results': {},
            'performance_summary': {},
            'best_performers': [],
            'statistics': {}
        }

        logger.info("超大规模回测系统初始化完成")

    def get_stock_pool(self, pool_type='banks_tech'):
        """
        获取股票池

        参数:
            pool_type: 股票池类型
                - 'banks': 银行股
                - 'tech': 科技股
                - 'banks_tech': 银行+科技
                - 'top20': 前20只热门股票
                - 'custom': 自定义列表

        返回:
            股票代码列表
        """
        pools = {
            'banks': [
                'sh600000',  # 浦发银行
                'sh600036',  # 招商银行
                'sh601318',  # 中国平安
                'sh601398',  # 工商银行
                'sh601939',  # 建设银行
                'sh601288',  # 农业银行
                'sh600016',  # 民生银行
                'sh601166',  # 兴业银行
                'sh601328',  # 交通银行
                'sh601998',  # 中信银行
            ],
            'tech': [
                'sz000333',  # 美的集团
                'sz002415',  # 海康威视
                'sz300502',  # 新易盛
                'sh600588',  # 用友网络
                'sh600276',  # 恒瑞医药
                'sz300750',  # 宁德时代
                'sz002594',  # 比亚迪
                'sh688981',  # 中芯国际
                'sh600519',  # 贵州茅台
                'sz000858',  # 五粮液
            ],
            'top20': [
                'sh600000', 'sh600036', 'sh601318', 'sh601398', 'sh600519',
                'sh600036', 'sh601166', 'sh600016', 'sh601288', 'sh601939',
                'sz000333', 'sz002415', 'sz300750', 'sz002594', 'sh600276',
                'sz000858', 'sh600588', 'sz300502', 'sh601328', 'sh601998'
            ]
        }

        if pool_type == 'banks_tech':
            return pools['banks'] + pools['tech']
        elif pool_type in pools:
            return pools[pool_type]
        else:
            return pools['top20']

    def run_single_backtest(self, symbol: str, start_date: str, end_date: str,
                           strategy: str, **params) -> Dict:
        """运行单次回测"""
        try:
            # 准备数据
            data = self.integrator.prepare_data_for_backtest(symbol, start_date, end_date)

            if data.empty:
                logger.warning(f"股票 {symbol} 数据为空")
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
                'params': params,
                'success': True
            }

            return result

        except Exception as e:
            logger.error(f"回测 {symbol}-{strategy} 失败: {e}")
            return {
                'symbol': symbol,
                'strategy': strategy,
                'success': False,
                'error': str(e)
            }

    def batch_backtest_ultra(self, symbols: List[str], start_date: str, end_date: str,
                            strategies: List[str] = None, parallel: bool = False) -> Dict:
        """
        超大规模批量回测

        参数:
            symbols: 股票代码列表
            start_date: 开始日期
            end_date: 结束日期
            strategies: 策略列表
            parallel: 是否并行处理

        返回:
            批量回测结果
        """
        if strategies is None:
            strategies = ['ma_cross', 'bollinger', 'macd', 'kdj', 'turtle']

        logger.info("=" * 70)
        logger.info(f"超大规模回测开始")
        logger.info(f"股票数量: {len(symbols)}")
        logger.info(f"策略数量: {len(strategies)}")
        logger.info(f"日期范围: {start_date} 至 {end_date}")
        logger.info(f"并行处理: {parallel}")
        logger.info("=" * 70)

        results = {}
        total_tests = len(symbols) * len(strategies)
        completed = 0
        start_time = time.time()

        for symbol in symbols:
            results[symbol] = {}

            for strategy in strategies:
                completed += 1
                elapsed = time.time() - start_time
                avg_time = elapsed / completed if completed > 0 else 0
                remaining = (total_tests - completed) * avg_time

                logger.info(f"\n[{completed}/{total_tests}] 回测 {symbol} - {strategy}")
                logger.info(f"进度: {completed/total_tests*100:.1f}% | "
                          f"已用时: {elapsed/60:.1f}分钟 | "
                          f"预计剩余: {remaining/60:.1f}分钟")
                logger.info("-" * 70)

                result = self.run_single_backtest(symbol, start_date, end_date, strategy)

                if result and result.get('success'):
                    results[symbol][strategy] = result
                    logger.info(f"  收益率: {result['total_return_pct']:.2f}%")
                else:
                    results[symbol][strategy] = None
                    logger.warning(f"  回测失败")

        # 统计
        success_count = sum(1 for s in results.values()
                          for r in s.values() if r and r.get('success'))
        total_time = time.time() - start_time

        logger.info("=" * 70)
        logger.info(f"超大规模回测完成")
        logger.info(f"成功: {success_count}/{total_tests}")
        logger.info(f"总耗时: {total_time/60:.1f}分钟")
        logger.info(f"平均: {total_time/total_tests:.1f}秒/次")
        logger.info("=" * 70)

        self.results['backtest_results'] = results
        self.results['statistics'] = {
            'total_tests': total_tests,
            'success_count': success_count,
            'fail_count': total_tests - success_count,
            'total_time': total_time,
            'avg_time_per_test': total_time / total_tests
        }

        return results

    def analyze_results(self, results: Dict) -> pd.DataFrame:
        """
        分析回测结果

        返回:
            分析报告DataFrame
        """
        logger.info("\n分析回测结果...")

        report_data = []

        for symbol, strategies in results.items():
            for strategy, result in strategies.items():
                if result and result.get('success'):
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

            # 统计分析
            logger.info("\n统计分析:")
            logger.info(f"  总测试数: {len(df)}")
            logger.info(f"  盈利次数: {len(df[df['收益率(%)'] > 0])}")
            logger.info(f"  亏损次数: {len(df[df['收益率(%)'] < 0])}")
            logger.info(f"  平均收益率: {df['收益率(%)'].mean():.2f}%")
            logger.info(f"  最高收益率: {df['收益率(%)'].max():.2f}%")
            logger.info(f"  最低收益率: {df['收益率(%)'].min():.2f}%")
            logger.info(f"  收益率标准差: {df['收益率(%)'].std():.2f}%")

            # 按策略统计
            logger.info("\n按策略统计:")
            strategy_stats = df.groupby('策略')['收益率(%)'].agg(['count', 'mean', 'std', 'min', 'max'])
            logger.info(f"\n{strategy_stats}")

            # 按股票统计
            logger.info("\n按股票统计 (Top 10):")
            stock_stats = df.groupby('股票代码')['收益率(%)'].agg(['count', 'mean', 'std', 'min', 'max'])
            stock_stats = stock_stats.sort_values('mean', ascending=False).head(10)
            logger.info(f"\n{stock_stats}")

        return df

    def find_best_performers(self, results: Dict, top_n: int = 20) -> List[Dict]:
        """找出表现最好的组合"""
        performances = []

        for symbol, strategies in results.items():
            for strategy, result in strategies.items():
                if result and result.get('success') and result['total_return_pct'] > 0:
                    performances.append({
                        'symbol': symbol,
                        'strategy': strategy,
                        'return': result['total_return_pct'],
                        'result': result
                    })

        # 按收益率排序
        performances.sort(key=lambda x: x['return'], reverse=True)

        self.results['best_performers'] = performances[:top_n]
        return performances[:top_n]

    def save_results(self, filename: str = None):
        """保存结果"""
        if filename is None:
            filename = f"ultra_backtest_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

        output_dir = Path(__file__).parent / 'results'
        output_dir.mkdir(exist_ok=True)

        output_file = output_dir / filename

        # 转换为可序列化格式
        serializable_results = {}
        for symbol, strategies in self.results['backtest_results'].items():
            serializable_results[symbol] = {}
            for strategy, result in strategies.items():
                if result and result.get('success'):
                    serializable_results[symbol][strategy] = {
                        k: float(v) if isinstance(v, (np.integer, np.floating)) else v
                        for k, v in result.items()
                        if k != 'params'
                    }

        save_data = {
            'results': serializable_results,
            'statistics': self.results['statistics'],
            'best_performers': [
                {
                    'symbol': p['symbol'],
                    'strategy': p['strategy'],
                    'return': float(p['return'])
                }
                for p in self.results.get('best_performers', [])
            ]
        }

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(save_data, f, indent=2, ensure_ascii=False)

        logger.info(f"结果已保存到: {output_file}")
        return output_file


def main():
    """主函数"""
    print("=" * 70)
    print("超大规模回测系统")
    print("=" * 70)
    print()

    # 创建系统
    system = UltraMassiveBacktestSystem()

    # 定义测试股票池（20只）
    test_stocks = system.get_stock_pool('top20')

    # 定义测试策略（所有5种）
    test_strategies = ['ma_cross', 'bollinger', 'macd', 'kdj', 'turtle']

    # 定义测试期间（2025年全年）
    start_date = '2025-01-01'
    end_date = '2025-12-31'

    print(f"测试配置:")
    print(f"  股票数量: {len(test_stocks)}")
    print(f"  策略数量: {len(test_strategies)}")
    print(f"  总测试数: {len(test_stocks) * len(test_strategies)}")
    print(f"  测试期间: {start_date} 至 {end_date}")
    print()

    # 步骤1: 批量回测
    print("\n[步骤1] 超大规模批量回测")
    print("=" * 70)

    results = system.batch_backtest_ultra(
        test_stocks,
        start_date,
        end_date,
        test_strategies,
        parallel=False
    )

    # 步骤2: 分析结果
    print("\n[步骤2] 分析回测结果")
    print("=" * 70)

    report = system.analyze_results(results)

    if not report.empty:
        # 保存报告
        report_file = Path(__file__).parent / 'results' / f'ultra_performance_report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
        report_file.parent.mkdir(exist_ok=True)
        report.to_csv(report_file, index=False, encoding='utf-8-sig')
        print(f"\n报告已保存到: {report_file}")

        # 显示Top 10
        print("\nTop 10 最佳表现:")
        print(report.head(10).to_string(index=False))

    # 步骤3: 找出最佳表现
    print("\n[步骤3] 最佳表现分析")
    print("=" * 70)

    best_performers = system.find_best_performers(results, top_n=20)

    if best_performers:
        print(f"\nTop 20 最佳表现:")
        for i, perf in enumerate(best_performers[:20], 1):
            print(f"{i:2d}. {perf['symbol']:12s} - {perf['strategy']:12s}: {perf['return']:7.2f}%")

    # 步骤4: 保存结果
    print("\n[步骤4] 保存结果")
    print("=" * 70)

    system.save_results()

    # 步骤5: 统计总结
    print("\n[步骤5] 统计总结")
    print("=" * 70)

    stats = system.results['statistics']
    print(f"\n总测试数: {stats['total_tests']}")
    print(f"成功: {stats['success_count']}")
    print(f"失败: {stats['fail_count']}")
    print(f"成功率: {stats['success_count']/stats['total_tests']*100:.1f}%")
    print(f"总耗时: {stats['total_time']/60:.1f}分钟")
    print(f"平均: {stats['avg_time_per_test']:.1f}秒/次")

    print("\n" + "=" * 70)
    print("超大规模回测完成")
    print("=" * 70)


if __name__ == '__main__':
    main()
