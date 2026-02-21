"""
金融数据整合到机器学习系统
将百度网盘的金融数据整合到自动学习优化系统

功能:
1. 从本地金融数据加载股票数据
2. 替代Tushare API（避免API限制）
3. 支持大规模历史数据回测
4. 自动参数优化
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import pandas as pd
import logging
from financial_data_loader import FinancialDataLoader
from backtest import run_backtest
import config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MLDataIntegrator:
    """机器学习数据整合器"""

    def __init__(self, data_root="D:\\BaiduNetdiskDownload\\金融数据"):
        """
        初始化

        参数:
            data_root: 金融数据根目录
        """
        self.loader = FinancialDataLoader(data_root)
        logger.info("机器学习数据整合器初始化完成")

    def prepare_data_for_backtest(self, symbol: str, start_date: str, end_date: str) -> pd.DataFrame:
        """
        准备回测数据

        参数:
            symbol: 股票代码 (支持 '600000' 或 'sh600000' 格式)
            start_date: 开始日期 (YYYY-MM-DD)
            end_date: 结束日期 (YYYY-MM-DD)

        返回:
            DataFrame: Backtrader格式数据
        """
        # 标准化股票代码
        if not symbol.startswith(('sh', 'sz', 'bj')):
            # 添加市场前缀
            if symbol.startswith('6'):
                symbol = 'sh' + symbol
            elif symbol.startswith('0') or symbol.startswith('3'):
                symbol = 'sz' + symbol
            else:
                symbol = 'bj' + symbol

        logger.info(f"准备回测数据: {symbol} ({start_date} 至 {end_date})")

        # 判断市场
        if symbol.startswith('sh'):
            market = '上证'
        elif symbol.startswith('sz'):
            market = '深圳'
        else:
            market = '上证'  # 默认

        # 提取年份
        start_year = int(start_date[:4])
        end_year = int(end_date[:4])
        years = list(range(start_year, end_year + 1))

        # 加载数据
        all_data = self.loader.load_stock_data(market=market, years=years)

        if all_data.empty:
            logger.error(f"未找到{market}数据")
            return pd.DataFrame()

        # 筛选股票和日期
        stock_data = all_data[all_data['股票代码'] == symbol].copy()
        stock_data = stock_data[
            (stock_data['日期'] >= start_date) &
            (stock_data['日期'] <= end_date)
        ]

        if stock_data.empty:
            logger.warning(f"未找到 {symbol} 在指定日期范围内的数据")
            return pd.DataFrame()

        # 排序
        stock_data = stock_data.sort_values('日期').reset_index(drop=True)

        # 转换为Backtrader格式
        bt_data = self.loader.convert_to_backtrader_format(stock_data)

        logger.info(f"数据准备完成: {len(bt_data)} 条记录")

        return bt_data

    def run_backtest_with_local_data(self, symbol: str, start_date: str, end_date: str,
                                     strategy='ma_cross', **kwargs):
        """
        使用本地数据运行回测

        参数:
            symbol: 股票代码
            start_date: 开始日期
            end_date: 结束日期
            strategy: 策略名称
            **kwargs: 其他参数

        返回:
            回测结果
        """
        logger.info("=" * 70)
        logger.info(f"使用本地金融数据运行回测")
        logger.info(f"股票: {symbol}")
        logger.info(f"日期: {start_date} 至 {end_date}")
        logger.info(f"策略: {strategy}")
        logger.info("=" * 70)

        # 准备数据
        data = self.prepare_data_for_backtest(symbol, start_date, end_date)

        if data.empty:
            logger.error("数据准备失败，无法运行回测")
            return None

        # 保存数据到临时文件
        temp_file = Path(__file__).parent / 'data' / 'temp_backtest_data.csv'
        temp_file.parent.mkdir(parents=True, exist_ok=True)
        data.to_csv(temp_file)

        logger.info(f"数据已保存到: {temp_file}")

        # 运行回测（使用本地数据文件）
        try:
            # 修改配置使用本地数据
            original_symbol = config.SYMBOL
            config.SYMBOL = symbol

            # 运行回测
            result = run_backtest(
                data_file=str(temp_file),
                strategy_name=strategy,
                **kwargs
            )

            # 恢复配置
            config.SYMBOL = original_symbol

            return result

        except Exception as e:
            logger.error(f"回测运行失败: {e}")
            import traceback
            traceback.print_exc()
            return None

    def optimize_with_local_data(self, symbol: str, start_date: str, end_date: str,
                                 strategy='ma_cross', method='grid'):
        """
        使用本地数据进行参数优化

        参数:
            symbol: 股票代码
            start_date: 开始日期
            end_date: 结束日期
            strategy: 策略名称
            method: 优化方法 ('grid' 或 'genetic')

        返回:
            优化结果
        """
        logger.info("=" * 70)
        logger.info(f"使用本地金融数据进行参数优化")
        logger.info(f"股票: {symbol}")
        logger.info(f"日期: {start_date} 至 {end_date}")
        logger.info(f"策略: {strategy}")
        logger.info(f"方法: {method}")
        logger.info("=" * 70)

        # 准备数据
        data = self.prepare_data_for_backtest(symbol, start_date, end_date)

        if data.empty:
            logger.error("数据准备失败，无法运行优化")
            return None

        # 保存数据到临时文件
        temp_file = Path(__file__).parent / 'data' / 'temp_optimize_data.csv'
        temp_file.parent.mkdir(parents=True, exist_ok=True)
        data.to_csv(temp_file)

        logger.info(f"数据已保存到: {temp_file}")

        # 运行优化
        try:
            from learn import StrategyOptimizer

            optimizer = StrategyOptimizer(
                data_file=str(temp_file),
                strategy_name=strategy
            )

            if method == 'grid':
                results = optimizer.grid_search()
            else:
                results = optimizer.genetic_algorithm()

            return results

        except Exception as e:
            logger.error(f"优化运行失败: {e}")
            import traceback
            traceback.print_exc()
            return None

    def batch_backtest(self, symbols: list, start_date: str, end_date: str,
                      strategy='ma_cross'):
        """
        批量回测多只股票

        参数:
            symbols: 股票代码列表
            start_date: 开始日期
            end_date: 结束日期
            strategy: 策略名称

        返回:
            dict: {symbol: result}
        """
        logger.info("=" * 70)
        logger.info(f"批量回测 {len(symbols)} 只股票")
        logger.info("=" * 70)

        results = {}

        for i, symbol in enumerate(symbols, 1):
            logger.info(f"\n[{i}/{len(symbols)}] 回测 {symbol}")
            logger.info("-" * 70)

            try:
                result = self.run_backtest_with_local_data(
                    symbol, start_date, end_date, strategy
                )
                results[symbol] = result
            except Exception as e:
                logger.error(f"回测 {symbol} 失败: {e}")
                results[symbol] = None

        # 统计
        success_count = sum(1 for r in results.values() if r is not None)
        logger.info("=" * 70)
        logger.info(f"批量回测完成: 成功 {success_count}/{len(symbols)}")
        logger.info("=" * 70)

        return results


# 便捷函数
def backtest_with_local_data(symbol: str, start_date: str, end_date: str,
                             strategy='ma_cross'):
    """使用本地数据回测（便捷函数）"""
    integrator = MLDataIntegrator()
    return integrator.run_backtest_with_local_data(symbol, start_date, end_date, strategy)


def optimize_with_local_data(symbol: str, start_date: str, end_date: str,
                             strategy='ma_cross', method='grid'):
    """使用本地数据优化（便捷函数）"""
    integrator = MLDataIntegrator()
    return integrator.optimize_with_local_data(symbol, start_date, end_date, strategy, method)


# 测试代码
if __name__ == '__main__':
    print("=" * 70)
    print("金融数据机器学习整合测试")
    print("=" * 70)

    integrator = MLDataIntegrator()

    # 测试1: 准备回测数据
    print("\n[测试1] 准备回测数据")
    print("-" * 70)

    data = integrator.prepare_data_for_backtest('600000', '2025-01-01', '2025-12-31')

    if not data.empty:
        print(f"[OK] 数据准备成功: {len(data)} 条记录")
        print("\n数据预览:")
        print(data.head())
        print("\n数据统计:")
        print(data.describe())
    else:
        print("[FAIL] 数据准备失败")

    # 测试2: 运行回测
    print("\n[测试2] 运行回测")
    print("-" * 70)

    result = integrator.run_backtest_with_local_data(
        '600000', '2025-01-01', '2025-06-30', strategy='ma_cross'
    )

    if result:
        print("[OK] 回测完成")
    else:
        print("[FAIL] 回测失败")

    print("\n" + "=" * 70)
    print("测试完成")
    print("=" * 70)
