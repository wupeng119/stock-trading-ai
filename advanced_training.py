"""
高级模型训练 - 综合优化版本
包含:
1. 扩展特征工程 (KDJ, OBV, 威廉指标, 时间特征)
2. Optuna超参数调优
3. Stacking集成 (LightGBM + XGBoost + RandomForest)
4. 多日标签预测 (1日/3日/5日)
5. 回测验证系统
"""

import os
import sys
import time
import warnings
import logging
from pathlib import Path
from datetime import datetime
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional

warnings.filterwarnings('ignore')

# 设置日志
log_dir = Path('logs')
log_dir.mkdir(exist_ok=True)
log_file = log_dir / f'advanced_training_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file, encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


# ============================================================================
# 1. 扩展特征工程
# ============================================================================

def add_kdj(df: pd.DataFrame, n: int = 9) -> pd.DataFrame:
    """计算KDJ指标"""
    low_n = df['low'].rolling(window=n).min()
    high_n = df['high'].rolling(window=n).max()
    rsv = (df['close'] - low_n) / (high_n - low_n + 1e-10) * 100

    df['kdj_k'] = rsv.ewm(com=2, adjust=False).mean()
    df['kdj_d'] = df['kdj_k'].ewm(com=2, adjust=False).mean()
    df['kdj_j'] = 3 * df['kdj_k'] - 2 * df['kdj_d']
    return df


def add_obv(df: pd.DataFrame) -> pd.DataFrame:
    """计算OBV能量潮"""
    obv = [0]
    for i in range(1, len(df)):
        if df['close'].iloc[i] > df['close'].iloc[i-1]:
            obv.append(obv[-1] + df['volume'].iloc[i])
        elif df['close'].iloc[i] < df['close'].iloc[i-1]:
            obv.append(obv[-1] - df['volume'].iloc[i])
        else:
            obv.append(obv[-1])
    df['obv'] = obv
    df['obv_ma'] = df['obv'].rolling(window=20).mean()
    df['obv_signal'] = (df['obv'] > df['obv_ma']).astype(int)
    return df


def add_williams_r(df: pd.DataFrame, n: int = 14) -> pd.DataFrame:
    """计算威廉指标"""
    high_n = df['high'].rolling(window=n).max()
    low_n = df['low'].rolling(window=n).min()
    df['williams_r'] = (high_n - df['close']) / (high_n - low_n + 1e-10) * -100
    return df


def add_cci(df: pd.DataFrame, n: int = 20) -> pd.DataFrame:
    """计算CCI顺势指标"""
    tp = (df['high'] + df['low'] + df['close']) / 3
    ma_tp = tp.rolling(window=n).mean()
    md = tp.rolling(window=n).apply(lambda x: np.abs(x - x.mean()).mean())
    df['cci'] = (tp - ma_tp) / (0.015 * md + 1e-10)
    return df


def add_time_features(df: pd.DataFrame) -> pd.DataFrame:
    """添加时间特征"""
    if 'date' in df.columns:
        df['date'] = pd.to_datetime(df['date'])
        df['day_of_week'] = df['date'].dt.dayofweek
        df['month'] = df['date'].dt.month
        df['quarter'] = df['date'].dt.quarter
        df['is_month_start'] = df['date'].dt.is_month_start.astype(int)
        df['is_month_end'] = df['date'].dt.is_month_end.astype(int)
    return df


def add_market_features(df: pd.DataFrame) -> pd.DataFrame:
    """添加市场情绪特征"""
    # 涨跌幅排名特征
    df['return_rank'] = df['change_pct'].rolling(window=20).apply(
        lambda x: (x.iloc[-1] > x).sum() / len(x) if len(x) > 0 else 0.5
    )

    # 波动率特征
    df['volatility_20'] = df['change_pct'].rolling(window=20).std()
    df['volatility_ratio'] = df['volatility_20'] / (df['volatility_20'].rolling(window=60).mean() + 1e-10)

    # 成交量异常
    df['volume_zscore'] = (df['volume'] - df['volume'].rolling(window=20).mean()) / (
        df['volume'].rolling(window=20).std() + 1e-10
    )

    return df


