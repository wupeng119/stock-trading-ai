"""
量化交易系统 - 自学习优化模块
功能：
1. 参数自动寻优：网格搜索 + 遗传算法
2. 市场风格识别：逻辑回归/随机森林
3. 策略有效性监控：实盘vs回测对比
4. 历史数据迭代学习：每月更新优化
"""

import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from scipy.optimize import differential_evolution
import backtrader as bt
from datetime import datetime, timedelta
import logging
import os
import pickle
import config
from data_get import get_stock_data
from backtest import BacktestEngine

# 配置日志
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format=config.LOG_FORMAT,
    datefmt=config.LOG_DATE_FORMAT
)
logger = logging.getLogger(__name__)


class ParameterOptimizer:
    """参数优化器类"""

    def __init__(self, strategy_name='ma_cross'):
        """
        初始化参数优化器

        参数:
            strategy_name: 策略名称
        """
        self.strategy_name = strategy_name
        self.best_params = None
        self.optimization_results = []

        logger.info(f"参数优化器初始化: {strategy_name}")

    def grid_search(self, start_date=None, end_date=None, objective='sharpe'):
        """
        网格搜索优化参数

        参数:
            start_date: 开始日期
            end_date: 结束日期
            objective: 优化目标 ('sharpe', 'return', 'drawdown')

        返回:
            dict: 最优参数
        """
        logger.info("开始网格搜索...")

        if start_date is None:
            # 使用最近1年数据
            end_date = datetime.now().strftime('%Y-%m-%d')
            start_date = (datetime.now() - timedelta(days=365)).strftime('%Y-%m-%d')

        # 获取参数搜索空间
        param_grid = config.OPTIMIZE_PARAMS

        # 生成所有参数组合
        from itertools import product
        param_combinations = list(product(
            param_grid['short_ma'],
            param_grid['long_ma'],
            param_grid['volume_threshold'],
            param_grid['stop_loss'],
            param_grid['take_profit']
        ))

        logger.info(f"参数组合数: {len(param_combinations)}")

        best_score = -np.inf
        best_params = None

        # 遍历所有参数组合
        for i, (short_ma, long_ma, vol_thresh, stop_loss, take_profit) in enumerate(param_combinations):
            # 跳过不合理的参数组合
            if short_ma >= long_ma:
                continue

            logger.info(f"测试参数组合 {i+1}/{len(param_combinations)}: "
                       f"MA({short_ma},{long_ma}), Vol={vol_thresh}, "
                       f"SL={stop_loss*100}%, TP={take_profit*100}%")

            try:
                # 运行回测
                engine = BacktestEngine(self.strategy_name, start_date, end_date)
                engine.load_data()
                engine.setup_broker()
                engine.add_strategy(
                    short_period=short_ma,
                    long_period=long_ma,
                    volume_threshold=vol_thresh,
                    stop_loss=stop_loss,
                    take_profit=take_profit,
                    printlog=False
                )
                engine.add_analyzers()
                engine.run()
                metrics = engine.calculate_metrics()

                # 计算目标函数值
                if objective == 'sharpe':
                    score = metrics['夏普比率']
                elif objective == 'return':
                    score = metrics['年化收益率']
                elif objective == 'drawdown':
                    score = -metrics['最大回撤']  # 回撤越小越好
                else:
                    score = metrics['夏普比率']

                # 记录结果
                result = {
                    'short_ma': short_ma,
                    'long_ma': long_ma,
                    'volume_threshold': vol_thresh,
                    'stop_loss': stop_loss,
                    'take_profit': take_profit,
                    'score': score,
                    'annual_return': metrics['年化收益率'],
                    'sharpe': metrics['夏普比率'],
                    'max_drawdown': metrics['最大回撤'],
                    'win_rate': metrics['胜率']
                }
                self.optimization_results.append(result)

                # 更新最优参数
                if score > best_score:
                    best_score = score
                    best_params = result
                    logger.info(f"发现更优参数! {objective}={score:.4f}")

            except Exception as e:
                logger.error(f"参数组合测试失败: {e}")
                continue

        self.best_params = best_params
        logger.info(f"网格搜索完成，最优参数: {best_params}")

        return best_params

    def genetic_algorithm(self, start_date=None, end_date=None, objective='sharpe',
                         max_iter=50, pop_size=15):
        """
        遗传算法优化参数

        参数:
            start_date: 开始日期
            end_date: 结束日期
            objective: 优化目标
            max_iter: 最大迭代次数
            pop_size: 种群大小

        返回:
            dict: 最优参数
        """
        logger.info("开始遗传算法优化...")

        if start_date is None:
            end_date = datetime.now().strftime('%Y-%m-%d')
            start_date = (datetime.now() - timedelta(days=365)).strftime('%Y-%m-%d')

        # 定义参数边界
        bounds = [
            (3, 10),      # short_ma
            (15, 30),     # long_ma
            (1.1, 1.5),   # volume_threshold
            (0.03, 0.07), # stop_loss
            (0.10, 0.20)  # take_profit
        ]

        # 定义目标函数
        def objective_function(params):
            short_ma, long_ma, vol_thresh, stop_loss, take_profit = params

            # 确保参数合理
            short_ma = int(short_ma)
            long_ma = int(long_ma)

            if short_ma >= long_ma:
                return 1e10  # 返回很大的惩罚值

            try:
                # 运行回测
                engine = BacktestEngine(self.strategy_name, start_date, end_date)
                engine.load_data()
                engine.setup_broker()
                engine.add_strategy(
                    short_period=short_ma,
                    long_period=long_ma,
                    volume_threshold=vol_thresh,
                    stop_loss=stop_loss,
                    take_profit=take_profit,
                    printlog=False
                )
                engine.add_analyzers()
                engine.run()
                metrics = engine.calculate_metrics()

                # 计算目标函数值（注意：differential_evolution是最小化）
                if objective == 'sharpe':
                    score = -metrics['夏普比率']  # 取负数，因为要最小化
                elif objective == 'return':
                    score = -metrics['年化收益率']
                elif objective == 'drawdown':
                    score = metrics['最大回撤']
                else:
                    score = -metrics['夏普比率']

                return score

            except Exception as e:
                logger.error(f"参数评估失败: {e}")
                return 1e10

        # 运行遗传算法
        result = differential_evolution(
            objective_function,
            bounds,
            maxiter=max_iter,
            popsize=pop_size,
            seed=config.RANDOM_SEED,
            disp=True
        )

        # 提取最优参数
        best_params = {
            'short_ma': int(result.x[0]),
            'long_ma': int(result.x[1]),
            'volume_threshold': result.x[2],
            'stop_loss': result.x[3],
            'take_profit': result.x[4],
            'score': -result.fun  # 转回正数
        }

        self.best_params = best_params
        logger.info(f"遗传算法优化完成，最优参数: {best_params}")

        return best_params

    def export_results(self, filename=None):
        """导出优化结果"""
        if not self.optimization_results:
            logger.warning("暂无优化结果")
            return

        df = pd.DataFrame(self.optimization_results)
        df = df.sort_values('score', ascending=False)

        if filename is None:
            filename = f'optimization_results_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'

        filepath = os.path.join(config.REPORTS_DIR, filename)
        df.to_csv(filepath, index=False, encoding='utf-8-sig')
        logger.info(f"优化结果已导出至: {filepath}")

        return filepath


