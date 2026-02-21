"""
完整智能量化交易系统 - 整合版
功能：
1. 稳定实时数据下载
2. 所有机器学习模型（RandomForest, GradientBoosting, AdaBoost, XGBoost）
3. 深度学习模型（LSTM, Transformer, DNN）
4. 神经网络预测
5. 实时股票推荐
6. 交易日每2小时微信推送
"""

import time
import logging
import json
import threading
import schedule
from datetime import datetime, time as dt_time
from pathlib import Path
from collections import deque
import warnings
import traceback
import pandas as pd
import numpy as np
warnings.filterwarnings('ignore')

# 导入数据获取
from sina_data_fetcher import SinaDataFetcher

# 导入通知
try:
    from wechat_notifier import WeChatNotifier
    WECHAT_AVAILABLE = True
except:
    WECHAT_AVAILABLE = False
    print("微信通知不可用")

# 导入机器学习模型
try:
    from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier, AdaBoostClassifier
    from sklearn.preprocessing import StandardScaler
    import pickle
    ML_AVAILABLE = True
    try:
        import xgboost as xgb
        XGBOOST_AVAILABLE = True
    except:
        XGBOOST_AVAILABLE = False
except Exception as e:
    ML_AVAILABLE = False
    StandardScaler = None
    print(f"机器学习模块不可用: {e}")

# 导入深度学习模型
try:
    from deep_learning_models import DeepLearningModels
    DL_AVAILABLE = True
except:
    DL_AVAILABLE = False
    print("深度学习模块不可用")

# 导入新闻情感分析模块
try:
    from news_analyzer import NewsAnalyzer
    NEWS_AVAILABLE = True
except:
    NEWS_AVAILABLE = False
    print("新闻情感分析模块不可用")