def prepare_extended_features(df: pd.DataFrame) -> pd.DataFrame:
    """准备扩展特征"""
    # 基础特征
    df['return_1d'] = df['close'].pct_change()
    df['return_5d'] = df['close'].pct_change(5)
    df['return_10d'] = df['close'].pct_change(10)
    df['return_20d'] = df['close'].pct_change(20)

    # 均线
    for period in [5, 10, 20, 60]:
        df[f'ma_{period}'] = df['close'].rolling(window=period).mean()
        df[f'ma_ratio_{period}'] = df['close'] / (df[f'ma_{period}'] + 1e-10)

    # MACD
    exp12 = df['close'].ewm(span=12, adjust=False).mean()
    exp26 = df['close'].ewm(span=26, adjust=False).mean()
    df['macd'] = exp12 - exp26
    df['macd_signal'] = df['macd'].ewm(span=9, adjust=False).mean()
    df['macd_hist'] = df['macd'] - df['macd_signal']

    # RSI
    delta = df['close'].diff()
    gain = delta.where(delta > 0, 0).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    df['rsi'] = 100 - (100 / (1 + gain / (loss + 1e-10)))

    # 布林带
    df['bb_mid'] = df['close'].rolling(window=20).mean()
    df['bb_std'] = df['close'].rolling(window=20).std()
    df['bb_upper'] = df['bb_mid'] + 2 * df['bb_std']
    df['bb_lower'] = df['bb_mid'] - 2 * df['bb_std']
    df['bb_width'] = (df['bb_upper'] - df['bb_lower']) / (df['bb_mid'] + 1e-10)
    df['bb_position'] = (df['close'] - df['bb_lower']) / (df['bb_upper'] - df['bb_lower'] + 1e-10)

    # ATR
    high_low = df['high'] - df['low']
    high_close = np.abs(df['high'] - df['close'].shift())
    low_close = np.abs(df['low'] - df['close'].shift())
    tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    df['atr'] = tr.rolling(window=14).mean()
    df['atr_ratio'] = df['atr'] / (df['close'] + 1e-10)

    # 新增指标
    df = add_kdj(df)
    df = add_obv(df)
    df = add_williams_r(df)
    df = add_cci(df)
    df = add_time_features(df)
    df = add_market_features(df)

    return df


# ============================================================================
# 2. 多日标签
# ============================================================================

def create_multi_day_labels(df: pd.DataFrame, days: List[int] = [1, 3, 5]) -> pd.DataFrame:
    """创建多日涨跌标签"""
    for d in days:
        future_return = df['close'].shift(-d) / df['close'] - 1
        df[f'label_{d}d'] = (future_return > 0).astype(int)
        df[f'return_{d}d_future'] = future_return
    return df


# ============================================================================
# 3. 数据加载与过滤
# ============================================================================

def load_and_filter_data(data_dirs: List[str], min_volume: float = 1e5,
                         min_records: int = 100) -> pd.DataFrame:
    """加载并过滤数据"""
    all_data = []

    for data_dir in data_dirs:
        data_path = Path(data_dir)
        if not data_path.exists():
            continue

        files = list(data_path.glob('*.csv'))
        logger.info(f"从 {data_dir} 加载 {len(files)} 个文件")

        for i, file in enumerate(files):
            try:
                df = pd.read_csv(file)

                # 标准化列名
                col_map = {
                    '日期': 'date', '开盘': 'open', '收盘': 'close',
                    '最高': 'high', '最低': 'low', '成交量': 'volume',
                    '成交额': 'amount', '涨跌幅': 'change_pct'
                }
                df = df.rename(columns=col_map)
                df.columns = df.columns.str.lower()

                # 检查必要列
                required = ['date', 'open', 'high', 'low', 'close', 'volume']
                if not all(col in df.columns for col in required):
                    continue

                # 添加change_pct如果不存在
                if 'change_pct' not in df.columns:
                    df['change_pct'] = df['close'].pct_change() * 100

                # 过滤低流动性
                avg_volume = df['volume'].mean()
                if avg_volume < min_volume:
                    continue

                # 过滤记录数不足
                if len(df) < min_records:
                    continue

                # 添加股票代码
                df['stock_code'] = file.stem
                all_data.append(df)

                if (i + 1) % 500 == 0:
                    logger.info(f"  已加载: {i+1}/{len(files)}, 有效: {len(all_data)}")

            except Exception as e:
                continue

    if not all_data:
        return pd.DataFrame()

    combined = pd.concat(all_data, ignore_index=True)
    logger.info(f"总计加载: {len(combined)} 条记录, {len(all_data)} 只股票")
    return combined


