"""
量化交易系统 - 本地数据学习优化脚本
使用本地下载的所有数据 + 最近6个月真实数据进行模型训练和策略优化

数据源：
1. D:/BaiduNetdiskDownload/A股分时数据 - 分时数据（1分钟、5分钟、15分钟、30分钟、60分钟）
2. C:/Users/55155/quant_trading_pdf/data - 项目本地数据
"""

import os
import sys
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
import zipfile
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
import warnings
warnings.filterwarnings('ignore')

# 添加项目路径
PROJECT_ROOT = Path(r'C:\Users\55155\quant_trading_pdf')
sys.path.insert(0, str(PROJECT_ROOT))

import config

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(PROJECT_ROOT / 'logs' / 'local_training.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)


class LocalDataLoader:
    """本地数据加载器"""

    # 数据路径配置
    INTRADAY_DATA_ROOT = Path(r'D:\BaiduNetdiskDownload\A股分时数据')
    PROJECT_DATA_ROOT = PROJECT_ROOT / 'data'

    # 数据源映射
    DATA_SOURCES = {
        'hushen': 'A股_分时数据_沪深',
        'beijing': 'A股_分时数据_京市',
        'index': 'A股_分时数据_指数',
        'bond': 'A股_分时数据_可转债',
        'sector': '通达信板块_分时数据'
    }

    # 时间周期映射
    TIMEFRAMES = {
        '1min': '1分钟_按月归档',
        '5min': '5分钟_按月归档',
        '15min': '15分钟_按月归档',
        '30min': '30分钟_按月归档',
        '60min': '60分钟_按月归档'
    }

    def __init__(self):
        """初始化数据加载器"""
        self.cache = {}
        logger.info("本地数据加载器初始化完成")
        logger.info(f"分时数据路径: {self.INTRADAY_DATA_ROOT}")
        logger.info(f"项目数据路径: {self.PROJECT_DATA_ROOT}")

    def get_recent_months(self, months=6):
        """获取最近N个月的月份列表"""
        today = datetime.now()
        month_list = []
        for i in range(months):
            date = today - timedelta(days=30 * i)
            month_str = date.strftime('%Y-%m')
            month_list.append(month_str)
        return sorted(month_list)

    def load_intraday_data(self, source='hushen', timeframe='60min', months=6, symbols=None):
        """
        加载分时数据

        参数:
            source: 数据源 ('hushen', 'beijing', 'index', 'bond', 'sector')
            timeframe: 时间周期 ('1min', '5min', '15min', '30min', '60min')
            months: 加载最近几个月的数据
            symbols: 股票代码列表，None表示加载所有

        返回:
            dict: {symbol: DataFrame}
        """
        source_dir = self.DATA_SOURCES.get(source)
        timeframe_dir = self.TIMEFRAMES.get(timeframe)

        if not source_dir or not timeframe_dir:
            logger.error(f"无效的数据源或时间周期: {source}, {timeframe}")
            return {}

        data_path = self.INTRADAY_DATA_ROOT / source_dir / timeframe_dir

        if not data_path.exists():
            logger.error(f"数据路径不存在: {data_path}")
            return {}

        # 获取最近N个月的目录
        recent_months = self.get_recent_months(months)
        all_data = {}

        for month in recent_months:
            month_path = data_path / month
            if not month_path.exists():
                logger.warning(f"月份目录不存在: {month_path}")
                continue

            # 加载该月的所有ZIP文件
            zip_files = list(month_path.glob('*.zip'))
            logger.info(f"加载 {month} 数据，共 {len(zip_files)} 个文件")

            for zip_file in zip_files:
                try:
                    self._load_zip_file(zip_file, all_data, symbols)
                except Exception as e:
                    logger.warning(f"加载文件失败 {zip_file}: {e}")

        logger.info(f"共加载 {len(all_data)} 只股票的数据")
        return all_data

    def _load_zip_file(self, zip_path, data_dict, symbols=None):
        """从ZIP文件加载数据"""
        with zipfile.ZipFile(zip_path, 'r') as zf:
            for filename in zf.namelist():
                if not filename.endswith('.csv'):
                    continue

                # 提取股票代码
                symbol = filename.replace('.csv', '')

                # 如果指定了股票列表，只加载指定的股票
                if symbols and symbol not in symbols:
                    continue

                try:
                    with zf.open(filename) as f:
                        df = pd.read_csv(f)

                        if symbol in data_dict:
                            data_dict[symbol] = pd.concat([data_dict[symbol], df], ignore_index=True)
                        else:
                            data_dict[symbol] = df
                except Exception as e:
                    pass  # 静默处理单个文件错误

    def load_project_data(self, symbol='510300'):
        """加载项目本地数据"""
        data_files = list(self.PROJECT_DATA_ROOT.glob(f'{symbol}*.csv'))

        if not data_files:
            logger.warning(f"未找到 {symbol} 的本地数据")
            return None

        all_data = []
        for file in data_files:
            try:
                df = pd.read_csv(file)
                all_data.append(df)
            except Exception as e:
                logger.warning(f"加载文件失败 {file}: {e}")

        if all_data:
            combined = pd.concat(all_data, ignore_index=True)
            combined = combined.drop_duplicates()
            logger.info(f"加载 {symbol} 本地数据: {len(combined)} 条记录")
            return combined

        return None

    def load_historical_data(self, symbol='sh600000'):
        """加载历史数据目录中的数据"""
        hist_path = self.PROJECT_DATA_ROOT / 'historical_data'

        # 尝试多种文件名格式
        patterns = [
            f'{symbol}.csv',
            f'{symbol.lower()}.csv',
            f'{symbol.upper()}.csv'
        ]

        for pattern in patterns:
            file_path = hist_path / pattern
            if file_path.exists():
                try:
                    df = pd.read_csv(file_path)
                    logger.info(f"加载历史数据 {symbol}: {len(df)} 条记录")
                    return df
                except Exception as e:
                    logger.warning(f"加载历史数据失败: {e}")

        # 尝试在子目录中查找
        for subdir in hist_path.iterdir():
            if subdir.is_dir():
                for pattern in patterns:
                    file_path = subdir / pattern
                    if file_path.exists():
                        try:
                            df = pd.read_csv(file_path)
                            logger.info(f"加载历史数据 {symbol}: {len(df)} 条记录")
                            return df
                        except:
                            pass

        return None


class FeatureEngineer:
    """特征工程器"""

    def __init__(self):
        """初始化特征工程器"""
        self.feature_names = []

    def create_features(self, df):
        """
        创建完整的特征集

        参数:
            df: 原始OHLCV数据

        返回:
            DataFrame: 包含所有特征的数据
        """
        if df is None or len(df) < 60:
            return None

        df = df.copy()

        # 确保列名标准化
        df.columns = df.columns.str.lower()

        # 基础价格特征
        if 'close' in df.columns:
            # 收益率
            df['return_1d'] = df['close'].pct_change(1)
            df['return_5d'] = df['close'].pct_change(5)
            df['return_10d'] = df['close'].pct_change(10)
            df['return_20d'] = df['close'].pct_change(20)

            # 均线
            df['ma5'] = df['close'].rolling(5).mean()
            df['ma10'] = df['close'].rolling(10).mean()
            df['ma20'] = df['close'].rolling(20).mean()
            df['ma60'] = df['close'].rolling(60).mean()

            # 均线偏离度
            df['ma5_bias'] = (df['close'] - df['ma5']) / df['ma5']
            df['ma10_bias'] = (df['close'] - df['ma10']) / df['ma10']
            df['ma20_bias'] = (df['close'] - df['ma20']) / df['ma20']

            # 均线排列
            df['ma_trend'] = ((df['ma5'] > df['ma10']) & (df['ma10'] > df['ma20'])).astype(int)

            # 波动率
            df['volatility_5d'] = df['return_1d'].rolling(5).std()
            df['volatility_10d'] = df['return_1d'].rolling(10).std()
            df['volatility_20d'] = df['return_1d'].rolling(20).std()

        # 价格位置
        if all(col in df.columns for col in ['high', 'low', 'close']):
            df['price_position'] = (df['close'] - df['low'].rolling(20).min()) / \
                                   (df['high'].rolling(20).max() - df['low'].rolling(20).min() + 0.001)

            # ATR
            df['tr'] = np.maximum(
                df['high'] - df['low'],
                np.maximum(
                    abs(df['high'] - df['close'].shift(1)),
                    abs(df['low'] - df['close'].shift(1))
                )
            )
            df['atr_14'] = df['tr'].rolling(14).mean()
            df['atr_ratio'] = df['tr'] / (df['atr_14'] + 0.001)

        # 成交量特征
        if 'volume' in df.columns:
            df['volume_ma5'] = df['volume'].rolling(5).mean()
            df['volume_ma20'] = df['volume'].rolling(20).mean()
            df['volume_ratio'] = df['volume'] / (df['volume_ma5'] + 1)
            df['volume_trend'] = df['volume_ma5'] / (df['volume_ma20'] + 1)

        # RSI
        if 'close' in df.columns:
            delta = df['close'].diff()
            gain = delta.where(delta > 0, 0).rolling(14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
            rs = gain / (loss + 0.001)
            df['rsi_14'] = 100 - (100 / (1 + rs))
            df['rsi_6'] = self._calculate_rsi(df['close'], 6)

        # MACD
        if 'close' in df.columns:
            exp1 = df['close'].ewm(span=12, adjust=False).mean()
            exp2 = df['close'].ewm(span=26, adjust=False).mean()
            df['macd'] = exp1 - exp2
            df['macd_signal'] = df['macd'].ewm(span=9, adjust=False).mean()
            df['macd_hist'] = df['macd'] - df['macd_signal']

        # 布林带
        if 'close' in df.columns:
            df['bb_mid'] = df['close'].rolling(20).mean()
            df['bb_std'] = df['close'].rolling(20).std()
            df['bb_upper'] = df['bb_mid'] + 2 * df['bb_std']
            df['bb_lower'] = df['bb_mid'] - 2 * df['bb_std']
            df['bb_width'] = (df['bb_upper'] - df['bb_lower']) / (df['bb_mid'] + 0.001)
            df['bb_position'] = (df['close'] - df['bb_lower']) / (df['bb_upper'] - df['bb_lower'] + 0.001)

        # KDJ
        if all(col in df.columns for col in ['high', 'low', 'close']):
            low_9 = df['low'].rolling(9).min()
            high_9 = df['high'].rolling(9).max()
            rsv = (df['close'] - low_9) / (high_9 - low_9 + 0.001) * 100
            df['kdj_k'] = rsv.ewm(com=2, adjust=False).mean()
            df['kdj_d'] = df['kdj_k'].ewm(com=2, adjust=False).mean()
            df['kdj_j'] = 3 * df['kdj_k'] - 2 * df['kdj_d']

        # 目标变量：未来N日收益率
        if 'close' in df.columns:
            df['target_1d'] = (df['close'].shift(-1) / df['close'] - 1)
            df['target_5d'] = (df['close'].shift(-5) / df['close'] - 1)
            df['target_label'] = (df['target_1d'] > 0).astype(int)

        # 删除NaN
        df = df.dropna()

        # 记录特征名
        self.feature_names = [col for col in df.columns if col not in
                             ['date', 'datetime', 'time', 'target_1d', 'target_5d', 'target_label',
                              'open', 'high', 'low', 'close', 'volume', 'amount', 'tr']]

        return df

    def _calculate_rsi(self, prices, period):
        """计算RSI"""
        delta = prices.diff()
        gain = delta.where(delta > 0, 0).rolling(period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(period).mean()
        rs = gain / (loss + 0.001)
        return 100 - (100 / (1 + rs))


class ModelTrainer:
    """模型训练器"""

    def __init__(self, output_dir=None):
        """初始化模型训练器"""
        self.output_dir = output_dir or PROJECT_ROOT / 'data' / 'dl_models'
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.models = {}
        self.results = {}
        logger.info(f"模型输出目录: {self.output_dir}")

    def train_sklearn_models(self, X_train, y_train, X_val, y_val):
        """训练sklearn模型"""
        from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier, ExtraTreesClassifier
        from sklearn.linear_model import LogisticRegression
        from sklearn.svm import SVC
        from sklearn.metrics import accuracy_score, roc_auc_score, classification_report
        import joblib

        models_config = {
            'RandomForest': RandomForestClassifier(
                n_estimators=200,
                max_depth=10,
                min_samples_split=10,
                min_samples_leaf=5,
                n_jobs=-1,
                random_state=42
            ),
            'GradientBoosting': GradientBoostingClassifier(
                n_estimators=100,
                max_depth=5,
                learning_rate=0.1,
                random_state=42
            ),
            'ExtraTrees': ExtraTreesClassifier(
                n_estimators=200,
                max_depth=10,
                n_jobs=-1,
                random_state=42
            ),
            'LogisticRegression': LogisticRegression(
                max_iter=1000,
                random_state=42
            )
        }

        results = {}

        for name, model in models_config.items():
            logger.info(f"训练 {name} 模型...")
            try:
                model.fit(X_train, y_train)

                # 验证集评估
                y_pred = model.predict(X_val)
                y_proba = model.predict_proba(X_val)[:, 1] if hasattr(model, 'predict_proba') else y_pred

                accuracy = accuracy_score(y_val, y_pred)
                auc = roc_auc_score(y_val, y_proba)

                results[name] = {
                    'accuracy': accuracy,
                    'auc': auc,
                    'model': model
                }

                # 保存模型
                model_path = self.output_dir / f'{name.lower()}_local.pkl'
                joblib.dump(model, model_path)

                logger.info(f"{name}: 准确率={accuracy:.4f}, AUC={auc:.4f}")

            except Exception as e:
                logger.error(f"{name} 训练失败: {e}")

        self.models.update({k: v['model'] for k, v in results.items()})
        return results

    def train_deep_learning_models(self, X_train, y_train, X_val, y_val):
        """训练深度学习模型"""
        try:
            import tensorflow as tf
            from tensorflow import keras
            from tensorflow.keras import layers
        except ImportError:
            logger.warning("TensorFlow未安装，跳过深度学习模型训练")
            return {}

        results = {}

        # 1. DNN模型
        logger.info("训练 DNN 模型...")
        try:
            dnn_model = keras.Sequential([
                layers.Dense(128, activation='relu', input_shape=(X_train.shape[1],)),
                layers.BatchNormalization(),
                layers.Dropout(0.3),
                layers.Dense(64, activation='relu'),
                layers.BatchNormalization(),
                layers.Dropout(0.3),
                layers.Dense(32, activation='relu'),
                layers.Dropout(0.2),
                layers.Dense(1, activation='sigmoid')
            ])

            dnn_model.compile(
                optimizer=keras.optimizers.Adam(learning_rate=0.001),
                loss='binary_crossentropy',
                metrics=['accuracy', keras.metrics.AUC(name='auc')]
            )

            callbacks = [
                keras.callbacks.EarlyStopping(patience=10, restore_best_weights=True),
                keras.callbacks.ReduceLROnPlateau(factor=0.5, patience=5)
            ]

            history = dnn_model.fit(
                X_train, y_train,
                validation_data=(X_val, y_val),
                epochs=100,
                batch_size=64,
                callbacks=callbacks,
                verbose=0
            )

            val_loss, val_acc, val_auc = dnn_model.evaluate(X_val, y_val, verbose=0)
            results['DNN'] = {'accuracy': val_acc, 'auc': val_auc, 'model': dnn_model}

            dnn_model.save(self.output_dir / 'dnn_local.h5')
            logger.info(f"DNN: 准确率={val_acc:.4f}, AUC={val_auc:.4f}")

        except Exception as e:
            logger.error(f"DNN训练失败: {e}")

        # 2. LSTM模型（需要重塑数据）
        logger.info("训练 LSTM 模型...")
        try:
            # 重塑为序列数据
            seq_length = 10
            X_train_seq = self._create_sequences(X_train, seq_length)
            X_val_seq = self._create_sequences(X_val, seq_length)
            y_train_seq = y_train[seq_length-1:]
            y_val_seq = y_val[seq_length-1:]

            lstm_model = keras.Sequential([
                layers.LSTM(64, return_sequences=True, input_shape=(seq_length, X_train.shape[1])),
                layers.Dropout(0.3),
                layers.LSTM(32),
                layers.Dropout(0.2),
                layers.Dense(16, activation='relu'),
                layers.Dense(1, activation='sigmoid')
            ])

            lstm_model.compile(
                optimizer=keras.optimizers.Adam(learning_rate=0.001),
                loss='binary_crossentropy',
                metrics=['accuracy', keras.metrics.AUC(name='auc')]
            )

            history = lstm_model.fit(
                X_train_seq, y_train_seq,
                validation_data=(X_val_seq, y_val_seq),
                epochs=50,
                batch_size=32,
                callbacks=callbacks,
                verbose=0
            )

            val_loss, val_acc, val_auc = lstm_model.evaluate(X_val_seq, y_val_seq, verbose=0)
            results['LSTM'] = {'accuracy': val_acc, 'auc': val_auc, 'model': lstm_model}

            lstm_model.save(self.output_dir / 'lstm_local.h5')
            logger.info(f"LSTM: 准确率={val_acc:.4f}, AUC={val_auc:.4f}")

        except Exception as e:
            logger.error(f"LSTM训练失败: {e}")

        return results

    def _create_sequences(self, data, seq_length):
        """创建序列数据"""
        sequences = []
        for i in range(len(data) - seq_length + 1):
            sequences.append(data[i:i+seq_length])
        return np.array(sequences)

    def create_ensemble(self, X_val, y_val):
        """创建集成模型"""
        if len(self.models) < 2:
            logger.warning("模型数量不足，无法创建集成")
            return None

        logger.info("创建集成模型...")

        predictions = {}
        for name, model in self.models.items():
            try:
                if hasattr(model, 'predict_proba'):
                    pred = model.predict_proba(X_val)[:, 1]
                else:
                    pred = model.predict(X_val).flatten()
                predictions[name] = pred
            except:
                pass

        if len(predictions) < 2:
            return None

        # 简单平均集成
        ensemble_pred = np.mean(list(predictions.values()), axis=0)
        ensemble_label = (ensemble_pred > 0.5).astype(int)

        from sklearn.metrics import accuracy_score, roc_auc_score
        accuracy = accuracy_score(y_val, ensemble_label)
        auc = roc_auc_score(y_val, ensemble_pred)

        logger.info(f"集成模型: 准确率={accuracy:.4f}, AUC={auc:.4f}")

        return {'accuracy': accuracy, 'auc': auc, 'predictions': predictions}


class StrategyOptimizer:
    """策略优化器"""

    def __init__(self):
        """初始化策略优化器"""
        self.best_params = {}
        self.optimization_results = []

    def optimize_ma_strategy(self, data, param_grid=None):
        """
        优化均线策略参数

        参数:
            data: 包含OHLCV的DataFrame
            param_grid: 参数网格

        返回:
            dict: 最优参数
        """
        if param_grid is None:
            param_grid = {
                'short_ma': [5, 10, 15, 20],
                'long_ma': [20, 30, 40, 50, 60],
                'volume_threshold': [1.0, 1.2, 1.5, 2.0],
                'stop_loss': [0.02, 0.03, 0.05, 0.08],
                'take_profit': [0.05, 0.08, 0.10, 0.15]
            }

        logger.info("开始均线策略参数优化...")

        best_sharpe = -np.inf
        best_params = {}

        total_combinations = 1
        for values in param_grid.values():
            total_combinations *= len(values)

        logger.info(f"总参数组合数: {total_combinations}")

        count = 0
        for short_ma in param_grid['short_ma']:
            for long_ma in param_grid['long_ma']:
                if short_ma >= long_ma:
                    continue

                for vol_thresh in param_grid['volume_threshold']:
                    for stop_loss in param_grid['stop_loss']:
                        for take_profit in param_grid['take_profit']:
                            count += 1

                            result = self._backtest_ma_strategy(
                                data, short_ma, long_ma, vol_thresh, stop_loss, take_profit
                            )

                            if result and result['sharpe'] > best_sharpe:
                                best_sharpe = result['sharpe']
                                best_params = {
                                    'short_ma': short_ma,
                                    'long_ma': long_ma,
                                    'volume_threshold': vol_thresh,
                                    'stop_loss': stop_loss,
                                    'take_profit': take_profit,
                                    **result
                                }

                            self.optimization_results.append({
                                'short_ma': short_ma,
                                'long_ma': long_ma,
                                'volume_threshold': vol_thresh,
                                'stop_loss': stop_loss,
                                'take_profit': take_profit,
                                **(result if result else {})
                            })

                            if count % 100 == 0:
                                logger.info(f"进度: {count}/{total_combinations}, 当前最优夏普: {best_sharpe:.4f}")

        self.best_params = best_params
        logger.info(f"优化完成，最优参数: {best_params}")

        return best_params

    def _backtest_ma_strategy(self, data, short_ma, long_ma, vol_thresh, stop_loss, take_profit):
        """回测均线策略"""
        try:
            df = data.copy()

            # 计算均线
            df['short_ma'] = df['close'].rolling(short_ma).mean()
            df['long_ma'] = df['close'].rolling(long_ma).mean()
            df['vol_ma'] = df['volume'].rolling(5).mean()

            df = df.dropna()

            if len(df) < 100:
                return None

            # 模拟交易
            position = 0
            entry_price = 0
            cash = 100000
            trades = []

            for i in range(1, len(df)):
                price = df['close'].iloc[i]
                prev_short = df['short_ma'].iloc[i-1]
                prev_long = df['long_ma'].iloc[i-1]
                curr_short = df['short_ma'].iloc[i]
                curr_long = df['long_ma'].iloc[i]
                volume = df['volume'].iloc[i]
                vol_ma = df['vol_ma'].iloc[i]

                # 开仓信号：金叉 + 放量
                if position == 0:
                    if prev_short <= prev_long and curr_short > curr_long:
                        if volume > vol_ma * vol_thresh:
                            position = int(cash * 0.95 / price)
                            entry_price = price
                            cash -= position * price

                # 平仓信号
                elif position > 0:
                    pnl_pct = (price - entry_price) / entry_price

                    # 止损
                    if pnl_pct <= -stop_loss:
                        cash += position * price
                        trades.append(pnl_pct)
                        position = 0

                    # 止盈
                    elif pnl_pct >= take_profit:
                        cash += position * price
                        trades.append(pnl_pct)
                        position = 0

                    # 死叉
                    elif prev_short >= prev_long and curr_short < curr_long:
                        cash += position * price
                        trades.append(pnl_pct)
                        position = 0

            # 计算指标
            if len(trades) < 5:
                return None

            final_value = cash + position * df['close'].iloc[-1]
            total_return = (final_value - 100000) / 100000
            win_rate = len([t for t in trades if t > 0]) / len(trades)
            avg_return = np.mean(trades)
            std_return = np.std(trades) if len(trades) > 1 else 0.001
            sharpe = avg_return / std_return * np.sqrt(252) if std_return > 0 else 0

            return {
                'total_return': total_return,
                'win_rate': win_rate,
                'num_trades': len(trades),
                'sharpe': sharpe,
                'avg_return': avg_return
            }

        except Exception as e:
            return None

    def save_results(self, filepath):
        """保存优化结果"""
        import json

        results = {
            'best_params': self.best_params,
            'optimization_time': datetime.now().isoformat(),
            'total_combinations': len(self.optimization_results)
        }

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)

        # 保存详细结果
        if self.optimization_results:
            df = pd.DataFrame(self.optimization_results)
            df.to_csv(filepath.replace('.json', '_details.csv'), index=False)

        logger.info(f"优化结果已保存: {filepath}")


def run_full_training():
    """运行完整的训练流程"""
    logger.info("=" * 60)
    logger.info("开始本地数据学习优化")
    logger.info("=" * 60)

    # 1. 初始化组件
    data_loader = LocalDataLoader()
    feature_engineer = FeatureEngineer()
    model_trainer = ModelTrainer()
    strategy_optimizer = StrategyOptimizer()

    # 2. 加载本地分时数据（最近6个月）
    logger.info("\n[步骤1] 加载本地分时数据...")

    # 加载沪深60分钟数据
    intraday_data = data_loader.load_intraday_data(
        source='hushen',
        timeframe='60min',
        months=6,
        symbols=['sh600000', 'sh600036', 'sz000001', 'sz000002', 'sh510300']  # 示例股票
    )

    # 3. 加载项目本地数据
    logger.info("\n[步骤2] 加载项目本地数据...")
    etf_data = data_loader.load_project_data('510300')

    # 4. 合并数据并创建特征
    logger.info("\n[步骤3] 特征工程...")

    all_features = []

    # 处理分时数据
    for symbol, df in intraday_data.items():
        features = feature_engineer.create_features(df)
        if features is not None and len(features) > 100:
            features['symbol'] = symbol
            all_features.append(features)
            logger.info(f"  {symbol}: {len(features)} 条特征数据")

    # 处理ETF数据
    if etf_data is not None:
        etf_features = feature_engineer.create_features(etf_data)
        if etf_features is not None:
            etf_features['symbol'] = '510300'
            all_features.append(etf_features)
            logger.info(f"  510300 ETF: {len(etf_features)} 条特征数据")

    if not all_features:
        logger.error("没有可用的特征数据，退出训练")
        return

    # 合并所有数据
    combined_data = pd.concat(all_features, ignore_index=True)
    logger.info(f"合并后总数据量: {len(combined_data)} 条")

    # 5. 准备训练数据
    logger.info("\n[步骤4] 准备训练数据...")

    feature_cols = [col for col in combined_data.columns if col not in
                   ['date', 'datetime', 'time', 'symbol', 'target_1d', 'target_5d', 'target_label',
                    'open', 'high', 'low', 'close', 'volume', 'amount', 'tr']]

    # 过滤掉非数值列
    numeric_cols = []
    for col in feature_cols:
        if combined_data[col].dtype in ['float64', 'float32', 'int64', 'int32']:
            numeric_cols.append(col)

    logger.info(f"使用 {len(numeric_cols)} 个数值特征")

    X = combined_data[numeric_cols].values
    y = combined_data['target_label'].values

    # 处理无穷值和NaN
    X = np.nan_to_num(X, nan=0, posinf=0, neginf=0)
    y = np.nan_to_num(y, nan=0)

    # 移除y中仍有NaN的行
    valid_mask = ~np.isnan(y)
    X = X[valid_mask]
    y = y[valid_mask]

    logger.info(f"有效数据量: {len(X)} 条")

    # 标准化
    from sklearn.preprocessing import StandardScaler
    scaler = StandardScaler()
    X = scaler.fit_transform(X)

    # 保存scaler
    import joblib
    joblib.dump(scaler, PROJECT_ROOT / 'data' / 'dl_models' / 'scaler_local.pkl')
    joblib.dump(numeric_cols, PROJECT_ROOT / 'data' / 'dl_models' / 'feature_cols_local.pkl')

    # 划分训练集和验证集
    from sklearn.model_selection import train_test_split
    X_train, X_val, y_train, y_val = train_test_split(X, y, test_size=0.2, random_state=42)

    logger.info(f"训练集: {len(X_train)} 条, 验证集: {len(X_val)} 条")
    logger.info(f"特征数量: {len(feature_cols)}")

    # 6. 训练机器学习模型
    logger.info("\n[步骤5] 训练机器学习模型...")
    sklearn_results = model_trainer.train_sklearn_models(X_train, y_train, X_val, y_val)

    # 7. 训练深度学习模型
    logger.info("\n[步骤6] 训练深度学习模型...")
    dl_results = model_trainer.train_deep_learning_models(X_train, y_train, X_val, y_val)

    # 8. 创建集成模型
    logger.info("\n[步骤7] 创建集成模型...")
    ensemble_result = model_trainer.create_ensemble(X_val, y_val)

    # 9. 策略参数优化
    logger.info("\n[步骤8] 策略参数优化...")

    # 使用ETF数据进行策略优化
    if etf_data is not None and len(etf_data) > 200:
        best_params = strategy_optimizer.optimize_ma_strategy(etf_data)
        strategy_optimizer.save_results(str(PROJECT_ROOT / 'data' / 'optimization_results_local.json'))

    # 10. 生成训练报告
    logger.info("\n[步骤9] 生成训练报告...")

    report = {
        'training_time': datetime.now().isoformat(),
        'data_info': {
            'total_samples': len(combined_data),
            'train_samples': len(X_train),
            'val_samples': len(X_val),
            'num_features': len(feature_cols),
            'symbols': list(intraday_data.keys())
        },
        'sklearn_results': {k: {'accuracy': v['accuracy'], 'auc': v['auc']}
                          for k, v in sklearn_results.items()},
        'dl_results': {k: {'accuracy': v['accuracy'], 'auc': v['auc']}
                      for k, v in dl_results.items()} if dl_results else {},
        'ensemble_result': {
            'accuracy': ensemble_result['accuracy'],
            'auc': ensemble_result['auc']
        } if ensemble_result else None,
        'best_strategy_params': strategy_optimizer.best_params
    }

    import json
    report_path = PROJECT_ROOT / 'data' / 'training_report_local.json'
    with open(report_path, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    logger.info(f"\n训练报告已保存: {report_path}")

    # 打印总结
    logger.info("\n" + "=" * 60)
    logger.info("训练完成总结")
    logger.info("=" * 60)

    logger.info("\n机器学习模型性能:")
    for name, result in sklearn_results.items():
        logger.info(f"  {name}: 准确率={result['accuracy']:.4f}, AUC={result['auc']:.4f}")

    if dl_results:
        logger.info("\n深度学习模型性能:")
        for name, result in dl_results.items():
            logger.info(f"  {name}: 准确率={result['accuracy']:.4f}, AUC={result['auc']:.4f}")

    if ensemble_result:
        logger.info(f"\n集成模型性能: 准确率={ensemble_result['accuracy']:.4f}, AUC={ensemble_result['auc']:.4f}")

    if strategy_optimizer.best_params:
        logger.info(f"\n最优策略参数:")
        for k, v in strategy_optimizer.best_params.items():
            if isinstance(v, float):
                logger.info(f"  {k}: {v:.4f}")
            else:
                logger.info(f"  {k}: {v}")

    logger.info("\n" + "=" * 60)
    logger.info("所有模型和结果已保存到 data/dl_models 目录")
    logger.info("=" * 60)

    return report


def run_quick_training():
    """快速训练模式（仅使用项目本地数据）"""
    logger.info("=" * 60)
    logger.info("快速训练模式 - 使用项目本地数据")
    logger.info("=" * 60)

    data_loader = LocalDataLoader()
    feature_engineer = FeatureEngineer()
    model_trainer = ModelTrainer()

    # 加载ETF数据
    etf_data = data_loader.load_project_data('510300')

    if etf_data is None or len(etf_data) < 100:
        logger.error("ETF数据不足，尝试从网络获取...")
        try:
            from data_get import get_stock_data
            etf_data = get_stock_data('510300', start_date='2023-01-01')
        except:
            logger.error("无法获取数据")
            return

    # 特征工程
    features = feature_engineer.create_features(etf_data)

    if features is None:
        logger.error("特征工程失败")
        return

    # 准备数据
    feature_cols = feature_engineer.feature_names
    # 过滤掉非数值列
    numeric_cols = []
    for col in feature_cols:
        if features[col].dtype in ['float64', 'float32', 'int64', 'int32']:
            numeric_cols.append(col)

    logger.info(f"使用 {len(numeric_cols)} 个数值特征")
    X = features[numeric_cols].values
    y = features['target_label'].values

    X = np.nan_to_num(X, nan=0, posinf=0, neginf=0)

    from sklearn.preprocessing import StandardScaler
    from sklearn.model_selection import train_test_split

    scaler = StandardScaler()
    X = scaler.fit_transform(X)

    X_train, X_val, y_train, y_val = train_test_split(X, y, test_size=0.2, random_state=42)

    # 训练模型
    results = model_trainer.train_sklearn_models(X_train, y_train, X_val, y_val)

    logger.info("\n训练完成!")
    for name, result in results.items():
        logger.info(f"  {name}: 准确率={result['accuracy']:.4f}")

    return results


# ==================== 主程序入口 ====================
if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='本地数据学习优化')
    parser.add_argument('--mode', type=str, default='full',
                       choices=['full', 'quick'],
                       help='训练模式: full=完整训练, quick=快速训练')
    parser.add_argument('--months', type=int, default=6,
                       help='加载最近几个月的数据')

    args = parser.parse_args()

    # 确保日志目录存在
    (PROJECT_ROOT / 'logs').mkdir(exist_ok=True)

    if args.mode == 'full':
        run_full_training()
    else:
        run_quick_training()

    print("\n完成! 查看日志: logs/local_training.log")