class MarketStyleClassifier:
    """市场风格识别器类"""

    def __init__(self):
        """初始化市场风格识别器"""
        self.model = None
        self.scaler = StandardScaler()
        self.feature_names = []

        logger.info("市场风格识别器初始化")

    def extract_features(self, data, window=config.MARKET_STYLE_WINDOW):
        """
        提取市场风格特征

        参数:
            data: 股票数据
            window: 窗口期

        返回:
            DataFrame: 特征数据
        """
        df = data.copy()

        # 1. 收益率特征
        df['return'] = df['close'].pct_change()
        df['return_mean'] = df['return'].rolling(window).mean()
        df['return_std'] = df['return'].rolling(window).std()

        # 2. 波动率特征
        df['volatility'] = df['return'].rolling(window).std()

        # 3. 均线排列特征
        df['ma_5'] = df['close'].rolling(5).mean()
        df['ma_20'] = df['close'].rolling(20).mean()
        df['ma_60'] = df['close'].rolling(60).mean()

        # 均线多头排列：ma_5 > ma_20 > ma_60
        df['ma_alignment'] = ((df['ma_5'] > df['ma_20']) &
                             (df['ma_20'] > df['ma_60'])).astype(int)

        # 4. 趋势强度特征（ADX思想）
        df['price_range'] = df['high'] - df['low']
        df['trend_strength'] = df['price_range'].rolling(window).mean() / df['close']

        # 5. 成交量特征
        df['volume_ratio'] = df['volume'] / df['volume'].rolling(window).mean()

        # 删除NaN
        df.dropna(inplace=True)

        return df

    def label_market_style(self, data, window=config.MARKET_STYLE_WINDOW):
        """
        标注市场风格

        参数:
            data: 股票数据
            window: 窗口期

        返回:
            Series: 市场风格标签 (0=震荡市, 1=趋势市)
        """
        df = data.copy()

        # 计算未来收益率
        df['future_return'] = df['close'].shift(-window) / df['close'] - 1

        # 计算波动率
        df['volatility'] = df['close'].pct_change().rolling(window).std()

        # 定义趋势市：未来收益率绝对值 > 10% 且波动率适中
        # 定义震荡市：未来收益率绝对值 < 5% 或波动率很高
        df['style'] = 0  # 默认震荡市

        # 趋势市条件
        trend_condition = (df['future_return'].abs() > 0.10) & (df['volatility'] < 0.03)
        df.loc[trend_condition, 'style'] = 1

        df.dropna(inplace=True)

        return df['style']

    def train(self, data, test_size=0.2):
        """
        训练市场风格识别模型

        参数:
            data: 股票数据
            test_size: 测试集比例

        返回:
            dict: 训练结果
        """
        logger.info("训练市场风格识别模型...")

        # 提取特征
        df = self.extract_features(data)

        # 标注风格
        labels = self.label_market_style(data)

        # 获取共同索引并对齐数据
        common_index = df.index.intersection(labels.index)
        df = df.loc[common_index]
        labels = labels.loc[common_index]

        # 验证对齐
        if len(df) != len(labels):
            raise ValueError(f"数据对齐失败: 特征{len(df)}行, 标签{len(labels)}行")

        # 选择特征列
        feature_cols = ['return_mean', 'return_std', 'volatility',
                       'ma_alignment', 'trend_strength', 'volume_ratio']
        self.feature_names = feature_cols

        X = df[feature_cols].values
        y = labels.values

        # 划分训练集和测试集
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=config.RANDOM_SEED
        )

        # 标准化
        X_train = self.scaler.fit_transform(X_train)
        X_test = self.scaler.transform(X_test)

        # 训练随机森林模型
        self.model = RandomForestClassifier(
            n_estimators=100,
            max_depth=5,
            random_state=config.RANDOM_SEED
        )
        self.model.fit(X_train, y_train)

        # 评估模型
        train_score = self.model.score(X_train, y_train)
        test_score = self.model.score(X_test, y_test)

        logger.info(f"训练集准确率: {train_score:.4f}")
        logger.info(f"测试集准确率: {test_score:.4f}")

        # 特征重要性
        feature_importance = dict(zip(feature_cols, self.model.feature_importances_))
        logger.info(f"特征重要性: {feature_importance}")

        return {
            'train_score': train_score,
            'test_score': test_score,
            'feature_importance': feature_importance
        }

    def predict(self, data):
        """
        预测市场风格

        参数:
            data: 股票数据

        返回:
            int: 市场风格 (0=震荡市, 1=趋势市)
        """
        if self.model is None:
            raise ValueError("模型未训练，请先调用train()")

        # 提取特征
        df = self.extract_features(data)

        # 使用最新数据预测
        X = df[self.feature_names].iloc[-1:].values
        X = self.scaler.transform(X)

        prediction = self.model.predict(X)[0]
        probability = self.model.predict_proba(X)[0]

        style_name = "趋势市" if prediction == 1 else "震荡市"
        logger.info(f"市场风格预测: {style_name} (概率: {probability[prediction]:.2f})")

        return prediction

    def save_model(self, filename=None):
        """保存模型"""
        if self.model is None:
            raise ValueError("模型未训练")

        if filename is None:
            filename = f'market_style_model_{datetime.now().strftime("%Y%m%d")}.pkl'

        filepath = os.path.join(config.DATA_DIR, filename)

        with open(filepath, 'wb') as f:
            pickle.dump({
                'model': self.model,
                'scaler': self.scaler,
                'feature_names': self.feature_names
            }, f)

        logger.info(f"模型已保存至: {filepath}")

        return filepath

    def load_model(self, filepath):
        """加载模型"""
        with open(filepath, 'rb') as f:
            data = pickle.load(f)

        self.model = data['model']
        self.scaler = data['scaler']
        self.feature_names = data['feature_names']

        logger.info(f"模型已加载: {filepath}")