# 配置日志
log_dir = Path('logs')
log_dir.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/integrated_system.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class IntegratedQuantSystem:
    """完整智能量化交易系统"""

    def __init__(self):
        """初始化系统"""
        self.running = False

        # 数据获取器
        self.data_fetcher = SinaDataFetcher(timeout=10, retry_times=5)

        # 微信通知
        self.wechat = WeChatNotifier() if WECHAT_AVAILABLE else None

        # 监控股票列表
        self.watch_list = self._load_watch_list()

        # 实时数据缓存
        self.realtime_data = {code: deque(maxlen=1000) for code in self.watch_list}

        # 机器学习模型
        self.ml_models = {}
        self.scaler = StandardScaler() if ML_AVAILABLE and StandardScaler else None

        # 深度学习模型
        self.dl_models = None

        # 新闻情感分析器
        self.news_analyzer = NewsAnalyzer() if NEWS_AVAILABLE else None
        self.market_sentiment = {'score': 0, 'sentiment': 'neutral'}

        # 配置
        self.update_interval = 60  # 数据更新间隔（秒）
        self.recommend_interval = 7200  # 推荐间隔（秒，2小时）

        # 数据存储
        self.data_dir = Path('data/integrated_system')
        self.data_dir.mkdir(exist_ok=True, parents=True)

        self.model_dir = Path('data/ml_models')
        self.model_dir.mkdir(exist_ok=True, parents=True)

        # 统计信息
        self.stats = {
            'start_time': None,
            'total_updates': 0,
            'total_recommendations': 0,
            'last_update_time': None,
            'last_recommend_time': None,
            'models_loaded': []
        }

        logger.info("=" * 80)
        logger.info("完整智能量化交易系统初始化")
        logger.info("=" * 80)

        # 加载模型
        self._load_models()

    def _load_watch_list(self):
        """加载监控股票列表"""
        # 优先加载扩展股票列表（405只精选活跃股票）
        try:
            config_file = Path('data/stock_list_extended.json')
            if config_file.exists():
                with open(config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    watch_list = config.get('全部', [])
                    logger.info(f"从扩展配置加载股票列表: {len(watch_list)} 只")
                    logger.info(f"  - 上海股票: {len(config.get('上海股票', []))} 只")
                    logger.info(f"  - 深圳股票: {len(config.get('深圳股票', []))} 只")
                    logger.info(f"  - ETF基金: {len(config.get('ETF基金', []))} 只")
                    logger.info(f"  特点: 100%有效，采集快速（1-2分钟）")
                    return watch_list
        except Exception as e:
            logger.warning(f"加载扩展配置失败: {e}")

        # 备用：加载1000+股票列表
        try:
            config_file = Path('data/stock_list_1000.json')
            if config_file.exists():
                with open(config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    watch_list = config.get('全部', [])
                    logger.info(f"从1000+配置加载: {len(watch_list)} 个代码")
                    return watch_list
        except Exception as e:
            logger.warning(f"加载1000+配置失败: {e}")

        # 如果配置文件不存在，使用全市场股票列表
        watch_list = [
            # A股上海 - 银行
            'sh600000', 'sh600036', 'sh601398', 'sh601939', 'sh601288',
            'sh600016', 'sh601328', 'sh601166', 'sh600015', 'sh601169',
            # A股上海 - 白酒食品
            'sh600519', 'sh600887', 'sh603288', 'sh600809',
            # A股上海 - 保险证券
            'sh601318', 'sh601688', 'sh601601', 'sh601628',
            # A股上海 - 能源
            'sh600028', 'sh601857', 'sh600031',
            # A股上海 - 科技
            'sh600276', 'sh688981', 'sh688008',
            # A股深圳 - 银行
            'sz000001', 'sz002142',
            # A股深圳 - 地产
            'sz000002',
            # A股深圳 - 科技
            'sz000063', 'sz000725', 'sz002415', 'sz002475',
            # A股深圳 - 新能源
            'sz300750', 'sz300274', 'sz002594', 'sz002460',
            # A股深圳 - 医药
            'sz300015', 'sz300122', 'sz000538',
            # A股深圳 - 消费
            'sz000858', 'sz002304',
            # ETF上海
            'sh510300', 'sh510500', 'sh510050', 'sh588000', 'sh512100',
            'sh515050', 'sh512690', 'sh512480', 'sh515880', 'sh512660',
            # ETF深圳
            'sz159915', 'sz159919', 'sz159949', 'sz159995', 'sz159928',
            'sz159941', 'sz159605',
        ]

        logger.info(f"监控股票列表: {len(watch_list)} 只")
        return watch_list

    def _load_models(self):
        """加载所有模型"""
        logger.info("=" * 80)
        logger.info("加载机器学习和深度学习模型")
        logger.info("=" * 80)

        # 1. 加载传统机器学习模型
        if ML_AVAILABLE:
            model_names = ['RandomForest', 'GradientBoosting', 'AdaBoost', 'XGBoost']

            for model_name in model_names:
                try:
                    model_file = self.model_dir / f'{model_name}_local_2026.pkl'
                    if model_file.exists():
                        with open(model_file, 'rb') as f:
                            self.ml_models[model_name] = pickle.load(f)
                        logger.info(f"✓ 加载模型: {model_name}")
                        self.stats['models_loaded'].append(model_name)
                    else:
                        logger.warning(f"✗ 模型文件不存在: {model_name}")
                except Exception as e:
                    logger.warning(f"✗ 加载模型失败 {model_name}: {e}")

        # 2. 加载Scaler
        if ML_AVAILABLE and self.scaler is not None:
            try:
                scaler_file = self.model_dir / 'scaler_local_2026.pkl'
                if scaler_file.exists():
                    with open(scaler_file, 'rb') as f:
                        self.scaler = pickle.load(f)
                    logger.info("✓ 加载特征缩放器")
            except Exception as e:
                logger.warning(f"✗ 加载Scaler失败: {e}")

        # 3. 加载深度学习模型
        if DL_AVAILABLE:
            try:
                self.dl_models = DeepLearningModels(sequence_length=60, n_features=31)
                self.dl_models.load_models()
                logger.info("✓ 加载深度学习模型")
                self.stats['models_loaded'].extend(['LSTM', 'Transformer', 'DNN'])
            except Exception as e:
                logger.warning(f"✗ 加载深度学习模型失败: {e}")

        logger.info(f"总共加载模型: {len(self.stats['models_loaded'])} 个")
        logger.info("=" * 80)

    def start(self):
        """启动系统"""
        if self.running:
            logger.warning("系统已在运行中")
            return

        self.running = True
        self.stats['start_time'] = datetime.now()

        logger.info("=" * 80)
        logger.info("完整智能量化交易系统启动")
        logger.info("=" * 80)
        logger.info(f"启动时间: {self.stats['start_time'].strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info(f"监控股票: {len(self.watch_list)} 只")
        logger.info(f"已加载模型: {len(self.stats['models_loaded'])} 个")
        logger.info(f"数据更新: 每{self.update_interval}秒")
        logger.info(f"推荐间隔: 每{self.recommend_interval/3600}小时")

        # 启动数据采集线程
        threading.Thread(target=self._data_collection_loop, daemon=True).start()

        # 启动推荐线程
        threading.Thread(target=self._recommendation_loop, daemon=True).start()

        # 发送启动通知
        self._send_notification(
            "智能量化交易系统已启动",
            f"监控 {len(self.watch_list)} 只股票\n"
            f"已加载 {len(self.stats['models_loaded'])} 个模型\n"
            f"交易日每2小时推荐一次"
        )

        logger.info("系统启动完成")

    def stop(self):
        """停止系统"""
        logger.info("正在停止系统...")
        self.running = False

        # 保存数据
        self._save_data()

        logger.info("=" * 80)
        logger.info("系统已停止")
        logger.info("=" * 80)
        self._print_stats()

    def _data_collection_loop(self):
        """数据采集循环"""
        logger.info("数据采集线程启动")

        while self.running:
            try:
                # 始终采集数据（测试模式）
                self._collect_realtime_data()
                self.stats['total_updates'] += 1

                time.sleep(self.update_interval)

            except Exception as e:
                logger.error(f"数据采集异常: {e}")
                logger.error(traceback.format_exc())
                time.sleep(60)

    def _recommendation_loop(self):
        """推荐循环"""
        logger.info("推荐线程启动")

        # 立即执行一次推荐
        if self._is_trading_time():
            self._generate_recommendations()

        while self.running:
            try:
                time.sleep(self.recommend_interval)

                if self._is_trading_time():
                    self._generate_recommendations()

            except Exception as e:
                logger.error(f"推荐循环异常: {e}")
                logger.error(traceback.format_exc())

    def _collect_realtime_data(self):
        """采集实时数据"""
        try:
            success_count = 0
            failed_count = 0

            for symbol in self.watch_list:
                try:
                    quote = self.data_fetcher.get_realtime_quote(symbol)
                    # 只保存有效数据（价格>0且有名称）
                    if quote and quote.get('price', 0) > 0 and quote.get('name'):
                        quote['timestamp'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                        self.realtime_data[symbol].append(quote)
                        success_count += 1
                    else:
                        failed_count += 1

                    # 减少延迟，提高采集速度
                    time.sleep(0.01)

                except Exception as e:
                    failed_count += 1
                    # 只记录前10个错误，避免日志过多
                    if failed_count <= 10:
                        logger.debug(f"获取 {symbol} 数据失败: {e}")

            self.stats['last_update_time'] = datetime.now()
            logger.info(f"数据采集完成: {success_count}/{len(self.watch_list)} (失败: {failed_count})")

        except Exception as e:
            logger.error(f"采集数据异常: {e}")

    def _generate_recommendations(self):
        """生成股票推荐"""
        try:
            logger.info("=" * 80)
            logger.info("开始生成股票推荐")
            logger.info("=" * 80)

            # 获取市场新闻情感
            self._update_market_sentiment()

            recommendations = []

            for symbol in self.watch_list:
                try:
                    # 获取最新数据
                    if symbol not in self.realtime_data or len(self.realtime_data[symbol]) < 30:
                        continue

                    latest_data = list(self.realtime_data[symbol])[-30:]

                    # 计算特征
                    features = self._calculate_features(latest_data)
                    if features is None:
                        continue

                    # 使用所有模型预测
                    predictions = self._predict_with_all_models(features)

                    # 计算综合评分（包含新闻情感）
                    score = self._calculate_score(predictions, latest_data[-1])

                    if score >= 70:  # 评分>=70才推荐
                        recommendations.append({
                            'symbol': symbol,
                            'name': latest_data[-1].get('name', symbol),
                            'price': latest_data[-1]['price'],
                            'score': score,
                            'predictions': predictions,
                            'change_pct': latest_data[-1].get('change_pct', 0),
                            'sentiment': self.market_sentiment['sentiment'],
                            'sentiment_score': self.market_sentiment['score']
                        })

                except Exception as e:
                    logger.warning(f"分析 {symbol} 失败: {e}")

            # 排序并选择Top 5
            recommendations.sort(key=lambda x: x['score'], reverse=True)
            top_recommendations = recommendations[:5]

            # 发送推荐
            if top_recommendations:
                self._send_recommendations(top_recommendations)
                self.stats['total_recommendations'] += 1
                self.stats['last_recommend_time'] = datetime.now()
            else:
                logger.info("当前没有符合条件的推荐股票")

            logger.info("=" * 80)

        except Exception as e:
            logger.error(f"生成推荐异常: {e}")
            logger.error(traceback.format_exc())

    def _calculate_features(self, data_list):
        """计算特征（增强版）"""
        try:
            df = pd.DataFrame(data_list)

            # 基础特征
            features = {
                'price': df['price'].iloc[-1],
                'volume': df['volume'].iloc[-1] if 'volume' in df else 0,
                'change_pct': df['change_pct'].iloc[-1] if 'change_pct' in df else 0,
            }

            # 技术指标
            if len(df) >= 5:
                features['ma5'] = df['price'].rolling(5).mean().iloc[-1]
                features['ma10'] = df['price'].rolling(10).mean().iloc[-1] if len(df) >= 10 else features['ma5']
                features['ma20'] = df['price'].rolling(20).mean().iloc[-1] if len(df) >= 20 else features['ma10']

                # 价格动量
                features['momentum'] = (df['price'].iloc[-1] - df['price'].iloc[0]) / df['price'].iloc[0] if df['price'].iloc[0] > 0 else 0

                # 价格波动率
                features['volatility'] = df['price'].std() / df['price'].mean() if df['price'].mean() > 0 else 0

                # 成交量变化
                if 'volume' in df and len(df) >= 5:
                    vol_ma5 = df['volume'].rolling(5).mean().iloc[-1]
                    features['volume_ratio'] = df['volume'].iloc[-1] / vol_ma5 if vol_ma5 > 0 else 1

                # 价格位置（相对于最高最低）
                price_high = df['price'].max()
                price_low = df['price'].min()
                if price_high > price_low:
                    features['price_position'] = (df['price'].iloc[-1] - price_low) / (price_high - price_low)
                else:
                    features['price_position'] = 0.5

            # 换手率（如果有）
            features['turnover'] = df['turnover'].iloc[-1] if 'turnover' in df else 0

            # 转换为数组
            feature_array = np.array([
                features.get('price', 0),
                features.get('volume', 0),
                features.get('change_pct', 0),
                features.get('ma5', 0),
                features.get('ma10', 0),
                features.get('ma20', 0),
                features.get('momentum', 0),
                features.get('volatility', 0),
                features.get('volume_ratio', 1),
                features.get('price_position', 0.5),
                features.get('turnover', 0),
            ]).reshape(1, -1)

            return feature_array

        except Exception as e:
            logger.warning(f"计算特征失败: {e}")
            return None

    def _predict_with_all_models(self, features):
        """使用所有模型预测"""
        predictions = {}

        # 机器学习模型预测
        for model_name, model in self.ml_models.items():
            try:
                # 扩展特征到31维（如果需要）
                if features.shape[1] < 31:
                    features_extended = np.zeros((1, 31))
                    features_extended[0, :features.shape[1]] = features[0]
                    features = features_extended

                pred = model.predict_proba(features)[0][1]
                predictions[model_name] = pred
            except Exception as e:
                logger.warning(f"{model_name} 预测失败: {e}")

        # 深度学习模型预测
        if self.dl_models:
            try:
                # 准备序列数据
                sequence_data = np.zeros((1, 60, 31))
                sequence_data[0, -1, :features.shape[1]] = features[0]

                for model_name in ['lstm', 'transformer', 'dnn']:
                    try:
                        pred = self.dl_models.predict(model_name, sequence_data)[0][0]
                        predictions[model_name.upper()] = pred
                    except:
                        pass
            except Exception as e:
                logger.warning(f"深度学习预测失败: {e}")

        return predictions

    def _calculate_score(self, predictions, latest_quote, symbol=None):
        """计算综合评分（包含新闻情感和个股特征）"""
        try:
            score = 0

            # 1. 模型预测评分（40分）
            if predictions:
                avg_pred = np.mean(list(predictions.values()))
                score += avg_pred * 40

            # 2. 涨跌幅评分（15分）
            change_pct = latest_quote.get('change_pct', 0)
            if change_pct > 0:
                score += min(change_pct * 1.5, 15)

            # 3. 成交量评分（10分）
            volume = latest_quote.get('volume', 0)
            if volume > 5000000:
                score += 10
            elif volume > 1000000:
                score += 7
            elif volume > 500000:
                score += 4

            # 4. 市场新闻情感评分（10分）
            sentiment_score = self.market_sentiment.get('score', 0)
            if sentiment_score > 0:
                score += sentiment_score * 10
            elif sentiment_score < 0:
                score += sentiment_score * 5

            # 5. 个股新闻情感评分（10分）
            stock_sentiment = self._get_stock_sentiment(symbol, latest_quote.get('name', ''))
            score += stock_sentiment * 10

            # 6. 价格动量评分（10分）- 基于价格位置和趋势
            price = latest_quote.get('price', 0)
            high = latest_quote.get('high', price)
            low = latest_quote.get('low', price)
            if high > low and high > 0:
                price_strength = (price - low) / (high - low)
                score += price_strength * 10

            # 7. 换手率评分（5分）
            turnover = latest_quote.get('turnover', 0)
            if turnover > 10:
                score += 5
            elif turnover > 5:
                score += 3
            elif turnover > 2:
                score += 1

            return min(max(score, 0), 100)

        except Exception as e:
            logger.warning(f"计算评分失败: {e}")
            return 0

    def _get_stock_sentiment(self, symbol, stock_name):
        """获取个股新闻情感"""
        try:
            if not self.news_analyzer or not stock_name:
                return 0

            # 读取新闻数据
            news_dir = Path('data/news')
            if not news_dir.exists():
                return 0

            json_files = list(news_dir.glob('*.json'))
            if not json_files:
                return 0

            latest_file = sorted(json_files)[-1]
            with open(latest_file, 'r', encoding='utf-8') as f:
                news_list = json.load(f)

            # 筛选与该股票相关的新闻
            stock_news = []
            for news in news_list:
                title = news.get('title', '')
                content = news.get('content', '')
                # 检查股票名称或代码是否在新闻中
                if stock_name in title or stock_name in content:
                    stock_news.append(news)
                elif symbol and symbol in title:
                    stock_news.append(news)

            if not stock_news:
                return 0

            # 分析个股新闻情感
            result = self.news_analyzer.get_market_sentiment(stock_news)
            return result.get('overall_score', 0)

        except Exception as e:
            return 0

    def _update_market_sentiment(self):
        """更新市场新闻情感"""
        try:
            if not self.news_analyzer:
                logger.info("新闻情感分析模块未加载")
                return

            # 读取最新新闻数据
            news_dir = Path('data/news')
            if not news_dir.exists():
                logger.info("新闻数据目录不存在，跳过情感分析")
                return

            json_files = list(news_dir.glob('*.json'))
            if not json_files:
                logger.info("没有找到新闻数据文件")
                return

            # 使用最新的新闻文件
            latest_file = sorted(json_files)[-1]
            with open(latest_file, 'r', encoding='utf-8') as f:
                news_list = json.load(f)

            # 分析市场情感
            result = self.news_analyzer.get_market_sentiment(news_list)
            self.market_sentiment = {
                'score': result.get('overall_score', 0),
                'sentiment': result.get('overall_sentiment', 'neutral'),
                'positive_news': result.get('positive_news', 0),
                'negative_news': result.get('negative_news', 0)
            }

            sentiment_emoji = "📈" if self.market_sentiment['sentiment'] == 'positive' else \
                             "📉" if self.market_sentiment['sentiment'] == 'negative' else "➡️"

            logger.info(f"市场情感分析完成: {sentiment_emoji} {self.market_sentiment['sentiment']} "
                       f"(得分: {self.market_sentiment['score']:.2f})")
            logger.info(f"  正面新闻: {self.market_sentiment.get('positive_news', 0)} 条")
            logger.info(f"  负面新闻: {self.market_sentiment.get('negative_news', 0)} 条")

        except Exception as e:
            logger.warning(f"更新市场情感失败: {e}")
            self.market_sentiment = {'score': 0, 'sentiment': 'neutral'}

    def _send_recommendations(self, recommendations):
        """发送推荐"""
        try:
            # 构建推荐消息
            message = f"📊 智能股票推荐 ({datetime.now().strftime('%Y-%m-%d %H:%M')})\n\n"
            message += f"🤖 使用 {len(self.stats['models_loaded'])} 个AI模型分析\n"

            # 添加市场情感信息
            sentiment_emoji = "📈" if self.market_sentiment['sentiment'] == 'positive' else \
                             "📉" if self.market_sentiment['sentiment'] == 'negative' else "➡️"
            sentiment_text = {'positive': '乐观', 'negative': '悲观', 'neutral': '中性'}
            message += f"{sentiment_emoji} 市场情感: {sentiment_text.get(self.market_sentiment['sentiment'], '中性')}\n\n"

            for i, rec in enumerate(recommendations, 1):
                message += f"{i}. {rec['name']} ({rec['symbol']})\n"
                message += f"   当前价格: ¥{rec['price']:.2f}\n"
                message += f"   综合评分: {rec['score']:.1f}分\n"
                message += f"   涨跌幅: {rec['change_pct']:+.2f}%\n"

                # 模型预测
                if rec['predictions']:
                    pred_str = ", ".join([f"{k}:{v:.1%}" for k, v in list(rec['predictions'].items())[:3]])
                    message += f"   AI预测: {pred_str}\n"

                message += "\n"

            message += "⚠️ 仅供参考，投资有风险\n"

            # 发送微信通知
            self._send_notification("智能股票推荐", message)

            # 保存推荐记录
            self._save_recommendations(recommendations)

            logger.info(f"已发送 {len(recommendations)} 只股票推荐")

        except Exception as e:
            logger.error(f"发送推荐失败: {e}")

    def _save_recommendations(self, recommendations):
        """保存推荐记录"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = self.data_dir / f'recommendations_{timestamp}.json'

            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(recommendations, f, ensure_ascii=False, indent=2)

            logger.info(f"推荐记录已保存: {filename.name}")

        except Exception as e:
            logger.error(f"保存推荐失败: {e}")

    def _save_data(self):
        """保存数据"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

            # 保存实时数据
            for symbol, data in self.realtime_data.items():
                if len(data) > 0:
                    filename = self.data_dir / f"{symbol.replace('.', '_')}_{timestamp}.json"
                    with open(filename, 'w', encoding='utf-8') as f:
                        json.dump(list(data), f, ensure_ascii=False, indent=2)

            logger.info("数据已保存")

        except Exception as e:
            logger.error(f"保存数据失败: {e}")

    def _is_trading_time(self):
        """检查是否在交易时间"""
        now = datetime.now()
        current_time = now.time()

        # 周末不交易
        if now.weekday() >= 5:
            return False

        # 交易时间
        morning_start = dt_time(9, 15)
        morning_end = dt_time(11, 30)
        afternoon_start = dt_time(13, 0)
        afternoon_end = dt_time(15, 0)

        return (
            (morning_start <= current_time <= morning_end) or
            (afternoon_start <= current_time <= afternoon_end)
        )

    def _send_notification(self, title, message):
        """发送通知"""
        try:
            if self.wechat:
                self.wechat.send(title, message)
                logger.info(f"通知已发送: {title}")
        except Exception as e:
            logger.warning(f"发送通知失败: {e}")

    def _print_stats(self):
        """打印统计信息"""
        logger.info("=" * 80)
        logger.info("系统运行统计")
        logger.info("=" * 80)

        if self.stats['start_time']:
            uptime = datetime.now() - self.stats['start_time']
            logger.info(f"运行时长: {uptime}")

        logger.info(f"数据更新次数: {self.stats['total_updates']}")
        logger.info(f"推荐次数: {self.stats['total_recommendations']}")
        logger.info(f"已加载模型: {len(self.stats['models_loaded'])} 个")
        logger.info(f"模型列表: {', '.join(self.stats['models_loaded'])}")

        if self.stats['last_update_time']:
            logger.info(f"最后更新: {self.stats['last_update_time'].strftime('%Y-%m-%d %H:%M:%S')}")

        if self.stats['last_recommend_time']:
            logger.info(f"最后推荐: {self.stats['last_recommend_time'].strftime('%Y-%m-%d %H:%M:%S')}")

        logger.info("=" * 80)


def main():
    """主函数"""
    logger.info("=" * 80)
    logger.info("完整智能量化交易系统")
    logger.info("=" * 80)

    # 创建系统
    system = IntegratedQuantSystem()

    try:
        # 启动系统
        system.start()

        # 保持运行
        logger.info("系统正在运行，按 Ctrl+C 停止...")
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        logger.info("\n收到停止信号")
    except Exception as e:
        logger.error(f"系统异常: {e}")
        logger.error(traceback.format_exc())
    finally:
        system.stop()


if __name__ == '__main__':
    main()
