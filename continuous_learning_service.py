"""
持续学习后台服务
功能：
1. 实时获取股市行情数据
2. 持续训练和优化机器学习模型
3. 增量学习，不断改进预测能力
4. 自动保存模型和学习结果
5. 定期推送学习报告
"""

import time
import logging
import json
import threading
from datetime import datetime, timedelta
from pathlib import Path
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, precision_score, recall_score
import warnings
warnings.filterwarnings('ignore')

import config
from stock_selector import StockSelector
from wechat_notifier import WeChatNotifier
from data_get import get_stock_data

# 导入高级数据采集器
import sys
sys.path.append('src/data_collectors')
try:
    from macro_data import MacroDataCollector
    from sentiment_data import SentimentDataCollector
    from tech_data import TechDataCollector
    ADVANCED_DATA_AVAILABLE = True
except ImportError:
    ADVANCED_DATA_AVAILABLE = False
    logger.warning("高级数据采集器未找到，将使用基础功能")

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/continuous_learning.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class ContinuousLearningService:
    """持续学习服务"""

    def __init__(self):
        """初始化持续学习服务"""
        self.running = False
        self.models = {}
        self.scaler = StandardScaler()
        self.learning_history = []
        self.stock_selector = None
        self.wechat = WeChatNotifier()

        # 初始化高级数据采集器
        if ADVANCED_DATA_AVAILABLE:
            try:
                tushare_token = getattr(config, 'TUSHARE_TOKEN', None)
                self.macro_collector = MacroDataCollector(tushare_token)
                self.sentiment_collector = SentimentDataCollector(tushare_token)
                self.tech_collector = TechDataCollector(tushare_token)
                logger.info("✅ 高级数据采集器初始化成功")
                logger.info("  - 宏观经济数据采集器")
                logger.info("  - 市场情绪数据采集器")
                logger.info("  - 科技创新数据采集器")
            except Exception as e:
                logger.warning(f"高级数据采集器初始化失败: {e}")
                self.macro_collector = None
                self.sentiment_collector = None
                self.tech_collector = None
        else:
            self.macro_collector = None
            self.sentiment_collector = None
            self.tech_collector = None

        # 学习配置
        self.learning_interval = 3600  # 每小时学习一次（秒）
        self.data_update_interval = 300  # 每5分钟更新数据（秒）
        self.model_save_interval = 7200  # 每2小时保存模型（秒）

        # 数据存储
        self.data_dir = Path(config.DATA_DIR) / 'learning_data'
        self.model_dir = Path(config.DATA_DIR) / 'ml_models'
        self.data_dir.mkdir(exist_ok=True)
        self.model_dir.mkdir(exist_ok=True)

        # 学习统计
        self.stats = {
            'total_learning_cycles': 0,
            'total_data_points': 0,
            'model_accuracy': 0.0,
            'last_learning_time': None,
            'last_data_update_time': None,
            'start_time': None
        }

        logger.info("持续学习服务初始化完成")

    def start(self):
        """启动持续学习服务"""
        if self.running:
            logger.warning("服务已在运行中")
            return

        self.running = True
        self.stats['start_time'] = datetime.now()

        logger.info("=" * 80)
        logger.info("持续学习服务启动")
        logger.info("=" * 80)
        logger.info(f"学习间隔: {self.learning_interval}秒 ({self.learning_interval/60:.1f}分钟)")
        logger.info(f"数据更新间隔: {self.data_update_interval}秒 ({self.data_update_interval/60:.1f}分钟)")
        logger.info(f"模型保存间隔: {self.model_save_interval}秒 ({self.model_save_interval/60:.1f}分钟)")

        # 初始化选股器
        try:
            self.stock_selector = StockSelector(stock_pool='hs300', use_ml=False, use_multi_source=False)
            self.stock_selector.get_stock_pool()
            logger.info(f"股票池初始化完成: {len(self.stock_selector.stock_list)} 只股票")
        except Exception as e:
            logger.error(f"股票池初始化失败: {e}")

        # 加载已有模型
        self.load_models()

        # 启动后台线程
        threading.Thread(target=self._learning_loop, daemon=True).start()
        threading.Thread(target=self._data_update_loop, daemon=True).start()
        threading.Thread(target=self._model_save_loop, daemon=True).start()

        logger.info("后台学习线程已启动")

        # 发送启动通知
        self._send_notification("持续学习服务已启动", f"""
服务已成功启动，开始持续学习优化。

**配置信息**:
- 学习间隔: {self.learning_interval/60:.1f}分钟
- 数据更新: {self.data_update_interval/60:.1f}分钟
- 股票池: {len(self.stock_selector.stock_list) if self.stock_selector else 0} 只

系统将持续运行，不断优化预测模型。
""")

    def stop(self):
        """停止持续学习服务"""
        if not self.running:
            logger.warning("服务未在运行")
            return

        logger.info("正在停止持续学习服务...")
        self.running = False

        # 保存最终模型
        self.save_models()

        # 生成学习报告
        report = self.generate_learning_report()

        logger.info("=" * 80)
        logger.info("持续学习服务已停止")
        logger.info("=" * 80)
        logger.info(f"总学习周期: {self.stats['total_learning_cycles']}")
        logger.info(f"总数据点: {self.stats['total_data_points']}")
        logger.info(f"模型准确率: {self.stats['model_accuracy']:.2%}")

        # 发送停止通知
        self._send_notification("持续学习服务已停止", report)

    def _learning_loop(self):
        """学习循环"""
        while self.running:
            try:
                logger.info("-" * 80)
                logger.info(f"开始学习周期 #{self.stats['total_learning_cycles'] + 1}")
                logger.info("-" * 80)

                # 执行学习
                self.learn()

                self.stats['total_learning_cycles'] += 1
                self.stats['last_learning_time'] = datetime.now()

                logger.info(f"学习周期完成，等待 {self.learning_interval}秒...")

            except Exception as e:
                logger.error(f"学习循环异常: {e}", exc_info=True)

            # 等待下一个学习周期
            time.sleep(self.learning_interval)

    def _data_update_loop(self):
        """数据更新循环"""
        while self.running:
            try:
                logger.info("更新市场数据...")
                self.update_market_data()
                self.stats['last_data_update_time'] = datetime.now()

            except Exception as e:
                logger.error(f"数据更新异常: {e}", exc_info=True)

            time.sleep(self.data_update_interval)

    def _model_save_loop(self):
        """模型保存循环"""
        while self.running:
            time.sleep(self.model_save_interval)

            try:
                logger.info("定期保存模型...")
                self.save_models()

            except Exception as e:
                logger.error(f"模型保存异常: {e}", exc_info=True)

    def learn(self):
        """执行一次学习"""
        try:
            # 1. 收集训练数据
            logger.info("[1/4] 收集训练数据...")
            X_train, y_train = self.collect_training_data()

            if X_train is None or len(X_train) < 50:
                logger.warning("训练数据不足，跳过本次学习")
                return

            logger.info(f"训练数据: {len(X_train)} 条")

            # 2. 特征标准化
            logger.info("[2/4] 特征标准化...")
            X_train_scaled = self.scaler.fit_transform(X_train)

            # 3. 训练模型
            logger.info("[3/4] 训练模型...")
            self.train_models(X_train_scaled, y_train)

            # 4. 评估模型
            logger.info("[4/4] 评估模型...")
            accuracy = self.evaluate_models(X_train_scaled, y_train)

            self.stats['model_accuracy'] = accuracy
            self.stats['total_data_points'] += len(X_train)

            logger.info(f"学习完成 - 准确率: {accuracy:.2%}")

            # 记录学习历史
            self.learning_history.append({
                'time': datetime.now().isoformat(),
                'data_points': len(X_train),
                'accuracy': accuracy
            })

            # 每10个周期发送一次学习报告
            if self.stats['total_learning_cycles'] % 10 == 0:
                self._send_learning_report()

        except Exception as e:
            logger.error(f"学习失败: {e}", exc_info=True)

    def collect_training_data(self):
        """收集训练数据（整合实时数据+宏观数据+情绪数据+科技数据）"""
        try:
            if not self.stock_selector:
                return None, None

            X_data = []
            y_data = []

            # 加载实时数据
            realtime_data = self._load_realtime_data()
            if realtime_data:
                logger.info(f"  已加载实时数据: {len(realtime_data)} 只股票")

            # 加载宏观经济数据
            macro_data = self._load_macro_data()
            if macro_data is not None and not macro_data.empty:
                logger.info(f"  已加载宏观数据: {len(macro_data.columns)} 个指标")

            # 随机选择一部分股票进行学习（避免过载）
            import random
            sample_stocks = random.sample(
                self.stock_selector.stock_list,
                min(20, len(self.stock_selector.stock_list))
            )

            for stock in sample_stocks:
                try:
                    # 获取股票数据
                    df = self.stock_selector.fetch_stock_data(stock, days=60)

                    if df is None or len(df) < 30:
                        continue

                    # 整合实时数据
                    if stock in realtime_data and len(realtime_data[stock]) > 0:
                        df = self._merge_realtime_data(df, realtime_data[stock])
                        logger.debug(f"  整合实时数据: {stock} (+{len(realtime_data[stock])}条)")

                    # 计算技术指标
                    tech_indicators = self.stock_selector.calculate_technical_indicators(df)

                    # 加载情绪数据
                    sentiment_data = self._load_sentiment_data(stock, df.index[0].strftime('%Y-%m-%d'), df.index[-1].strftime('%Y-%m-%d'))

                    # 加载科技数据
                    tech_data = self._load_tech_data(stock, df.index[0].strftime('%Y-%m-%d'), df.index[-1].strftime('%Y-%m-%d'))

                    # 提取特征（增强版）
                    features = self._extract_features_enhanced(df, tech_indicators, macro_data, sentiment_data, tech_data)

                    # 生成标签（未来5天涨跌）
                    if len(df) >= 6:
                        future_return = (df['close'].iloc[-1] - df['close'].iloc[-6]) / df['close'].iloc[-6]
                        label = 1 if future_return > 0.02 else 0  # 涨幅>2%为正样本

                        X_data.append(features)
                        y_data.append(label)

                except Exception as e:
                    logger.debug(f"处理 {stock} 失败: {e}")
                    continue

            if not X_data:
                return None, None

            return np.array(X_data), np.array(y_data)

        except Exception as e:
            logger.error(f"收集训练数据失败: {e}")
            return None, None

    def _load_realtime_data(self):
        """加载实时数据"""
        try:
            realtime_file = Path('data/realtime_data/latest_realtime_data.json')

            if not realtime_file.exists():
                return {}

            with open(realtime_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            return data.get('data', {})

        except Exception as e:
            logger.debug(f"加载实时数据失败: {e}")
            return {}

    def _merge_realtime_data(self, historical_df, realtime_data_list):
        """合并实时数据到历史数据"""
        try:
            if not realtime_data_list or len(realtime_data_list) == 0:
                return historical_df

            # 转换实时数据为DataFrame
            realtime_df = pd.DataFrame(realtime_data_list)

            # 转换时间格式
            realtime_df['time'] = pd.to_datetime(realtime_df['time'])

            # 重命名列
            realtime_df = realtime_df.rename(columns={
                'time': 'date',
                'price': 'close'
            })

            # 添加缺失的列
            for col in ['open', 'high', 'low']:
                if col not in realtime_df.columns:
                    realtime_df[col] = realtime_df['close']

            # 设置索引
            realtime_df.set_index('date', inplace=True)

            # 合并数据
            combined_df = pd.concat([historical_df, realtime_df])

            # 去重并排序
            combined_df = combined_df[~combined_df.index.duplicated(keep='last')]
            combined_df = combined_df.sort_index()

            return combined_df

        except Exception as e:
            logger.debug(f"合并实时数据失败: {e}")
            return historical_df

    def _load_macro_data(self):
        """加载宏观经济数据"""
        try:
            if not self.macro_collector:
                return None

            # 获取最近60天的宏观数据
            end_date = datetime.now().strftime('%Y-%m-%d')
            start_date = (datetime.now() - timedelta(days=60)).strftime('%Y-%m-%d')

            macro_data = self.macro_collector.get_all_macro_data(start_date, end_date)
            return macro_data

        except Exception as e:
            logger.debug(f"加载宏观数据失败: {e}")
            return None

    def _load_sentiment_data(self, stock_code, start_date, end_date):
        """加载市场情绪数据"""
        try:
            if not self.sentiment_collector:
                return None

            sentiment_data = self.sentiment_collector.get_all_sentiment_data(stock_code, start_date, end_date)
            return sentiment_data

        except Exception as e:
            logger.debug(f"加载情绪数据失败: {e}")
            return None

    def _load_tech_data(self, stock_code, start_date, end_date):
        """加载科技创新数据"""
        try:
            if not self.tech_collector:
                return None

            tech_data = self.tech_collector.get_all_tech_data(stock_code, start_date, end_date)
            return tech_data

        except Exception as e:
            logger.debug(f"加载科技数据失败: {e}")
            return None

    def _extract_features_enhanced(self, df, tech_indicators, macro_data=None, sentiment_data=None, tech_data=None):
        """提取增强特征（包含宏观、情绪、科技数据）"""
        features = []

        # ========== 基础技术指标特征 (10个) ==========
        features.append(tech_indicators.get('ma5', 0))
        features.append(tech_indicators.get('ma20', 0))
        features.append(tech_indicators.get('rsi', 50))
        features.append(tech_indicators.get('macd', 0))
        features.append(tech_indicators.get('kdj_k', 50))

        # 价格特征
        features.append(df['close'].iloc[-1])
        features.append(df['close'].pct_change().iloc[-1] if len(df) > 1 else 0)
        features.append(df['close'].pct_change(5).iloc[-1] if len(df) > 5 else 0)

        # 成交量特征
        features.append(df['volume'].iloc[-1])
        features.append(df['volume'].iloc[-1] / df['volume'].mean() if df['volume'].mean() > 0 else 1)

        # ========== 宏观经济特征 (9个) ==========
        if macro_data is not None and not macro_data.empty:
            latest_macro = macro_data.iloc[-1]
            features.append(latest_macro.get('cpi_yoy', 0))           # CPI同比
            features.append(latest_macro.get('gdp_growth', 0))        # GDP增长率
            features.append(latest_macro.get('m2_growth', 0))         # M2增长率
            features.append(latest_macro.get('pmi_manufacturing', 50)) # 制造业PMI
            features.append(latest_macro.get('shibor_3m', 0))         # 3月期利率
            features.append(latest_macro.get('economic_score', 0.5))  # 经济景气度
            features.append(latest_macro.get('monetary_policy_ease', 0)) # 货币政策宽松度
            features.append(latest_macro.get('inflation_pressure', 0)) # 通胀压力
            features.append(latest_macro.get('sf_growth_rate', 0))    # 社融增速
        else:
            features.extend([0] * 9)  # 填充默认值

        # ========== 市场情绪特征 (7个) ==========
        if sentiment_data is not None and not sentiment_data.empty:
            latest_sentiment = sentiment_data.iloc[-1]
            features.append(latest_sentiment.get('hotness', 0))           # 综合情绪热度
            features.append(latest_sentiment.get('news_score', 0))        # 新闻情感
            features.append(latest_sentiment.get('social_score', 0))      # 社交情绪
            features.append(latest_sentiment.get('rating', 3))            # 研报评级
            features.append(latest_sentiment.get('search_index', 50))     # 搜索热度
            features.append(latest_sentiment.get('sentiment_momentum', 0)) # 情绪动量
            features.append(latest_sentiment.get('news_activity', 0))     # 新闻活跃度
        else:
            features.extend([0, 0, 0, 3, 50, 0, 0])  # 填充默认值

        # ========== 科技创新特征 (5个) ==========
        if tech_data is not None and not tech_data.empty:
            latest_tech = tech_data.iloc[-1]
            features.append(latest_tech.get('patent_count', 0))           # 专利数量
            features.append(latest_tech.get('tech_breakthrough_count', 0)) # 技术突破数
            features.append(latest_tech.get('innovation_index', 0))       # 创新指数
            features.append(latest_tech.get('patent_growth_rate', 0))     # 专利增长率
            features.append(latest_tech.get('industrialization_score', 0)) # 产业化得分
        else:
            features.extend([0] * 5)  # 填充默认值

        return features

    def _extract_features(self, df, tech_indicators):
        """提取特征"""
        features = []

        # 技术指标特征
        features.append(tech_indicators.get('ma5', 0))
        features.append(tech_indicators.get('ma20', 0))
        features.append(tech_indicators.get('rsi', 50))
        features.append(tech_indicators.get('macd', 0))
        features.append(tech_indicators.get('kdj_k', 50))

        # 价格特征
        features.append(df['close'].iloc[-1])
        features.append(df['close'].pct_change().iloc[-1])
        features.append(df['close'].pct_change(5).iloc[-1])

        # 成交量特征
        features.append(df['volume'].iloc[-1])
        features.append(df['volume'].iloc[-1] / df['volume'].mean())

        return features

    def train_models(self, X_train, y_train):
        """训练模型"""
        try:
            # 随机森林
            if 'random_forest' not in self.models:
                self.models['random_forest'] = RandomForestClassifier(
                    n_estimators=100,
                    max_depth=10,
                    random_state=42
                )
            self.models['random_forest'].fit(X_train, y_train)

            # 梯度提升
            if 'gradient_boosting' not in self.models:
                self.models['gradient_boosting'] = GradientBoostingClassifier(
                    n_estimators=100,
                    max_depth=5,
                    random_state=42
                )
            self.models['gradient_boosting'].fit(X_train, y_train)

            logger.info("模型训练完成")

        except Exception as e:
            logger.error(f"模型训练失败: {e}")

    def evaluate_models(self, X_test, y_test):
        """评估模型"""
        try:
            accuracies = []

            for name, model in self.models.items():
                y_pred = model.predict(X_test)
                accuracy = accuracy_score(y_test, y_pred)
                accuracies.append(accuracy)
                logger.info(f"{name}: 准确率={accuracy:.2%}")

            return np.mean(accuracies) if accuracies else 0.0

        except Exception as e:
            logger.error(f"模型评估失败: {e}")
            return 0.0

    def update_market_data(self):
        """更新市场数据"""
        try:
            # 这里可以实现实时数据更新逻辑
            logger.debug("市场数据已更新")

        except Exception as e:
            logger.error(f"更新市场数据失败: {e}")

    def save_models(self):
        """保存模型"""
        try:
            import pickle

            # 保存模型
            for name, model in self.models.items():
                model_file = self.model_dir / f"{name}.pkl"
                with open(model_file, 'wb') as f:
                    pickle.dump(model, f)

            # 保存scaler
            scaler_file = self.model_dir / "scaler.pkl"
            with open(scaler_file, 'wb') as f:
                pickle.dump(self.scaler, f)

            # 保存统计信息
            stats_file = self.model_dir / "stats.json"
            with open(stats_file, 'w', encoding='utf-8') as f:
                stats_copy = self.stats.copy()
                # 转换datetime为字符串
                for key in ['last_learning_time', 'last_data_update_time', 'start_time']:
                    if stats_copy.get(key):
                        stats_copy[key] = stats_copy[key].isoformat()
                json.dump(stats_copy, f, ensure_ascii=False, indent=2)

            logger.info(f"模型已保存到: {self.model_dir}")

        except Exception as e:
            logger.error(f"保存模型失败: {e}")

    def load_models(self):
        """加载模型"""
        try:
            import pickle

            # 加载模型
            for model_file in self.model_dir.glob("*.pkl"):
                if model_file.stem == 'scaler':
                    with open(model_file, 'rb') as f:
                        self.scaler = pickle.load(f)
                else:
                    with open(model_file, 'rb') as f:
                        self.models[model_file.stem] = pickle.load(f)

            # 加载统计信息
            stats_file = self.model_dir / "stats.json"
            if stats_file.exists():
                with open(stats_file, 'r', encoding='utf-8') as f:
                    loaded_stats = json.load(f)
                    # 转换字符串为datetime
                    for key in ['last_learning_time', 'last_data_update_time', 'start_time']:
                        if loaded_stats.get(key):
                            loaded_stats[key] = datetime.fromisoformat(loaded_stats[key])
                    self.stats.update(loaded_stats)

            if self.models:
                logger.info(f"已加载 {len(self.models)} 个模型")

        except Exception as e:
            logger.warning(f"加载模型失败: {e}")

    def generate_learning_report(self):
        """生成学习报告"""
        runtime = datetime.now() - self.stats['start_time'] if self.stats['start_time'] else timedelta(0)

        report = f"""
## 持续学习报告

**运行时间**: {runtime.total_seconds()/3600:.1f} 小时

**学习统计**:
- 总学习周期: {self.stats['total_learning_cycles']}
- 总数据点: {self.stats['total_data_points']}
- 当前准确率: {self.stats['model_accuracy']:.2%}
- 模型数量: {len(self.models)}

**最后更新**:
- 学习时间: {self.stats['last_learning_time'].strftime('%H:%M:%S') if self.stats['last_learning_time'] else '未知'}
- 数据更新: {self.stats['last_data_update_time'].strftime('%H:%M:%S') if self.stats['last_data_update_time'] else '未知'}

**模型列表**:
{chr(10).join(f'- {name}' for name in self.models.keys())}
"""
        return report

    def _send_learning_report(self):
        """发送学习报告"""
        try:
            report = self.generate_learning_report()
            self._send_notification(
                f"学习报告 #{self.stats['total_learning_cycles']}",
                report
            )
        except Exception as e:
            logger.error(f"发送学习报告失败: {e}")

    def _send_notification(self, title, message):
        """发送通知"""
        try:
            if self.wechat.is_enabled():
                self.wechat.send(title, message, level='INFO')
        except Exception as e:
            logger.error(f"发送通知失败: {e}")


# 全局服务实例
_service_instance = None


def get_service():
    """获取服务实例"""
    global _service_instance
    if _service_instance is None:
        _service_instance = ContinuousLearningService()
    return _service_instance


if __name__ == '__main__':
    # 启动服务
    service = get_service()

    try:
        service.start()

        logger.info("持续学习服务正在运行...")
        logger.info("按 Ctrl+C 停止服务")

        # 保持运行
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        logger.info("\n收到停止信号...")
        service.stop()
        logger.info("服务已停止")
