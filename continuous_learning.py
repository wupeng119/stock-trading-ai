"""
持续学习优化系统
不断迭代优化模型，使用全部真实数据
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import os
os.chdir(r"C:\Users\55155\quant_trading_pdf")

import numpy as np
import pandas as pd
from pathlib import Path
import pickle
import zipfile
import logging
from datetime import datetime
import json
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier, ExtraTreesClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split, cross_val_score
import warnings
warnings.filterwarnings('ignore')

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class ContinuousLearner:
    """持续学习优化器"""

    def __init__(self):
        self.data_root = Path(r"D:\BaiduNetdiskDownload\A股分时数据\A股_分时数据_沪深")
        self.output_dir = Path('backtest_results')
        self.model_dir = Path('data/dl_models')
        self.output_dir.mkdir(exist_ok=True)
        self.model_dir.mkdir(parents=True, exist_ok=True)

        self.feature_cols = ['returns', 'ma5', 'ma10', 'ma20', 'std5', 'std10',
                            'vol_ratio', 'price_range', 'upper_shadow', 'lower_shadow',
                            'rsi', 'macd', 'macd_signal']

        self.best_accuracy = 0
        self.iteration = 0
        self.history = []

    def load_all_data(self, year=2024):
        """加载全部数据"""
        zip_file = self.data_root / "60分钟_按年汇总" / f"{year}_60min.zip"
        all_data = []

        with zipfile.ZipFile(zip_file, 'r') as zf:
            csv_files = [f for f in zf.namelist() if f.endswith('.csv')]
            logger.info(f"加载 {year} 年数据, 共 {len(csv_files)} 只股票")

            for i, csv_file in enumerate(csv_files):
                try:
                    with zf.open(csv_file) as f:
                        df = pd.read_csv(f)
                        if len(df) >= 30:
                            df['code'] = csv_file.replace('.csv', '').split('/')[-1]
                            all_data.append(df)
                except:
                    continue

                if (i + 1) % 1000 == 0:
                    logger.info(f"加载进度: {i+1}/{len(csv_files)}")

        return all_data

    def calculate_features(self, df):
        """计算特征"""
        df = df.copy()
        df['returns'] = df['close'].pct_change()
        df['ma5'] = df['close'].rolling(5).mean() / df['close']
        df['ma10'] = df['close'].rolling(10).mean() / df['close']
        df['ma20'] = df['close'].rolling(20).mean() / df['close']
        df['std5'] = df['close'].rolling(5).std() / df['close']
        df['std10'] = df['close'].rolling(10).std() / df['close']
        df['vol_ma5'] = df['volume'].rolling(5).mean()
        df['vol_ratio'] = df['volume'] / (df['vol_ma5'] + 1e-10)
        df['price_range'] = (df['high'] - df['low']) / df['close']
        df['upper_shadow'] = (df['high'] - df[['open', 'close']].max(axis=1)) / df['close']
        df['lower_shadow'] = (df[['open', 'close']].min(axis=1) - df['low']) / df['close']

        delta = df['close'].diff()
        gain = delta.where(delta > 0, 0).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        df['rsi'] = 100 - (100 / (1 + gain / (loss + 1e-10)))

        exp1 = df['close'].ewm(span=12).mean()
        exp2 = df['close'].ewm(span=26).mean()
        df['macd'] = exp1 - exp2
        df['macd_signal'] = df['macd'].ewm(span=9).mean()

        df['future_return'] = df['close'].shift(-5) / df['close'] - 1
        df['target'] = (df['future_return'] > 0.02).astype(int)

        return df

    def prepare_data(self, all_data):
        """准备训练数据"""
        X_list, y_list = [], []

        for i, df in enumerate(all_data):
            col_mapping = {'时间': 'datetime', '开盘价': 'open', '收盘价': 'close',
                          '最高价': 'high', '最低价': 'low', '成交量': 'volume'}
            df = df.rename(columns={k: v for k, v in col_mapping.items() if k in df.columns})
            df = df.sort_values('datetime').reset_index(drop=True)
            df = self.calculate_features(df).dropna()

            if len(df) > 0:
                X_list.append(df[self.feature_cols].values)
                y_list.append(df['target'].values)

        X = np.vstack(X_list)
        y = np.concatenate(y_list)
        X = np.nan_to_num(X, nan=0, posinf=0, neginf=0)

        return X, y

    def train_iteration(self, X, y, params):
        """单次训练迭代"""
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)

        # 根据参数训练模型
        if params['model_type'] == 'rf':
            model = RandomForestClassifier(
                n_estimators=params['n_estimators'],
                max_depth=params['max_depth'],
                min_samples_split=params['min_samples_split'],
                min_samples_leaf=params['min_samples_leaf'],
                n_jobs=-1,
                random_state=42
            )
        elif params['model_type'] == 'gb':
            model = GradientBoostingClassifier(
                n_estimators=params['n_estimators'],
                max_depth=params['max_depth'],
                learning_rate=params['learning_rate'],
                min_samples_split=params['min_samples_split'],
                random_state=42
            )
        elif params['model_type'] == 'et':
            model = ExtraTreesClassifier(
                n_estimators=params['n_estimators'],
                max_depth=params['max_depth'],
                min_samples_split=params['min_samples_split'],
                min_samples_leaf=params['min_samples_leaf'],
                n_jobs=-1,
                random_state=42
            )

        model.fit(X_train_scaled, y_train)
        accuracy = model.score(X_test_scaled, y_test)

        return model, scaler, accuracy

    def optimize(self, X, y, max_iterations=50):
        """持续优化"""
        logger.info("=" * 80)
        logger.info("开始持续学习优化")
        logger.info(f"样本数: {len(X):,}, 正样本比例: {y.mean()*100:.2f}%")
        logger.info("=" * 80)

        # 参数搜索空间
        param_grid = [
            # RandomForest变体
            {'model_type': 'rf', 'n_estimators': 100, 'max_depth': 10, 'min_samples_split': 50, 'min_samples_leaf': 20},
            {'model_type': 'rf', 'n_estimators': 200, 'max_depth': 15, 'min_samples_split': 50, 'min_samples_leaf': 20},
            {'model_type': 'rf', 'n_estimators': 300, 'max_depth': 20, 'min_samples_split': 30, 'min_samples_leaf': 10},
            {'model_type': 'rf', 'n_estimators': 150, 'max_depth': 12, 'min_samples_split': 100, 'min_samples_leaf': 30},
            {'model_type': 'rf', 'n_estimators': 250, 'max_depth': 18, 'min_samples_split': 40, 'min_samples_leaf': 15},

            # GradientBoosting变体
            {'model_type': 'gb', 'n_estimators': 100, 'max_depth': 6, 'learning_rate': 0.1, 'min_samples_split': 50},
            {'model_type': 'gb', 'n_estimators': 150, 'max_depth': 8, 'learning_rate': 0.1, 'min_samples_split': 50},
            {'model_type': 'gb', 'n_estimators': 200, 'max_depth': 10, 'learning_rate': 0.05, 'min_samples_split': 30},
            {'model_type': 'gb', 'n_estimators': 100, 'max_depth': 5, 'learning_rate': 0.15, 'min_samples_split': 100},
            {'model_type': 'gb', 'n_estimators': 250, 'max_depth': 8, 'learning_rate': 0.08, 'min_samples_split': 40},

            # ExtraTrees变体
            {'model_type': 'et', 'n_estimators': 100, 'max_depth': 15, 'min_samples_split': 50, 'min_samples_leaf': 20},
            {'model_type': 'et', 'n_estimators': 200, 'max_depth': 20, 'min_samples_split': 30, 'min_samples_leaf': 10},
            {'model_type': 'et', 'n_estimators': 150, 'max_depth': 18, 'min_samples_split': 40, 'min_samples_leaf': 15},
        ]

        best_model = None
        best_scaler = None
        best_params = None

        for i, params in enumerate(param_grid[:max_iterations]):
            self.iteration += 1
            logger.info(f"\n迭代 {self.iteration}: {params['model_type'].upper()} "
                       f"n={params['n_estimators']}, depth={params['max_depth']}")

            try:
                model, scaler, accuracy = self.train_iteration(X, y, params)

                self.history.append({
                    'iteration': self.iteration,
                    'params': params,
                    'accuracy': accuracy,
                    'timestamp': datetime.now().isoformat()
                })

                if accuracy > self.best_accuracy:
                    self.best_accuracy = accuracy
                    best_model = model
                    best_scaler = scaler
                    best_params = params
                    logger.info(f"  ★ 新最佳! 准确率: {accuracy*100:.2f}%")

                    # 保存最佳模型
                    with open(self.model_dir / 'best_model.pkl', 'wb') as f:
                        pickle.dump(model, f)
                    with open(self.model_dir / 'best_scaler.pkl', 'wb') as f:
                        pickle.dump(scaler, f)
                else:
                    logger.info(f"  准确率: {accuracy*100:.2f}% (最佳: {self.best_accuracy*100:.2f}%)")

            except Exception as e:
                logger.error(f"  训练失败: {e}")
                continue

        return best_model, best_scaler, best_params

    def run_continuous_learning(self, years=[2024, 2023], max_iterations=50):
        """运行持续学习"""
        # 加载多年数据
        all_data = []
        for year in years:
            try:
                year_data = self.load_all_data(year)
                all_data.extend(year_data)
                logger.info(f"{year}年: {len(year_data)} 只股票")
            except Exception as e:
                logger.warning(f"加载{year}年数据失败: {e}")

        logger.info(f"总计: {len(all_data)} 只股票数据")

        # 准备数据
        logger.info("\n准备训练数据...")
        X, y = self.prepare_data(all_data)
        logger.info(f"总样本: {len(X):,}")

        # 持续优化
        best_model, best_scaler, best_params = self.optimize(X, y, max_iterations)

        # 保存结果
        results = {
            'timestamp': datetime.now().isoformat(),
            'total_iterations': self.iteration,
            'best_accuracy': self.best_accuracy,
            'best_params': best_params,
            'history': self.history
        }

        with open(self.output_dir / 'continuous_learning_results.json', 'w') as f:
            json.dump(results, f, indent=2, default=str)

        # 打印总结
        print("\n" + "=" * 80)
        print("持续学习优化完成")
        print("=" * 80)
        print(f"总迭代次数: {self.iteration}")
        print(f"最佳准确率: {self.best_accuracy*100:.2f}%")
        print(f"最佳参数: {best_params}")
        print("=" * 80)

        return best_model, best_scaler


def main():
    learner = ContinuousLearner()
    learner.run_continuous_learning(years=[2024, 2023], max_iterations=50)


if __name__ == '__main__':
    main()