# ============================================================================
# 4. Optuna超参数调优
# ============================================================================

def optuna_lgb_objective(trial, X_train, y_train, X_val, y_val):
    """LightGBM Optuna目标函数"""
    import lightgbm as lgb
    from sklearn.metrics import roc_auc_score

    params = {
        'objective': 'binary',
        'metric': 'auc',
        'verbosity': -1,
        'n_estimators': trial.suggest_int('n_estimators', 100, 500),
        'max_depth': trial.suggest_int('max_depth', 4, 12),
        'learning_rate': trial.suggest_float('learning_rate', 0.01, 0.2, log=True),
        'num_leaves': trial.suggest_int('num_leaves', 16, 128),
        'subsample': trial.suggest_float('subsample', 0.6, 1.0),
        'colsample_bytree': trial.suggest_float('colsample_bytree', 0.6, 1.0),
        'reg_alpha': trial.suggest_float('reg_alpha', 1e-8, 10.0, log=True),
        'reg_lambda': trial.suggest_float('reg_lambda', 1e-8, 10.0, log=True),
        'n_jobs': -1
    }

    model = lgb.LGBMClassifier(**params)
    model.fit(X_train, y_train, eval_set=[(X_val, y_val)],
              callbacks=[lgb.early_stopping(30, verbose=False)])

    y_pred = model.predict_proba(X_val)[:, 1]
    return roc_auc_score(y_val, y_pred)


def optuna_xgb_objective(trial, X_train, y_train, X_val, y_val):
    """XGBoost Optuna目标函数"""
    import xgboost as xgb
    from sklearn.metrics import roc_auc_score

    params = {
        'objective': 'binary:logistic',
        'eval_metric': 'auc',
        'n_estimators': trial.suggest_int('n_estimators', 100, 500),
        'max_depth': trial.suggest_int('max_depth', 4, 12),
        'learning_rate': trial.suggest_float('learning_rate', 0.01, 0.2, log=True),
        'subsample': trial.suggest_float('subsample', 0.6, 1.0),
        'colsample_bytree': trial.suggest_float('colsample_bytree', 0.6, 1.0),
        'reg_alpha': trial.suggest_float('reg_alpha', 1e-8, 10.0, log=True),
        'reg_lambda': trial.suggest_float('reg_lambda', 1e-8, 10.0, log=True),
        'n_jobs': -1,
        'early_stopping_rounds': 30
    }

    model = xgb.XGBClassifier(**params)
    model.fit(X_train, y_train, eval_set=[(X_val, y_val)], verbose=False)

    y_pred = model.predict_proba(X_val)[:, 1]
    return roc_auc_score(y_val, y_pred)


def run_optuna_tuning(X_train, y_train, X_val, y_val, n_trials: int = 30):
    """运行Optuna调优"""
    import optuna
    optuna.logging.set_verbosity(optuna.logging.WARNING)

    logger.info("开始 LightGBM 超参数调优...")
    lgb_study = optuna.create_study(direction='maximize')
    lgb_study.optimize(
        lambda trial: optuna_lgb_objective(trial, X_train, y_train, X_val, y_val),
        n_trials=n_trials, show_progress_bar=False
    )
    logger.info(f"LightGBM 最佳AUC: {lgb_study.best_value:.4f}")
    logger.info(f"LightGBM 最佳参数: {lgb_study.best_params}")

    logger.info("开始 XGBoost 超参数调优...")
    xgb_study = optuna.create_study(direction='maximize')
    xgb_study.optimize(
        lambda trial: optuna_xgb_objective(trial, X_train, y_train, X_val, y_val),
        n_trials=n_trials, show_progress_bar=False
    )
    logger.info(f"XGBoost 最佳AUC: {xgb_study.best_value:.4f}")
    logger.info(f"XGBoost 最佳参数: {xgb_study.best_params}")

    return lgb_study.best_params, xgb_study.best_params