class StrategyMonitor:
    """策略有效性监控器类"""

    def __init__(self):
        """初始化策略监控器"""
        self.backtest_performance = None
        self.live_performance = []
        self.underperform_weeks = 0

        logger.info("策略监控器初始化")

    def set_backtest_baseline(self, metrics):
        """
        设置回测基准

        参数:
            metrics: 回测性能指标
        """
        self.backtest_performance = metrics
        logger.info(f"回测基准已设置: 年化收益率={metrics['年化收益率']:.2f}%")

    def record_live_performance(self, date, return_pct):
        """
        记录实盘表现

        参数:
            date: 日期
            return_pct: 收益率
        """
        self.live_performance.append({
            'date': date,
            'return': return_pct
        })

    def check_performance(self):
        """
        检查策略有效性

        返回:
            dict: 检查结果
        """
        if not self.backtest_performance or not self.live_performance:
            return {'status': 'insufficient_data'}

        # 计算实盘周收益
        if len(self.live_performance) < 5:
            return {'status': 'insufficient_data'}

        recent_week = self.live_performance[-5:]
        week_return = sum(r['return'] for r in recent_week)

        # 对比回测收益
        backtest_annual_return = self.backtest_performance['年化收益率']
        backtest_week_return = backtest_annual_return / 52  # 周收益

        # 计算表现比率
        if backtest_week_return != 0:
            performance_ratio = week_return / backtest_week_return
        else:
            performance_ratio = 1.0

        # 判断是否低于阈值
        if performance_ratio < config.PERFORMANCE_THRESHOLD:
            self.underperform_weeks += 1
            logger.warning(f"实盘表现低于回测: {performance_ratio:.2%}, "
                         f"连续{self.underperform_weeks}周")

            if self.underperform_weeks >= config.UNDERPERFORM_WEEKS:
                logger.critical(f"策略失效预警: 连续{self.underperform_weeks}周低于回测")
                return {
                    'status': 'underperform',
                    'weeks': self.underperform_weeks,
                    'ratio': performance_ratio,
                    'action': 'retrain'
                }
        else:
            self.underperform_weeks = 0

        return {
            'status': 'normal',
            'ratio': performance_ratio,
            'weeks': self.underperform_weeks
        }


