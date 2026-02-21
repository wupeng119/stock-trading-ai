"""
机器学习持续学习模块
整合A股分时数据，实现策略的持续优化和学习

功能：
1. 加载和处理A股分时数据（1分钟、5分钟、15分钟、30分钟、60分钟）
2. 特征工程：从分时数据中提取技术指标和模式
3. 多模型集成学习
4. 在线学习：持续更新模型
5. 自动参数优化
6. 性能监控和模型评估
"""

import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import zipfile
import logging
from pathlib import Path
import pickle
import json

# 机器学习库
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier, AdaBoostClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
import warnings
warnings.filterwarnings('ignore')

import config

# 配置日志
logger = logging.getLogger(__name__)


class IntraDayDataLoader:
    """分时数据加载器"""

    def __init__(self, data_root_path):
        """
        初始化数据加载器

        参数:
            data_root_path: A股分时数据根目录
        """
        self.data_root_path = Path(data_root_path)
        self.cache_dir = Path(config.DATA_DIR) / 'intraday_cache'
        self.cache_dir.mkdir(exist_ok=True)

        logger.info(f"初始化分时数据加载器: {data_root_path}")

    def load_data(self, timeframe='15分钟', years=None, symbols=None, use_cache=True):
        """
        加载分时数据

        参数:
            timeframe: 时间周期 ('1分钟', '5分钟', '15分钟', '30分钟', '60分钟')
            years: 年份列表，如 [2023, 2024]，None表示加载所有
            symbols: 股票代码列表，如 ['sh600000', 'sz000001']，None表示加载所有
            use_cache: 是否使用缓存

        返回:
            DataFrame: 合并后的分时数据
        """
        cache_file = self.cache_dir / f"{timeframe}_{'_'.join(map(str, years or ['all']))}.pkl"

        # 检查缓存
        if use_cache and cache_file.exists():
            logger.info(f"从缓存加载数据: {cache_file}")
            return pd.read_pickle(cache_file)

        # 确定数据目录
        data_dir = self.data_root_path / f"{timeframe}_按年汇总"
        if not data_dir.exists():
            logger.error(f"数据目录不存在: {data_dir}")
            return pd.DataFrame()

        # 获取所有年份的zip文件
        zip_files = sorted(data_dir.glob(f"*_{timeframe.replace('分钟', 'min')}.zip"))

        if years:
            zip_files = [f for f in zip_files if any(str(year) in f.name for year in years)]

        logger.info(f"找到 {len(zip_files)} 个数据文件")

        all_data = []

        for zip_file in zip_files:
            logger.info(f"处理文件: {zip_file.name}")

            try:
                with zipfile.ZipFile(zip_file, 'r') as zf:
                    # 获取zip中的所有csv文件
                    csv_files = [f for f in zf.namelist() if f.endswith('.csv')]

                    # 如果指定了股票代码，只加载这些股票
                    if symbols:
                        csv_files = [f for f in csv_files if any(sym in f for sym in symbols)]

                    logger.info(f"  加载 {len(csv_files)} 只股票数据")

                    for csv_file in csv_files[:100]:  # 限制每个文件最多加载100只股票，避免内存溢出
                        try:
                            df = pd.read_csv(zf.open(csv_file), encoding='utf-8-sig')
                            df['时间'] = pd.to_datetime(df['时间'])
                            all_data.append(df)
                        except Exception as e:
                            logger.warning(f"  读取文件失败 {csv_file}: {e}")
                            continue

            except Exception as e:
                logger.error(f"处理zip文件失败 {zip_file}: {e}")
                continue

        if not all_data:
            logger.warning("没有加载到任何数据")
            return pd.DataFrame()

        # 合并所有数据
        logger.info("合并数据...")
        combined_data = pd.concat(all_data, ignore_index=True)

        # 排序
        combined_data = combined_data.sort_values(['代码', '时间']).reset_index(drop=True)

        logger.info(f"数据加载完成: {len(combined_data)} 条记录, {combined_data['代码'].nunique()} 只股票")

        # 保存缓存
        if use_cache:
            logger.info(f"保存缓存: {cache_file}")
            combined_data.to_pickle(cache_file)

        return combined_data