# ============================================================================
# 5. Stacking集成模型
# ============================================================================

def train_stacking_ensemble(X_train, y_train, X_test, y_test,
                            lgb_params: dict = None, xgb_params: dict = None):
    """训练Stacking集成模型"""
    import lightgbm as lgb
    import xgboost as xgb
    from sklearn.ensemble import RandomForestClassifier, StackingClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import accuracy_score, roc_auc_score

    logger.info("=" * 60)
    logger.info("训练 Stacking 集成模型")
    logger.info("=" * 60)

    # 基础模型
    if lgb_params:
        lgb_model = lgb.LGBMClassifier(**lgb_params, n_jobs=-1, verbosity=-1)
    else:
        lgb_model = lgb.LGBMClassifier(
            n_estimators=300, max_depth=8, learning_rate=0.05,
            num_leaves=63, n_jobs=-1, verbosity=-1
        )

    if xgb_params:
        xgb_model = xgb.XGBClassifier(**xgb_params, n_jobs=-1, eval_metric='logloss')
    else:
        xgb_model = xgb.XGBClassifier(
            n_estimators=300, max_depth=8, learning_rate=0.05,
            n_jobs=-1, eval_metric='logloss'
        )

    rf_model = RandomForestClassifier(
        n_estimators=200, max_depth=10, min_samples_split=10,
        n_jobs=-1, random_state=42
    )

    # Stacking
    estimators = [
        ('lgb', lgb_model),
        ('xgb', xgb_model),
        ('rf', rf_model)
    ]

    stacking = StackingClassifier(
        estimators=estimators,
        final_estimator=LogisticRegression(max_iter=1000),
        cv=3, n_jobs=-1, passthrough=False
    )

    logger.info("训练 Stacking 模型 (LightGBM + XGBoost + RandomForest)...")
    stacking.fit(X_train, y_train)

    # 评估
    y_pred = stacking.predict(X_test)
    y_prob = stacking.predict_proba(X_test)[:, 1]

    acc = accuracy_score(y_test, y_pred)
    auc = roc_auc_score(y_test, y_prob)

    logger.info(f"Stacking 集成: 准确率={acc*100:.2f}%, AUC={auc:.4f}")

    # 单独评估各基础模型
    results = {'stacking': {'accuracy': acc, 'auc': auc}}

    for name, model in estimators:
        logger.info(f"训练 {name.upper()}...")
        model.fit(X_train, y_train)
        pred = model.predict(X_test)
        prob = model.predict_proba(X_test)[:, 1]
        m_acc = accuracy_score(y_test, pred)
        m_auc = roc_auc_score(y_test, prob)
        results[name] = {'accuracy': m_acc, 'auc': m_auc}
        logger.info(f"  {name.upper()}: 准确率={m_acc*100:.2f}%, AUC={m_auc:.4f}")

    return stacking, results


# ============================================================================
# 6. 回测系统
# ============================================================================