# ==================== 便捷函数 ====================
def optimize_parameters(method='grid', **kwargs):
    """
    便捷函数：优化参数

    参数:
        method: 优化方法 ('grid' 或 'genetic')
        **kwargs: 其他参数

    返回:
        dict: 最优参数
    """
    optimizer = ParameterOptimizer()

    if method == 'grid':
        return optimizer.grid_search(**kwargs)
    elif method == 'genetic':
        return optimizer.genetic_algorithm(**kwargs)
    else:
        raise ValueError(f"未知的优化方法: {method}")


def train_market_classifier(data=None):
    """
    便捷函数：训练市场风格识别器

    参数:
        data: 股票数据（可选）

    返回:
        MarketStyleClassifier: 训练好的分类器
    """
    if data is None:
        data = get_stock_data()

    classifier = MarketStyleClassifier()
    classifier.train(data)
    classifier.save_model()

    return classifier


# ==================== 测试代码 ====================
if __name__ == '__main__':
    print("=" * 60)
    print("自学习优化模块测试")
    print("=" * 60)

    # 测试参数优化（使用小范围快速测试）
    print("\n1. 测试参数优化（网格搜索）...")
    try:
        # 使用较小的参数空间进行快速测试
        config.OPTIMIZE_PARAMS = {
            'short_ma': [5, 7],
            'long_ma': [20, 25],
            'volume_threshold': [1.2],
            'stop_loss': [0.05],
            'take_profit': [0.15]
        }

        optimizer = ParameterOptimizer()
        # 使用最近6个月数据
        end_date = datetime.now().strftime('%Y-%m-%d')
        start_date = (datetime.now() - timedelta(days=180)).strftime('%Y-%m-%d')

        best_params = optimizer.grid_search(start_date, end_date)
        print(f"最优参数: {best_params}")

        # 导出结果
        optimizer.export_results()

    except Exception as e:
        print(f"参数优化测试失败: {e}")

    # 测试市场风格识别
    print("\n2. 测试市场风格识别...")
    try:
        # 获取数据
        data = get_stock_data()

        # 训练分类器
        classifier = MarketStyleClassifier()
        result = classifier.train(data)
        print(f"训练结果: {result}")

        # 预测当前市场风格
        style = classifier.predict(data)
        print(f"当前市场风格: {'趋势市' if style == 1 else '震荡市'}")

    except Exception as e:
        print(f"市场风格识别测试失败: {e}")

    print("\n✓ 自学习优化模块测试完成")
