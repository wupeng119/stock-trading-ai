"""
短线股票推荐模块
基于训练好的模型，推荐优质短线股票
"""
import numpy as np
import pandas as pd
import logging
from pathlib import Path
import pickle
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class ShortTermStockRecommender:
    """短线股票推荐器"""

    def __init__(self):
        """初始化"""
        self.models_dir = Path('data/models')
        self.dl_models_dir = Path('data/dl_models')
        self.stock_pool_file = Path('data/stock_pool.txt')

        # 加载模型
        self.ml_models = {}
        self.dl_models = None

    def load_ml_models(self):
        """加载机器学习模型"""
        logger.info("加载机器学习模型...")

        model_files = {
            'RandomForest': 'randomforest_model.pkl',
            'GradientBoosting': 'gradientboosting_model.pkl',
            'AdaBoost': 'adaboost_model.pkl'
        }

        for name, filename in model_files.items():
            model_path = self.models_dir / filename
            if model_path.exists():
                try:
                    with open(model_path, 'rb') as f:
                        self.ml_models[name] = pickle.load(f)
                    logger.info(f"  ✓ {name}")
                except Exception as e:
                    logger.warning(f"  ✗ {name}: {e}")

        logger.info(f"已加载 {len(self.ml_models)} 个机器学习模型")

    def load_dl_models(self):
        """加载深度学习模型"""
        try:
            from deep_learning_models import DeepLearningModels

            # 创建实例（需要知道序列长度和特征数）
            self.dl_models = DeepLearningModels(sequence_length=60, n_features=15)
            self.dl_models.load_models()

            logger.info("深度学习模型加载成功")
        except Exception as e:
            logger.warning(f"深度学习模型加载失败: {e}")
            self.dl_models = None

    def get_stock_pool(self):
        """获取股票池"""
        stocks = []

        if self.stock_pool_file.exists():
            with open(self.stock_pool_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#'):
                        stocks.append(line)

        logger.info(f"股票池: {len(stocks)} 只")
        return stocks

    def get_stock_name(self, stock_code):
        """获取股票名称"""
        try:
            # 尝试从Tushare获取
            import tushare as ts
            import config

            ts.set_token(config.TUSHARE_TOKEN)
            pro = ts.pro_api()

            df = pro.stock_basic(ts_code=stock_code, fields='ts_code,name')
            if df is not None and len(df) > 0:
                return df.iloc[0]['name']
        except:
            pass

        # 如果获取失败，返回代码
        return stock_code

    def get_stock_features(self, stock_code):
        """
        获取股票特征（从真实历史数据）
        """
        try:
            # 转换代码格式: 600000.SH -> sh600000
            if stock_code.endswith('.SH'):
                filename = 'sh' + stock_code.split('.')[0]
            elif stock_code.endswith('.SZ'):
                filename = 'sz' + stock_code.split('.')[0]
            else:
                return None

            # 读取历史数据
            data_file = Path('data/historical_data') / f'{filename}.csv'

            if not data_file.exists():
                logger.debug(f"数据文件不存在: {data_file}")
                return None

            df = pd.read_csv(data_file)

            if len(df) < 20:
                logger.debug(f"数据量不足: {stock_code}")
                return None

            # 取最近的数据
            df = df.tail(60)

            # 计算技术指标作为特征
            features = []

            # 1. 价格相关特征
            if 'close' in df.columns:
                close = df['close'].values
                features.append(close[-1])  # 最新收盘价
                features.append(np.mean(close[-5:]))  # 5日均价
                features.append(np.mean(close[-10:]))  # 10日均价
                features.append(np.mean(close[-20:]))  # 20日均价

                # 涨跌幅
                if len(close) > 1:
                    features.append((close[-1] - close[-2]) / close[-2])  # 日涨跌幅
                    features.append((close[-1] - close[-5]) / close[-5] if len(close) > 5 else 0)  # 5日涨跌幅
                else:
                    features.append(0)
                    features.append(0)
            else:
                features.extend([0] * 6)

            # 2. 成交量特征
            if 'volume' in df.columns:
                volume = df['volume'].values
                features.append(volume[-1])  # 最新成交量
                features.append(np.mean(volume[-5:]))  # 5日均量
                features.append(np.mean(volume[-20:]))  # 20日均量
            else:
                features.extend([0] * 3)

            # 3. 波动率
            if 'close' in df.columns and len(close) > 1:
                returns = np.diff(close) / close[:-1]
                features.append(np.std(returns))  # 收益率标准差
            else:
                features.append(0)

            # 4. 高低价差
            if 'high' in df.columns and 'low' in df.columns:
                high = df['high'].values
                low = df['low'].values
                features.append((high[-1] - low[-1]) / low[-1])  # 振幅
            else:
                features.append(0)

            # 5. 成交额
            if 'amount' in df.columns:
                amount = df['amount'].values
                features.append(amount[-1])  # 最新成交额
                features.append(np.mean(amount[-5:]))  # 5日均额
            else:
                features.extend([0] * 2)

            # 6. 换手率（如果有）
            if 'turnover' in df.columns:
                turnover = df['turnover'].values
                features.append(turnover[-1])
            else:
                features.append(0)

            # 确保特征数量为15
            while len(features) < 15:
                features.append(0)

            features = features[:15]

            return np.array(features)

        except Exception as e:
            logger.debug(f"获取 {stock_code} 特征失败: {e}")
            return None

    def predict_stock(self, stock_code):
        """
        预测单只股票
        返回: (stock_code, stock_name, score, predictions)
        """
        try:
            # 获取特征
            features = self.get_stock_features(stock_code)

            if features is None:
                return None

            X = features.reshape(1, -1)

            predictions = {}
            scores = []

            # 机器学习模型预测
            for name, model in self.ml_models.items():
                try:
                    proba = model.predict_proba(X)[0, 1]  # 上涨概率
                    predictions[name] = proba
                    scores.append(proba)
                except Exception as e:
                    logger.debug(f"{name} 预测失败: {e}")

            # 深度学习模型预测（如果可用）
            if self.dl_models:
                try:
                    for model_name in ['lstm', 'transformer', 'dnn']:
                        if model_name in self.dl_models.models:
                            pred = self.dl_models.predict(model_name, X)
                            proba = float(pred[0])
                            predictions[model_name.upper()] = proba
                            scores.append(proba)
                except Exception as e:
                    logger.debug(f"深度学习预测失败: {e}")

            # 计算综合得分（平均值）
            if len(scores) > 0:
                avg_score = np.mean(scores)
                stock_name = self.get_stock_name(stock_code)
                return (stock_code, stock_name, avg_score, predictions)
            else:
                return None

        except Exception as e:
            logger.debug(f"预测 {stock_code} 失败: {e}")
            return None

    def recommend_top_stock(self, top_n=1):
        """
        推荐最优股票

        参数:
            top_n: 推荐数量

        返回:
            list: [(stock_code, score, predictions), ...]
        """
        logger.info("=" * 80)
        logger.info("开始推荐短线股票")
        logger.info("=" * 80)

        # 加载模型
        self.load_ml_models()
        self.load_dl_models()

        if len(self.ml_models) == 0 and self.dl_models is None:
            logger.error("没有可用的模型")
            return []

        # 获取股票池
        stocks = self.get_stock_pool()

        if len(stocks) == 0:
            logger.error("股票池为空")
            return []

        # 随机选择一部分股票进行预测（避免时间过长）
        # 实际应该预测所有股票
        sample_size = min(100, len(stocks))
        import random
        sample_stocks = random.sample(stocks, sample_size)

        logger.info(f"从 {len(stocks)} 只股票中随机选择 {sample_size} 只进行预测")

        # 预测所有股票
        results = []
        for i, stock in enumerate(sample_stocks):
            if (i + 1) % 20 == 0:
                logger.info(f"  预测进度: {i+1}/{sample_size}")

            result = self.predict_stock(stock)
            if result is not None:  # 只添加成功预测的结果
                results.append(result)

        if len(results) == 0:
            logger.error("没有成功预测的股票")
            return []

        # 按得分排序
        results.sort(key=lambda x: x[2], reverse=True)  # 按score排序（第3个元素）

        # 返回前N只
        top_stocks = results[:top_n]

        logger.info("=" * 80)
        logger.info(f"推荐完成，共 {len(top_stocks)} 只股票")
        logger.info("=" * 80)

        return top_stocks

    def format_recommendation(self, stock_code, stock_name, score, predictions):
        """
        格式化推荐信息为微信消息

        返回:
            (title, message)
        """
        # 标题
        title = f"📈 短线推荐: {stock_name} ({stock_code})"

        # 消息内容（Markdown格式）
        message = f"""
## 股票信息
- **名称**: {stock_name}
- **代码**: {stock_code}
- **综合得分**: {score:.2%}
- **推荐时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## 模型预测

"""

        # 添加各模型预测
        for model_name, pred_score in predictions.items():
            message += f"- **{model_name}**: {pred_score:.2%}\n"

        message += f"""

## 投资建议
- **策略**: 短线操作
- **建议持仓**: 1-3天
- **止损位**: -3%
- **止盈位**: +5%

## 风险提示
⚠️ 本推荐基于模型预测，仅供参考，不构成投资建议。
⚠️ 股市有风险，投资需谨慎。
⚠️ 请根据自身风险承受能力做出投资决策。

---
*由智能量化交易系统自动生成*
"""

        return title, message


if __name__ == '__main__':
    # 测试
    logging.basicConfig(level=logging.INFO)

    recommender = ShortTermStockRecommender()
    top_stocks = recommender.recommend_top_stock(top_n=1)

    if len(top_stocks) > 0:
        stock_code, score, predictions = top_stocks[0]
        title, message = recommender.format_recommendation(stock_code, score, predictions)

        print("=" * 80)
        print(title)
        print("=" * 80)
        print(message)