class Backtester:
    """回测系统"""

    def __init__(self, initial_capital: float = 1000000):
        self.initial_capital = initial_capital
        self.results = {}

    def run_backtest(self, df: pd.DataFrame, predictions: np.ndarray,
                     probabilities: np.ndarray, top_n: int = 10,
                     hold_days: int = 1) -> Dict:
        """
        运行回测
        df: 包含date, stock_code, close, return_1d_future等列
        predictions: 模型预测 (0/1)
        probabilities: 预测概率
        top_n: 每天选择概率最高的N只股票
        hold_days: 持仓天数
        """
        df = df.copy()
        df['prediction'] = predictions
        df['probability'] = probabilities

        # 按日期分组
        dates = sorted(df['date'].unique())
        logger.info(f"回测日期范围: {dates[0]} - {dates[-1]}, 共 {len(dates)} 天")

        portfolio_values = [self.initial_capital]
        daily_returns = []
        trades = []

        for i, date in enumerate(dates[:-hold_days]):
            # 当天预测为涨的股票，按概率排序
            day_df = df[df['date'] == date]
            buy_candidates = day_df[day_df['prediction'] == 1].nlargest(top_n, 'probability')

            if len(buy_candidates) == 0:
                portfolio_values.append(portfolio_values[-1])
                daily_returns.append(0)
                continue

            # 计算收益 (使用未来收益)
            if f'return_{hold_days}d_future' in buy_candidates.columns:
                avg_return = buy_candidates[f'return_{hold_days}d_future'].mean()
            else:
                avg_return = buy_candidates['return_1d_future'].mean() if 'return_1d_future' in buy_candidates.columns else 0

            if pd.isna(avg_return):
                avg_return = 0

            daily_returns.append(avg_return)
            new_value = portfolio_values[-1] * (1 + avg_return)
            portfolio_values.append(new_value)

            trades.append({
                'date': date,
                'n_stocks': len(buy_candidates),
                'avg_prob': buy_candidates['probability'].mean(),
                'return': avg_return
            })

        # 计算指标
        portfolio_values = np.array(portfolio_values)
        daily_returns = np.array(daily_returns)

        total_return = (portfolio_values[-1] / self.initial_capital - 1) * 100
        annual_return = total_return * (252 / len(daily_returns)) if len(daily_returns) > 0 else 0

        # 夏普比率
        if len(daily_returns) > 0 and daily_returns.std() > 0:
            sharpe = np.sqrt(252) * daily_returns.mean() / daily_returns.std()
        else:
            sharpe = 0

        # 最大回撤
        peak = np.maximum.accumulate(portfolio_values)
        drawdown = (peak - portfolio_values) / peak
        max_drawdown = drawdown.max() * 100

        # 胜率
        win_rate = (daily_returns > 0).sum() / len(daily_returns) * 100 if len(daily_returns) > 0 else 0

        self.results = {
            'total_return': total_return,
            'annual_return': annual_return,
            'sharpe_ratio': sharpe,
            'max_drawdown': max_drawdown,
            'win_rate': win_rate,
            'n_trades': len(trades),
            'portfolio_values': portfolio_values,
            'daily_returns': daily_returns
        }

        return self.results

    def print_results(self):
        """打印回测结果"""
        if not self.results:
            logger.warning("没有回测结果")
            return

        logger.info("=" * 60)
        logger.info("回测结果")
        logger.info("=" * 60)
        logger.info(f"总收益率: {self.results['total_return']:.2f}%")
        logger.info(f"年化收益率: {self.results['annual_return']:.2f}%")
        logger.info(f"夏普比率: {self.results['sharpe_ratio']:.2f}")
        logger.info(f"最大回撤: {self.results['max_drawdown']:.2f}%")
        logger.info(f"胜率: {self.results['win_rate']:.2f}%")
        logger.info(f"交易天数: {self.results['n_trades']}")


# ============================================================================
# 7. 主函数
# ============================================================================

