"""
量化交易系统 - 智能选股引擎（升级版）
功能：基于多因子模型 + 机器学习 + 多数据源的股票选股系统

升级内容：
1. 整合沪深、北京、指数、板块多数据源
2. 集成机器学习模型预测
3. 持仓管理和优化
4. 实时交易建议
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

import config
from network_utils import retry_on_failure
from rate_limiter import adaptive_rate_limiter, rate_limited
from tushare_data import TushareDataFetcher
import time
import random

# 尝试导入机器学习模块
try:
    from ml_continuous_learning import IntraDayDataLoader, FeatureEngineering, ContinuousLearningModel
    ML_AVAILABLE = True
except ImportError:
    ML_AVAILABLE = False
    logger.warning("机器学习模块未找到，将使用纯技术指标选股")

# 配置日志
logger = logging.getLogger(__name__)


class StockSelector:
    """智能选股引擎（升级版）"""

    def __init__(self, stock_pool='hs300', use_ml=True, use_multi_source=True):
        """
        初始化选股引擎

        参数:
            stock_pool: 股票池 ('hs300'=沪深300, 'zz500'=中证500, 'all'=全A股)
            use_ml: 是否使用机器学习
            use_multi_source: 是否使用多数据源
        """
        self.stock_pool = stock_pool
        self.stock_list = []
        self.stock_data = {}
        self.scores = {}
        self.ml_model = None
        self.scaler = StandardScaler()
        self.use_ml = use_ml and ML_AVAILABLE
        self.use_multi_source = use_multi_source

        # 初始化Tushare数据获取器
        self.tushare_fetcher = TushareDataFetcher()
        logger.info("使用Tushare作为数据源")

        # 多数据源配置
        self.data_sources = {
            'hushen': r'D:\BaiduNetdiskDownload\A股分时数据\A股_分时数据_沪深',
            'beijing': r'D:\BaiduNetdiskDownload\A股分时数据\A股_分时数据_京市',
            'index': r'D:\BaiduNetdiskDownload\A股分时数据\A股_分时数据_指数',
            'sector': r'D:\BaiduNetdiskDownload\A股分时数据\通达信板块_分时数据'
        }

        # 初始化多数据源加载器
        if self.use_multi_source and ML_AVAILABLE:
            self.intraday_loaders = {}
            for source_name, path in self.data_sources.items():
                if Path(path).exists():
                    try:
                        self.intraday_loaders[source_name] = IntraDayDataLoader(path)
                        logger.info(f"初始化数据源: {source_name}")
                    except Exception as e:
                        logger.warning(f"初始化数据源 {source_name} 失败: {e}")

        # 加载机器学习模型
        if self.use_ml:
            try:
                self.ml_model = ContinuousLearningModel()
                self.ml_model.load_models()
                logger.info("机器学习模型加载成功")
            except Exception as e:
                logger.warning(f"机器学习模型加载失败: {e}")
                self.use_ml = False

        logger.info(f"智能选股引擎初始化: 股票池={stock_pool}, ML={self.use_ml}, 多数据源={self.use_multi_source}")

    @retry_on_failure(max_retries=3, delay=1.0, backoff=2.0)
    def get_stock_pool(self):
        """
        获取股票池列表（带重试机制）

        返回:
            list: 股票代码列表
        """
        try:
            # 添加随机延迟，避免请求过快
            time.sleep(random.uniform(0.5, 1.5))

            if self.stock_pool == 'hs300':
                # 获取沪深300成分股（使用Tushare）
                stock_list = self.tushare_fetcher.get_stock_pool('hs300')
                self.stock_list = stock_list
                logger.info(f"获取沪深300成分股: {len(self.stock_list)}只")

            elif self.stock_pool == 'zz500':
                # 获取中证500成分股（使用Tushare）
                stock_list = self.tushare_fetcher.get_stock_pool('zz500')
                self.stock_list = stock_list
                logger.info(f"获取中证500成分股: {len(self.stock_list)}只")

            elif self.stock_pool == 'all':
                # 获取全A股（使用沪深300替代，避免数据量过大）
                logger.warning("全A股数据量过大，使用沪深300替代")
                stock_list = self.tushare_fetcher.get_stock_pool('hs300')
                self.stock_list = stock_list
                logger.info(f"获取股票池: {len(self.stock_list)}只")

            return self.stock_list

        except Exception as e:
            logger.error(f"获取股票池失败: {e}")
            return []

    @retry_on_failure(max_retries=3, delay=1.0, backoff=2.0)
    @rate_limited(adaptive_rate_limiter)
    def fetch_stock_data(self, symbol, days=60, max_retries=3):
        """
        获取单只股票数据（使用Tushare）

        参数:
            symbol: 股票代码（Tushare格式，如：600000.SH）
            days: 获取天数
            max_retries: 最大重试次数

        返回:
            DataFrame: 股票数据
        """
        # 转换代码格式
        ts_code = self.tushare_fetcher.convert_code_format(symbol)

        # 使用Tushare获取数据
        df = self.tushare_fetcher.fetch_stock_data(ts_code, days=days, max_retries=max_retries)

        return df

    def calculate_technical_indicators(self, df):
        """
        计算技术指标

        参数:
            df: 股票数据

        返回:
            dict: 技术指标字典
        """
        indicators = {}

        try:
            # 均线
            df['ma5'] = df['close'].rolling(window=5).mean()
            df['ma10'] = df['close'].rolling(window=10).mean()
            df['ma20'] = df['close'].rolling(window=20).mean()

            # MACD
            ema12 = df['close'].ewm(span=12, adjust=False).mean()
            ema26 = df['close'].ewm(span=26, adjust=False).mean()
            df['macd'] = ema12 - ema26
            df['signal'] = df['macd'].ewm(span=9, adjust=False).mean()
            df['histogram'] = df['macd'] - df['signal']

            # RSI
            delta = df['close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / loss
            df['rsi'] = 100 - (100 / (1 + rs))

            # 布林带
            df['bb_middle'] = df['close'].rolling(window=20).mean()
            std = df['close'].rolling(window=20).std()
            df['bb_upper'] = df['bb_middle'] + 2 * std
            df['bb_lower'] = df['bb_middle'] - 2 * std

            # 获取最新值
            latest = df.iloc[-1]

            indicators['ma5'] = latest['ma5']
            indicators['ma10'] = latest['ma10']
            indicators['ma20'] = latest['ma20']
            indicators['macd'] = latest['macd']
            indicators['signal'] = latest['signal']
            indicators['rsi'] = latest['rsi']
            indicators['bb_position'] = (latest['close'] - latest['bb_lower']) / (latest['bb_upper'] - latest['bb_lower'])

            # 技术形态判断
            indicators['ma_golden_cross'] = 1 if latest['ma5'] > latest['ma10'] > latest['ma20'] else 0
            indicators['macd_golden_cross'] = 1 if latest['macd'] > latest['signal'] and df.iloc[-2]['macd'] <= df.iloc[-2]['signal'] else 0
            indicators['rsi_oversold'] = 1 if latest['rsi'] < 30 else 0
            indicators['rsi_overbought'] = 1 if latest['rsi'] > 70 else 0

            return indicators

        except Exception as e:
            logger.error(f"计算技术指标失败: {e}")
            return {}

    def calculate_volume_indicators(self, df):
        """
        计算量价指标

        参数:
            df: 股票数据

        返回:
            dict: 量价指标字典
        """
        indicators = {}

        try:
            # 成交量均线
            df['vol_ma5'] = df['volume'].rolling(window=5).mean()
            df['vol_ma10'] = df['volume'].rolling(window=10).mean()

            latest = df.iloc[-1]

            # 量比
            indicators['volume_ratio'] = latest['volume'] / latest['vol_ma5'] if latest['vol_ma5'] > 0 else 0

            # 换手率
            indicators['turnover'] = latest['turnover']

            # 成交额
            indicators['amount'] = latest['amount']

            # 量价配合
            price_change = (latest['close'] - df.iloc[-2]['close']) / df.iloc[-2]['close']
            volume_change = (latest['volume'] - df.iloc[-2]['volume']) / df.iloc[-2]['volume']
            indicators['volume_price_match'] = 1 if (price_change > 0 and volume_change > 0) else 0

            return indicators

        except Exception as e:
            logger.error(f"计算量价指标失败: {e}")
            return {}

    @retry_on_failure(max_retries=3, delay=1.0, backoff=2.0)
    def get_fundamental_data(self, symbol):
        """
        获取基本面数据（使用Tushare）

        参数:
            symbol: 股票代码

        返回:
            dict: 基本面指标字典
        """
        indicators = {}

        try:
            # 添加随机延迟
            time.sleep(random.uniform(0.3, 0.8))

            # 转换代码格式
            ts_code = self.tushare_fetcher.convert_code_format(symbol)

            # 获取基本信息（包含PE、PB等）
            info = self.tushare_fetcher.get_stock_basic_info(ts_code)

            if info:
                indicators['pe'] = info.get('pe', 0)
                indicators['pb'] = info.get('pb', 0)
                indicators['market_cap'] = info.get('total_mv', 0) * 10000  # 转换为元
                indicators['circulating_market_cap'] = info.get('circ_mv', 0) * 10000  # 转换为元

            return indicators

        except Exception as e:
            logger.error(f"获取{symbol}基本面数据失败: {e}")
            return {}

    def calculate_综合_score(self, symbol):
        """
        计算综合评分（升级版：整合ML预测）

        参数:
            symbol: 股票代码

        返回:
            dict: 评分结果
        """
        score_result = {
            'symbol': symbol,
            'technical_score': 0,
            'volume_score': 0,
            'fundamental_score': 0,
            'ml_score': 0,  # 新增：ML评分
            'total_score': 0,
            'signals': []
        }

        try:
            # 获取数据
            df = self.fetch_stock_data(symbol)
            if df is None or len(df) < 30:
                return None

            # 技术面评分 (30分)
            tech_indicators = self.calculate_technical_indicators(df)
            tech_score = 0

            if tech_indicators.get('ma_golden_cross', 0) == 1:
                tech_score += 10
                score_result['signals'].append('均线多头排列')

            if tech_indicators.get('macd_golden_cross', 0) == 1:
                tech_score += 10
                score_result['signals'].append('MACD金叉')

            if tech_indicators.get('rsi_oversold', 0) == 1:
                tech_score += 5
                score_result['signals'].append('RSI超卖')

            if 0.2 < tech_indicators.get('bb_position', 0.5) < 0.4:
                tech_score += 5
                score_result['signals'].append('布林带下轨附近')

            score_result['technical_score'] = tech_score

            # 量价评分 (20分)
            vol_indicators = self.calculate_volume_indicators(df)
            vol_score = 0

            if vol_indicators.get('volume_ratio', 0) > 1.5:
                vol_score += 10
                score_result['signals'].append('放量')

            if vol_indicators.get('volume_price_match', 0) == 1:
                vol_score += 5
                score_result['signals'].append('量价齐升')

            if 3 < vol_indicators.get('turnover', 0) < 15:
                vol_score += 5
                score_result['signals'].append('换手率适中')

            score_result['volume_score'] = vol_score

            # 基本面评分 (20分)
            fund_indicators = self.get_fundamental_data(symbol)
            fund_score = 0

            pe = fund_indicators.get('pe', 0)
            if 0 < pe < 30:
                fund_score += 10
                score_result['signals'].append('PE合理')

            pb = fund_indicators.get('pb', 0)
            if 0 < pb < 3:
                fund_score += 10
                score_result['signals'].append('PB合理')

            score_result['fundamental_score'] = fund_score

            # ML预测评分 (30分) - 新增
            ml_score = 0
            if self.use_ml and self.ml_model is not None:
                try:
                    # 准备特征（使用技术指标）
                    features = self._prepare_ml_features(tech_indicators, vol_indicators)
                    if features is not None:
                        # ML预测
                        prediction = self.ml_model.predict(features.reshape(1, -1), ensemble=True)
                        if prediction[0] == 1:
                            ml_score = 30
                            score_result['signals'].append('ML预测盈利')
                        else:
                            ml_score = 0
                            score_result['signals'].append('ML预测观望')
                except Exception as e:
                    logger.warning(f"ML预测失败 {symbol}: {e}")

            score_result['ml_score'] = ml_score

            # 总分 (100分)
            score_result['total_score'] = tech_score + vol_score + fund_score + ml_score

            # 保存数据
            score_result['latest_price'] = df.iloc[-1]['close']
            score_result['change_pct'] = df.iloc[-1]['change_pct']

            return score_result

        except Exception as e:
            logger.error(f"计算{symbol}评分失败: {e}")
            return None

    def _prepare_ml_features(self, tech_indicators, vol_indicators):
        """
        准备ML特征

        参数:
            tech_indicators: 技术指标
            vol_indicators: 量价指标

        返回:
            numpy array: 特征向量
        """
        try:
            # 提取关键特征
            features = [
                tech_indicators.get('ma5', 0),
                tech_indicators.get('ma10', 0),
                tech_indicators.get('ma20', 0),
                tech_indicators.get('macd', 0),
                tech_indicators.get('signal', 0),
                tech_indicators.get('rsi', 50),
                tech_indicators.get('bb_position', 0.5),
                vol_indicators.get('volume_ratio', 1.0),
                vol_indicators.get('turnover', 0),
            ]

            return np.array(features)
        except:
            return None

    def select_stocks(self, top_n=3, min_score=20, max_stocks_to_analyze=100):
        """
        选股主函数（优化版）

        参数:
            top_n: 推荐股票数量
            min_score: 最低评分阈值（降低到20分）
            max_stocks_to_analyze: 最多分析股票数量

        返回:
            list: 推荐股票列表
        """
        logger.info("开始选股...")
        logger.info(f"参数: top_n={top_n}, min_score={min_score}, max_analyze={max_stocks_to_analyze}")

        # 获取股票池
        if not self.stock_list:
            self.get_stock_pool()

        if not self.stock_list:
            logger.error("股票池为空")
            return []

        # 限制分析数量
        stocks_to_analyze = self.stock_list[:max_stocks_to_analyze]
        logger.info(f"将分析 {len(stocks_to_analyze)} 只股票")

        # 计算每只股票的评分
        results = []
        success_count = 0
        fail_count = 0

        for i, symbol in enumerate(stocks_to_analyze):
            logger.info(f"分析 {symbol} ({i+1}/{len(stocks_to_analyze)})")

            score_result = self.calculate_综合_score(symbol)

            if score_result:
                if score_result['total_score'] >= min_score:
                    results.append(score_result)
                    success_count += 1
                    logger.info(f"✓ {symbol}: {score_result['total_score']:.0f}分")
                else:
                    logger.debug(f"  {symbol}: {score_result['total_score']:.0f}分 (低于阈值)")
            else:
                fail_count += 1

        logger.info(f"分析完成: 成功{success_count}只, 失败{fail_count}只, 符合条件{len(results)}只")

        # 按总分排序
        results.sort(key=lambda x: x['total_score'], reverse=True)

        # 返回前N只
        top_stocks = results[:top_n]

        logger.info(f"选股完成，推荐{len(top_stocks)}只股票")

        # 打印推荐结果
        if top_stocks:
            logger.info("=" * 60)
            logger.info("推荐股票:")
            for i, stock in enumerate(top_stocks, 1):
                logger.info(f"{i}. {stock['symbol']}: {stock['total_score']:.0f}分 - {', '.join(stock['signals'][:3])}")
            logger.info("=" * 60)

        return top_stocks

    def generate_report(self, selected_stocks):
        """
        生成选股报告

        参数:
            selected_stocks: 选中的股票列表

        返回:
            str: 报告内容
        """
        report = f"""