class FeatureEngineering:
    """特征工程：从分时数据中提取特征"""

    @staticmethod
    def add_technical_indicators(df):
        """
        添加技术指标

        参数:
            df: 包含OHLCV数据的DataFrame

        返回:
            DataFrame: 添加了技术指标的数据
        """
        df = df.copy()

        # 按股票代码分组计算
        for code in df['代码'].unique():
            mask = df['代码'] == code
            data = df[mask].copy()

            # 移动平均线
            for period in [5, 10, 20, 30, 60]:
                data[f'MA{period}'] = data['收盘价'].rolling(window=period).mean()

            # EMA指数移动平均
            for period in [12, 26]:
                data[f'EMA{period}'] = data['收盘价'].ewm(span=period, adjust=False).mean()

            # MACD
            data['MACD'] = data['EMA12'] - data['EMA26']
            data['MACD_Signal'] = data['MACD'].ewm(span=9, adjust=False).mean()
            data['MACD_Hist'] = data['MACD'] - data['MACD_Signal']

            # RSI
            delta = data['收盘价'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / loss
            data['RSI'] = 100 - (100 / (1 + rs))

            # 布林带
            data['BB_Middle'] = data['收盘价'].rolling(window=20).mean()
            bb_std = data['收盘价'].rolling(window=20).std()
            data['BB_Upper'] = data['BB_Middle'] + (bb_std * 2)
            data['BB_Lower'] = data['BB_Middle'] - (bb_std * 2)
            data['BB_Width'] = (data['BB_Upper'] - data['BB_Lower']) / data['BB_Middle']

            # ATR (平均真实波幅)
            high_low = data['最高价'] - data['最低价']
            high_close = np.abs(data['最高价'] - data['收盘价'].shift())
            low_close = np.abs(data['最低价'] - data['收盘价'].shift())
            ranges = pd.concat([high_low, high_close, low_close], axis=1)
            true_range = np.max(ranges, axis=1)
            data['ATR'] = true_range.rolling(14).mean()

            # 成交量指标
            data['Volume_MA5'] = data['成交量'].rolling(window=5).mean()
            data['Volume_MA10'] = data['成交量'].rolling(window=10).mean()
            data['Volume_Ratio'] = data['成交量'] / data['Volume_MA5']

            # 价格动量
            for period in [5, 10, 20]:
                data[f'Momentum{period}'] = data['收盘价'] - data['收盘价'].shift(period)
                data[f'ROC{period}'] = (data['收盘价'] / data['收盘价'].shift(period) - 1) * 100

            # 更新原始DataFrame
            df.loc[mask, data.columns] = data

        return df

    @staticmethod
    def add_pattern_features(df):
        """
        添加价格模式特征

        参数:
            df: DataFrame

        返回:
            DataFrame: 添加了模式特征的数据
        """
        df = df.copy()

        for code in df['代码'].unique():
            mask = df['代码'] == code
            data = df[mask].copy()

            # 金叉死叉
            data['Golden_Cross'] = ((data['MA5'] > data['MA20']) &
                                   (data['MA5'].shift(1) <= data['MA20'].shift(1))).astype(int)
            data['Death_Cross'] = ((data['MA5'] < data['MA20']) &
                                  (data['MA5'].shift(1) >= data['MA20'].shift(1))).astype(int)

            # 突破布林带
            data['BB_Breakout_Upper'] = (data['收盘价'] > data['BB_Upper']).astype(int)
            data['BB_Breakout_Lower'] = (data['收盘价'] < data['BB_Lower']).astype(int)

            # MACD金叉死叉
            data['MACD_Golden'] = ((data['MACD'] > data['MACD_Signal']) &
                                  (data['MACD'].shift(1) <= data['MACD_Signal'].shift(1))).astype(int)
            data['MACD_Death'] = ((data['MACD'] < data['MACD_Signal']) &
                                 (data['MACD'].shift(1) >= data['MACD_Signal'].shift(1))).astype(int)

            # RSI超买超卖
            data['RSI_Overbought'] = (data['RSI'] > 70).astype(int)
            data['RSI_Oversold'] = (data['RSI'] < 30).astype(int)

            # 成交量放大
            data['Volume_Surge'] = (data['Volume_Ratio'] > 1.5).astype(int)

            # 连续上涨/下跌天数
            data['Price_Change'] = data['收盘价'].diff()
            data['Consecutive_Up'] = (data['Price_Change'] > 0).astype(int).groupby(
                (data['Price_Change'] <= 0).cumsum()).cumsum()
            data['Consecutive_Down'] = (data['Price_Change'] < 0).astype(int).groupby(
                (data['Price_Change'] >= 0).cumsum()).cumsum()

            df.loc[mask, data.columns] = data

        return df

    @staticmethod
    def create_labels(df, forward_periods=20, profit_threshold=0.05):
        """
        创建标签：未来是否盈利

        参数:
            df: DataFrame
            forward_periods: 向前看多少个周期
            profit_threshold: 盈利阈值（5%）

        返回:
            DataFrame: 添加了标签的数据
        """
        df = df.copy()

        for code in df['代码'].unique():
            mask = df['代码'] == code
            data = df[mask].copy()

            # 计算未来收益率
            data['Future_Return'] = (data['收盘价'].shift(-forward_periods) / data['收盘价'] - 1)

            # 创建标签：1表示盈利，0表示不盈利
            data['Label'] = (data['Future_Return'] > profit_threshold).astype(int)

            df.loc[mask, ['Future_Return', 'Label']] = data[['Future_Return', 'Label']]

        return df


class ContinuousLearningModel:
    """持续学习模型"""

    def __init__(self, model_dir=None):
        """
        初始化持续学习模型

        参数:
            model_dir: 模型保存目录
        """
        self.model_dir = Path(model_dir or config.DATA_DIR) / 'ml_models'
        self.model_dir.mkdir(exist_ok=True)

        # 初始化多个模型（集成学习）
        self.models = {
            'random_forest': RandomForestClassifier(n_estimators=100, max_depth=10, random_state=42),
            'gradient_boosting': GradientBoostingClassifier(n_estimators=100, max_depth=5, random_state=42),
            'adaboost': AdaBoostClassifier(n_estimators=50, random_state=42),
            'mlp': MLPClassifier(hidden_layer_sizes=(100, 50), max_iter=500, random_state=42)
        }

        self.scaler = StandardScaler()
        self.feature_names = None
        self.performance_history = []

        logger.info("初始化持续学习模型")

    def prepare_features(self, df):
        """
        准备特征数据

        参数:
            df: DataFrame

        返回:
            X, y: 特征矩阵和标签
        """
        # 选择特征列
        feature_cols = [col for col in df.columns if col not in
                       ['时间', '代码', '名称', 'Future_Return', 'Label']]

        # 移除包含NaN的行
        df_clean = df.dropna(subset=feature_cols + ['Label'])

        if len(df_clean) == 0:
            logger.warning("清理后没有可用数据")
            return None, None

        X = df_clean[feature_cols].values
        y = df_clean['Label'].values

        self.feature_names = feature_cols

        logger.info(f"特征准备完成: {X.shape[0]} 样本, {X.shape[1]} 特征")

        return X, y

    def train(self, X, y, test_size=0.2):
        """
        训练所有模型

        参数:
            X: 特征矩阵
            y: 标签
            test_size: 测试集比例

        返回:
            dict: 各模型的性能指标
        """
        if X is None or y is None:
            logger.error("训练数据为空")
            return {}

        # 分割训练集和测试集
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=42, stratify=y
        )

        # 标准化
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)

        logger.info(f"训练集: {len(X_train)} 样本, 测试集: {len(X_test)} 样本")
        y_train = y_train.astype(int)
        y_test = y_test.astype(int)
        logger.info(f"标签分布 - 训练集: {np.bincount(y_train)}, 测试集: {np.bincount(y_test)}")

        results = {}

        for name, model in self.models.items():
            logger.info(f"训练模型: {name}")

            try:
                # 训练模型
                model.fit(X_train_scaled, y_train)

                # 预测
                y_pred = model.predict(X_test_scaled)

                # 评估
                accuracy = accuracy_score(y_test, y_pred)
                precision = precision_score(y_test, y_pred, zero_division=0)
                recall = recall_score(y_test, y_pred, zero_division=0)
                f1 = f1_score(y_test, y_pred, zero_division=0)

                results[name] = {
                    'accuracy': accuracy,
                    'precision': precision,
                    'recall': recall,
                    'f1': f1
                }

                logger.info(f"  准确率: {accuracy:.4f}, 精确率: {precision:.4f}, "
                          f"召回率: {recall:.4f}, F1: {f1:.4f}")

            except Exception as e:
                logger.error(f"训练模型 {name} 失败: {e}")
                continue

        # 记录性能历史
        self.performance_history.append({
            'timestamp': datetime.now(),
            'results': results
        })

        return results

    def predict(self, X, ensemble=True):
        """
        预测

        参数:
            X: 特征矩阵
            ensemble: 是否使用集成预测（投票）

        返回:
            预测结果
        """
        X_scaled = self.scaler.transform(X)

        if ensemble:
            # 集成预测：多数投票
            predictions = []
            for model in self.models.values():
                pred = model.predict(X_scaled)
                predictions.append(pred)

            # 投票
            predictions = np.array(predictions)
            ensemble_pred = np.apply_along_axis(
                lambda x: np.bincount(x).argmax(), axis=0, arr=predictions
            )

            return ensemble_pred
        else:
            # 使用最佳模型预测
            best_model_name = max(self.performance_history[-1]['results'],
                                 key=lambda k: self.performance_history[-1]['results'][k]['f1'])
            return self.models[best_model_name].predict(X_scaled)

    def save_models(self):
        """保存所有模型"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        for name, model in self.models.items():
            model_file = self.model_dir / f"{name}_{timestamp}.pkl"
            with open(model_file, 'wb') as f:
                pickle.dump(model, f)
            logger.info(f"模型已保存: {model_file}")

        # 保存scaler
        scaler_file = self.model_dir / f"scaler_{timestamp}.pkl"
        with open(scaler_file, 'wb') as f:
            pickle.dump(self.scaler, f)

        # 保存性能历史
        history_file = self.model_dir / f"performance_history_{timestamp}.json"
        with open(history_file, 'w', encoding='utf-8') as f:
            history_serializable = []
            for record in self.performance_history:
                history_serializable.append({
                    'timestamp': record['timestamp'].isoformat(),
                    'results': record['results']
                })
            json.dump(history_serializable, f, indent=2, ensure_ascii=False)

        logger.info("所有模型和历史记录已保存")

    def load_models(self, timestamp=None):
        """
        加载模型

        参数:
            timestamp: 时间戳，None表示加载最新的
        """
        if timestamp is None:
            # 查找最新的模型文件
            model_files = list(self.model_dir.glob("random_forest_*.pkl"))
            if not model_files:
                logger.warning("没有找到已保存的模型")
                return False

            latest_file = max(model_files, key=lambda p: p.stat().st_mtime)
            timestamp = latest_file.stem.split('_', 2)[-1]

        logger.info(f"加载模型: {timestamp}")

        for name in self.models.keys():
            model_file = self.model_dir / f"{name}_{timestamp}.pkl"
            if model_file.exists():
                with open(model_file, 'rb') as f:
                    self.models[name] = pickle.load(f)
                logger.info(f"  加载模型: {name}")

        # 加载scaler
        scaler_file = self.model_dir / f"scaler_{timestamp}.pkl"
        if scaler_file.exists():
            with open(scaler_file, 'rb') as f:
                self.scaler = pickle.load(f)

        return True


class ContinuousLearningSystem:
    """持续学习系统：整合所有组件"""

    def __init__(self, data_root_path, model_dir=None):
        """
        初始化持续学习系统

        参数:
            data_root_path: A股分时数据根目录
            model_dir: 模型保存目录
        """
        self.data_loader = IntraDayDataLoader(data_root_path)
        self.feature_engineering = FeatureEngineering()
        self.model = ContinuousLearningModel(model_dir)

        logger.info("持续学习系统初始化完成")

    def train_from_scratch(self, timeframe='15分钟', years=None, symbols=None):
        """
        从头开始训练

        参数:
            timeframe: 时间周期
            years: 年份列表
            symbols: 股票代码列表

        返回:
            dict: 训练结果
        """
        logger.info("=" * 60)
        logger.info("开始从头训练模型")
        logger.info("=" * 60)

        # 1. 加载数据
        logger.info(f"步骤1: 加载{timeframe}数据...")
        df = self.data_loader.load_data(timeframe=timeframe, years=years, symbols=symbols)

        if df.empty:
            logger.error("数据加载失败")
            return {}

        # 2. 特征工程
        logger.info("步骤2: 特征工程...")
        df = self.feature_engineering.add_technical_indicators(df)
        df = self.feature_engineering.add_pattern_features(df)
        df = self.feature_engineering.create_labels(df)

        # 3. 准备训练数据
        logger.info("步骤3: 准备训练数据...")
        X, y = self.model.prepare_features(df)

        if X is None:
            logger.error("特征准备失败")
            return {}

        # 4. 训练模型
        logger.info("步骤4: 训练模型...")
        results = self.model.train(X, y)

        # 5. 保存模型
        logger.info("步骤5: 保存模型...")
        self.model.save_models()

        logger.info("=" * 60)
        logger.info("训练完成！")
        logger.info("=" * 60)

        return results

    def incremental_learning(self, timeframe='15分钟', years=None, symbols=None):
        """
        增量学习：在现有模型基础上继续学习

        参数:
            timeframe: 时间周期
            years: 年份列表
            symbols: 股票代码列表

        返回:
            dict: 训练结果
        """
        logger.info("=" * 60)
        logger.info("开始增量学习")
        logger.info("=" * 60)

        # 加载现有模型
        if not self.model.load_models():
            logger.warning("没有找到现有模型，将从头开始训练")
            return self.train_from_scratch(timeframe, years, symbols)

        # 加载新数据
        logger.info(f"加载新数据: {timeframe}")
        df = self.data_loader.load_data(timeframe=timeframe, years=years,
                                       symbols=symbols, use_cache=False)

        if df.empty:
            logger.error("数据加载失败")
            return {}

        # 特征工程
        df = self.feature_engineering.add_technical_indicators(df)
        df = self.feature_engineering.add_pattern_features(df)
        df = self.feature_engineering.create_labels(df)

        # 准备数据
        X, y = self.model.prepare_features(df)

        if X is None:
            return {}

        # 继续训练
        results = self.model.train(X, y)

        # 保存更新后的模型
        self.model.save_models()

        logger.info("增量学习完成！")

        return results


def main():
    """主函数：演示如何使用持续学习系统"""

    # 配置
    DATA_ROOT_PATH = r"D:\BaiduNetdiskDownload\A股分时数据\A股_分时数据_沪深"

    # 创建持续学习系统
    system = ContinuousLearningSystem(DATA_ROOT_PATH)

    # 从头开始训练（使用2023-2024年的15分钟数据）
    print("\n" + "=" * 60)
    print("开始训练机器学习模型")
    print("=" * 60)

    results = system.train_from_scratch(
        timeframe='15分钟',
        years=[2023, 2024],
        symbols=None  # None表示加载所有股票
    )

    # 打印结果
    print("\n" + "=" * 60)
    print("训练结果")
    print("=" * 60)

    for model_name, metrics in results.items():
        print(f"\n{model_name}:")
        for metric_name, value in metrics.items():
            print(f"  {metric_name}: {value:.4f}")

    print("\n模型训练完成！")
    print("模型已保存，可以用于预测和持续学习。")


if __name__ == '__main__':
    main()