def prepare_features_and_labels(df: pd.DataFrame, label_days: int = 1):
    """准备特征和标签"""
    logger.info("准备扩展特征...")

    all_features = []
    stocks = df['stock_code'].unique()

    for i, stock in enumerate(stocks):
        stock_df = df[df['stock_code'] == stock].copy()
        stock_df = stock_df.sort_values('date')

        # 添加扩展特征
        stock_df = prepare_extended_features(stock_df)
        stock_df = create_multi_day_labels(stock_df, [1, 3, 5])

        all_features.append(stock_df)

        if (i + 1) % 500 == 0:
            logger.info(f"  进度: {i+1}/{len(stocks)}")

    combined = pd.concat(all_features, ignore_index=True)

    # 特征列
    feature_cols = [
        'return_1d', 'return_5d', 'return_10d', 'return_20d',
        'ma_ratio_5', 'ma_ratio_10', 'ma_ratio_20', 'ma_ratio_60',
        'macd', 'macd_signal', 'macd_hist', 'rsi',
        'bb_width', 'bb_position', 'atr_ratio',
        'kdj_k', 'kdj_d', 'kdj_j', 'williams_r', 'cci',
        'obv_signal', 'return_rank', 'volatility_ratio', 'volume_zscore',
        'day_of_week', 'month', 'quarter', 'is_month_start', 'is_month_end'
    ]

    # 过滤存在的列
    feature_cols = [c for c in feature_cols if c in combined.columns]
    label_col = f'label_{label_days}d'

    # 删除缺失值
    combined = combined.dropna(subset=feature_cols + [label_col])

    X = combined[feature_cols].values
    y = combined[label_col].values

    logger.info(f"特征准备完成: {len(X)} 样本, {len(feature_cols)} 特征")
    logger.info(f"正样本比例: {y.mean()*100:.2f}%")

    return X, y, combined, feature_cols


def main():
    """主函数"""
    logger.info("=" * 70)
    logger.info("高级模型训练 - 综合优化版本")
    logger.info("=" * 70)

    # 1. 加载数据
    data_dirs = ['data/historical_data', 'data/金融数据']
    df = load_and_filter_data(data_dirs, min_volume=1e5, min_records=100)

    if df.empty:
        logger.error("没有加载到数据")
        return

    # 2. 准备特征
    X, y, df_full, feature_cols = prepare_features_and_labels(df, label_days=1)

    # 3. 划分数据
    from sklearn.model_selection import train_test_split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    # 进一步划分验证集用于调参
    X_train_opt, X_val, y_train_opt, y_val = train_test_split(
        X_train, y_train, test_size=0.2, random_state=42
    )

    logger.info(f"训练集: {len(X_train)} 样本")
    logger.info(f"验证集: {len(X_val)} 样本")
    logger.info(f"测试集: {len(X_test)} 样本")

    # 4. Optuna调参 (可选，耗时较长)
    try:
        import optuna
        logger.info("\n" + "=" * 60)
        logger.info("Optuna 超参数调优")
        logger.info("=" * 60)
        lgb_params, xgb_params = run_optuna_tuning(
            X_train_opt, y_train_opt, X_val, y_val, n_trials=30
        )
    except ImportError:
        logger.warning("Optuna 未安装，使用默认参数")
        lgb_params, xgb_params = None, None

    # 5. 训练Stacking集成
    stacking_model, results = train_stacking_ensemble(
        X_train, y_train, X_test, y_test, lgb_params, xgb_params
    )

    # 6. 回测验证
    logger.info("\n" + "=" * 60)
    logger.info("回测验证")
    logger.info("=" * 60)

    # 准备回测数据
    test_indices = df_full.index[-len(X_test):]
    backtest_df = df_full.loc[test_indices].copy()
    predictions = stacking_model.predict(X_test)
    probabilities = stacking_model.predict_proba(X_test)[:, 1]

    backtester = Backtester(initial_capital=1000000)
    bt_results = backtester.run_backtest(
        backtest_df, predictions, probabilities, top_n=10, hold_days=1
    )
    backtester.print_results()

    # 7. 保存模型
    import joblib
    model_dir = Path('data/dl_models')
    model_dir.mkdir(parents=True, exist_ok=True)

    joblib.dump(stacking_model, model_dir / 'stacking_model.pkl')
    joblib.dump(feature_cols, model_dir / 'feature_cols.pkl')

    logger.info(f"\n模型已保存到: {model_dir}")

    # 8. 总结
    logger.info("\n" + "=" * 70)
    logger.info("训练完成!")
    logger.info("=" * 70)

    best_model = max(results.items(), key=lambda x: x[1]['accuracy'])
    logger.info(f"最佳模型: {best_model[0].upper()}")
    logger.info(f"  准确率: {best_model[1]['accuracy']*100:.2f}%")
    logger.info(f"  AUC: {best_model[1]['auc']:.4f}")

    return stacking_model, results, bt_results


if __name__ == '__main__':
    main()