# 📊 智能选股日报

**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
**股票池**: 沪深300成分股
**推荐数量**: {len(selected_stocks)}只

---

## 🎯 推荐股票

"""

        for i, stock in enumerate(selected_stocks, 1):
            report += f"""
### {i}. {stock['symbol']}

- **综合评分**: {stock['total_score']:.0f}分
  - 技术面: {stock['technical_score']:.0f}分
  - 量价面: {stock['volume_score']:.0f}分
  - 基本面: {stock['fundamental_score']:.0f}分

- **最新价格**: ¥{stock['latest_price']:.2f}
- **今日涨跌**: {stock['change_pct']:.2f}%

- **买入信号**:
"""
            for signal in stock['signals']:
                report += f"  - {signal}\n"

            report += "\n"

        report += """
---

## ⚠️ 风险提示

1. 本报告仅供参考，不构成投资建议
2. 股市有风险，投资需谨慎
3. 请根据自身风险承受能力决策
4. 建议设置止损止盈

---

*本报告由智能选股系统自动生成*
"""

        return report


# ==================== 测试代码 ====================
if __name__ == '__main__':
    print("=" * 60)
    print("智能选股引擎测试")
    print("=" * 60)

    # 创建选股引擎
    selector = StockSelector(stock_pool='hs300')

    # 选股
    print("\n开始选股...")
    selected_stocks = selector.select_stocks(top_n=3)

    # 生成报告
    if selected_stocks:
        report = selector.generate_report(selected_stocks)
        print(report)

        # 保存报告
        with open('stock_selection_report.md', 'w', encoding='utf-8') as f:
            f.write(report)
        print("\n报告已保存至: stock_selection_report.md")
    else:
        print("\n未找到符合条件的股票")
