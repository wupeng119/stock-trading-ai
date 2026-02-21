"""
量化交易系统 - 自学习优化模块
提供 AutoOptimizer 类，支持策略参数自动优化
"""

import itertools
import pandas as pd
import numpy as np
from config import Config
from utils import logger


class AutoOptimizer:
    """自动参数优化器"""

    def __init__(self):
        self.best_params = None
        self.optimization_history = []
        logger.info("AutoOptimizer 初始化完成")

    def optimize_strategy_parameters(self, data: pd.DataFrame,
                                     optimization_method: str = "grid") -> dict:
        """优化策略参数"""
        logger.info(f"开始参数优化，方法: {optimization_method}")

        if optimization_method == "genetic":
            return self._genetic_optimize(data)
        return self._grid_optimize(data)

    def _grid_optimize(self, data: pd.DataFrame) -> dict:
        """网格搜索优化"""
        param_grid = {
            'fast_period': [5, 8, 10, 12],
            'slow_period': [15, 20, 25],
            'volume_ratio': [1.1, 1.2, 1.3],
        }
        best_score = -np.inf
        best_params = Config.STRATEGY_PARAMS.copy()

        keys = list(param_grid.keys())
        for combo in itertools.product(*[param_grid[k] for k in keys]):
            params = dict(zip(keys, combo))
            if params['fast_period'] >= params['slow_period']:
                continue
            params['stop_loss'] = Config.STRATEGY_PARAMS.get('stop_loss', 0.03)
            params['stop_profit'] = Config.STRATEGY_PARAMS.get('stop_profit', 0.10)

            score = self._evaluate_params(data, params)
            self.optimization_history.append({'params': params, 'score': score})
            if score > best_score:
                best_score = score
                best_params = params.copy()

        self.best_params = best_params
        logger.info(f"网格搜索完成，最佳得分: {best_score:.4f}")
        return best_params

    def _genetic_optimize(self, data: pd.DataFrame) -> dict:
        """遗传算法优化（简化版）"""
        np.random.seed(42)
        population_size = 20
        generations = 10
        population = []
        for _ in range(population_size):
            p = {
                'fast_period': int(np.random.choice([5, 8, 10, 12])),
                'slow_period': int(np.random.choice([15, 20, 25, 30])),
                'volume_ratio': float(np.random.choice([1.1, 1.2, 1.3, 1.5])),
                'stop_loss': Config.STRATEGY_PARAMS.get('stop_loss', 0.03),
                'stop_profit': Config.STRATEGY_PARAMS.get('stop_profit', 0.10),
            }
            if p['fast_period'] < p['slow_period']:
                population.append(p)

        for gen in range(generations):
            scored = [(p, self._evaluate_params(data, p)) for p in population]
            scored.sort(key=lambda x: x[1], reverse=True)
            top = [s[0] for s in scored[:population_size // 2]]
            children = []
            for i in range(0, len(top) - 1, 2):
                child = top[i].copy()
                child['slow_period'] = top[i + 1]['slow_period']
                if child['fast_period'] < child['slow_period']:
                    children.append(child)
            population = top + children

        best = max(population, key=lambda p: self._evaluate_params(data, p))
        self.best_params = best
        logger.info("遗传算法优化完成")
        return best

    def _evaluate_params(self, data: pd.DataFrame, params: dict) -> float:
        """评估参数组合的得分"""
        from backtest import BacktestEngine
        engine = BacktestEngine()
        old_params = Config.STRATEGY_PARAMS.copy()
        Config.STRATEGY_PARAMS.update(params)
        try:
            report = engine.run_backtest(data)
            perf = report.get('performance', {})
            sharpe = perf.get('夏普比率', 0)
            ret = perf.get('总收益率', 0)
            dd = abs(perf.get('最大回撤', -100))
            score = sharpe * 0.4 + ret * 0.4 - dd * 0.2
        except Exception:
            score = -999
        finally:
            Config.STRATEGY_PARAMS.update(old_params)
        return score
