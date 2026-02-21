"""
统一股票推荐系统 - 专业版
功能：
1. 短线推荐：每3天推荐5只潜力股（持有1-3天）
2. 长线推荐：推荐5只价值股（持有1年）
3. 多因子评分 + 机器学习 + 风险控制
4. 微信/邮件自动推送
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
import logging
import pickle
import json
from typing import List, Dict, Optional, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed
import warnings
warnings.filterwarnings('ignore')

import config

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/unified_recommender.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


# ==================== 短线选股因子 ====================
class ShortTermFactors:
    """短线选股因子（1-3天持有）"""

    @staticmethod
    def momentum_score(df: pd.DataFrame) -> float:
        """动量因子：近期涨幅和趋势强度"""
        if len(df) < 10:
            return 0

        close = df['close'].values
        score = 0

        # 3日涨幅（权重30%）
        ret_3d = (close[-1] - close[-4]) / close[-4] if len(close) > 3 else 0
        if 0.02 < ret_3d < 0.10:  # 2%-10%涨幅最佳
            score += 30
        elif 0 < ret_3d <= 0.02:
            score += 15

        # 5日均线斜率（权重20%）
        ma5 = pd.Series(close).rolling(5).mean().values
        if len(ma5) > 2 and ma5[-2] > 0:
            slope = (ma5[-1] - ma5[-2]) / ma5[-2]
            if slope > 0.005:
                score += 20
            elif slope > 0:
                score += 10

        return score

    @staticmethod
    def volume_breakout_score(df: pd.DataFrame) -> float:
        """放量突破因子"""
        if len(df) < 10:
            return 0

        volume = df['volume'].values
        close = df['close'].values
        score = 0

        # 量比（当日成交量/5日均量）
        vol_ma5 = np.mean(volume[-6:-1]) if len(volume) > 5 else volume[-1]
        vol_ratio = volume[-1] / vol_ma5 if vol_ma5 > 0 else 1

        # 量价配合
        price_up = close[-1] > close[-2] if len(close) > 1 else False

        if vol_ratio > 2.0 and price_up:
            score += 30  # 强势放量上涨
        elif vol_ratio > 1.5 and price_up:
            score += 20
        elif vol_ratio > 1.2 and price_up:
            score += 10

        return score

    @staticmethod
    def technical_signal_score(df: pd.DataFrame) -> float:
        """技术信号因子"""
        if len(df) < 20:
            return 0

        close = df['close'].values
        score = 0

        # MACD金叉
        ema12 = pd.Series(close).ewm(span=12).mean().values
        ema26 = pd.Series(close).ewm(span=26).mean().values
        macd = ema12 - ema26
        signal = pd.Series(macd).ewm(span=9).mean().values

        if macd[-1] > signal[-1] and macd[-2] <= signal[-2]:
            score += 15  # MACD金叉

        # RSI超卖反弹
        delta = np.diff(close)
        gain = np.where(delta > 0, delta, 0)
        loss = np.where(delta < 0, -delta, 0)
        avg_gain = pd.Series(gain).rolling(14).mean().values
        avg_loss = pd.Series(loss).rolling(14).mean().values
        rs = avg_gain / (avg_loss + 1e-10)
        rsi = 100 - (100 / (1 + rs))

        if len(rsi) > 1 and rsi[-2] < 30 and rsi[-1] > 30:
            score += 15  # RSI超卖反弹
        elif 30 < rsi[-1] < 50:
            score += 5

        return score

    @staticmethod
    def price_position_score(df: pd.DataFrame) -> float:
        """价格位置因子"""
        if len(df) < 20:
            return 0

        close = df['close'].values
        high = df['high'].values
        low = df['low'].values
        score = 0

        # 20日内价格位置
        high_20 = np.max(high[-20:])
        low_20 = np.min(low[-20:])
        position = (close[-1] - low_20) / (high_20 - low_20 + 1e-10)

        # 中低位置更有上涨空间
        if 0.3 < position < 0.6:
            score += 20
        elif 0.2 < position <= 0.3:
            score += 15
        elif 0.6 <= position < 0.8:
            score += 10

        return score


# ==================== 长线选股因子 ====================
class LongTermFactors:
    """长线选股因子（1年持有）"""

    @staticmethod
    def value_score(pe: float, pb: float, dividend_yield: float = 0) -> float:
        """价值因子：PE、PB、股息率"""
        score = 0

        # PE评分（权重30%）
        if 0 < pe < 15:
            score += 30
        elif 15 <= pe < 25:
            score += 20
        elif 25 <= pe < 40:
            score += 10

        # PB评分（权重20%）
        if 0 < pb < 1.5:
            score += 20
        elif 1.5 <= pb < 3:
            score += 15
        elif 3 <= pb < 5:
            score += 5

        # 股息率评分（权重10%）
        if dividend_yield > 0.04:
            score += 10
        elif dividend_yield > 0.02:
            score += 5

        return score

    @staticmethod
    def growth_score(revenue_growth: float, profit_growth: float, roe: float) -> float:
        """成长因子：营收增长、利润增长、ROE"""
        score = 0

        # 营收增长（权重15%）
        if revenue_growth > 0.20:
            score += 15
        elif revenue_growth > 0.10:
            score += 10
        elif revenue_growth > 0.05:
            score += 5

        # 利润增长（权重15%）
        if profit_growth > 0.25:
            score += 15
        elif profit_growth > 0.15:
            score += 10
        elif profit_growth > 0.05:
            score += 5

        # ROE（权重20%）
        if roe > 0.20:
            score += 20
        elif roe > 0.15:
            score += 15
        elif roe > 0.10:
            score += 10

        return score

    @staticmethod
    def quality_score(debt_ratio: float, current_ratio: float, gross_margin: float) -> float:
        """质量因子：负债率、流动比率、毛利率"""
        score = 0

        # 资产负债率（权重10%）- 越低越好
        if debt_ratio < 0.30:
            score += 10
        elif debt_ratio < 0.50:
            score += 7
        elif debt_ratio < 0.70:
            score += 3

        # 流动比率（权重5%）
        if current_ratio > 2.0:
            score += 5
        elif current_ratio > 1.5:
            score += 3

        # 毛利率（权重10%）
        if gross_margin > 0.40:
            score += 10
        elif gross_margin > 0.25:
            score += 7
        elif gross_margin > 0.15:
            score += 3

        return score

    @staticmethod
    def trend_score(df: pd.DataFrame) -> float:
        """长期趋势因子"""
        if len(df) < 60:
            return 0

        close = df['close'].values
        score = 0

        # 60日均线趋势（如果数据足够）
        if len(df) >= 60:
            ma60 = pd.Series(close).rolling(60).mean().values
            if close[-1] > ma60[-1]:
                score += 10

        # 长期涨幅（使用可用数据）
        lookback = min(120, len(close) - 1)
        if lookback > 20:
            ret_long = (close[-1] - close[-lookback]) / close[-lookback]
            if ret_long > 0.30:
                score += 10
            elif ret_long > 0.10:
                score += 5

        return score


# ==================== 统一推荐引擎 ====================
class UnifiedStockRecommender:
    """统一股票推荐引擎"""

    def __init__(self):
        self.data_dir = Path('data/historical_data')
        self.model_dir = Path('data/ml_models')
        self.output_dir = Path('data/recommendations')
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # 加载ML模型
        self.ml_models = {}
        self.scaler = None
        self._load_ml_models()

        # 初始化数据获取器
        self.tushare_fetcher = None
        self._init_data_fetcher()

        # 推荐历史记录
        self.recommendation_history = self._load_history()

        logger.info("统一股票推荐引擎初始化完成")

    def _init_data_fetcher(self):
        """初始化数据获取器"""
        try:
            from tushare_data import TushareDataFetcher
            self.tushare_fetcher = TushareDataFetcher()
            logger.info("Tushare数据获取器初始化成功")
        except Exception as e:
            logger.warning(f"Tushare初始化失败: {e}")

    def _load_ml_models(self):
        """加载机器学习模型"""
        model_files = {
            'RandomForest': 'RandomForest_local_data.pkl',
            'GradientBoosting': 'GradientBoosting_local_data.pkl',
        }

        for name, filename in model_files.items():
            path = self.model_dir / filename
            if path.exists():
                try:
                    with open(path, 'rb') as f:
                        self.ml_models[name] = pickle.load(f)
                    logger.info(f"加载模型: {name}")
                except Exception as e:
                    logger.warning(f"加载模型失败 {name}: {e}")

        # 加载scaler
        scaler_path = self.model_dir / 'scaler_main_local_data.pkl'
        if scaler_path.exists():
            try:
                with open(scaler_path, 'rb') as f:
                    self.scaler = pickle.load(f)
            except:
                pass

    def _load_history(self) -> Dict:
        """加载推荐历史"""
        history_file = self.output_dir / 'recommendation_history.json'
        if history_file.exists():
            try:
                with open(history_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                pass
        return {'short_term': [], 'long_term': []}

    def _save_history(self):
        """保存推荐历史"""
        history_file = self.output_dir / 'recommendation_history.json'
        with open(history_file, 'w', encoding='utf-8') as f:
            json.dump(self.recommendation_history, f, ensure_ascii=False, indent=2)

    def get_stock_pool(self, pool_type: str = 'hs300') -> List[str]:
        """获取股票池"""
        if self.tushare_fetcher:
            try:
                return self.tushare_fetcher.get_stock_pool(pool_type)
            except:
                pass

        # 从本地文件获取
        stocks = []
        if self.data_dir.exists():
            for f in self.data_dir.glob('*.csv'):
                stocks.append(f.stem)
        return stocks[:500]

    def get_stock_data(self, code: str, days: int = 120) -> Optional[pd.DataFrame]:
        """获取股票数据"""
        # 转换代码格式：600519.SH -> sh600519, 000001.SZ -> sz000001
        local_code = code
        if '.' in code:
            parts = code.split('.')
            if parts[1] == 'SH':
                local_code = f'sh{parts[0]}'
            elif parts[1] == 'SZ':
                local_code = f'sz{parts[0]}'

        # 尝试从本地读取
        local_file = self.data_dir / f'{local_code}.csv'
        if local_file.exists():
            try:
                df = pd.read_csv(local_file)
                # 列名映射（中文->英文）
                col_map = {
                    '开盘': 'open', '最高': 'high', '最低': 'low', '收盘': 'close',
                    '成交量': 'volume', '成交额': 'amount', '换手率': 'turnover',
                    '日期': 'date', '股票代码': 'code', '涨跌幅': 'change_pct'
                }
                df = df.rename(columns=col_map)
                if len(df) >= days:
                    return df.tail(days)
                return df
            except:
                pass

        # 从Tushare获取
        if self.tushare_fetcher:
            try:
                return self.tushare_fetcher.fetch_stock_data(code, days=days)
            except:
                pass

        return None

    def get_fundamental_data(self, code: str) -> Dict:
        """获取基本面数据"""
        # 默认值设为合理的中间值，确保能获得基础分数
        default = {'pe': 20, 'pb': 2.0, 'roe': 0.12, 'revenue_growth': 0.08,
                   'profit_growth': 0.10, 'debt_ratio': 0.45, 'dividend_yield': 0.02,
                   'current_ratio': 1.5, 'gross_margin': 0.25}

        if self.tushare_fetcher:
            try:
                info = self.tushare_fetcher.get_stock_basic_info(code)
                if info:
                    return {
                        'pe': info.get('pe', 0) or 0,
                        'pb': info.get('pb', 0) or 0,
                        'roe': info.get('roe', 0) or 0,
                        'revenue_growth': info.get('revenue_yoy', 0) or 0,
                        'profit_growth': info.get('profit_yoy', 0) or 0,
                        'debt_ratio': info.get('debt_ratio', 0.5) or 0.5,
                        'dividend_yield': info.get('dv_ratio', 0) or 0,
                        'current_ratio': info.get('current_ratio', 1.5) or 1.5,
                        'gross_margin': info.get('gross_margin', 0.2) or 0.2,
                    }
            except:
                pass

        return default

    def calculate_short_term_score(self, code: str) -> Optional[Dict]:
        """计算短线评分"""
        df = self.get_stock_data(code, days=60)
        if df is None or len(df) < 20:
            return None

        try:
            # 计算各因子得分
            momentum = ShortTermFactors.momentum_score(df)
            volume = ShortTermFactors.volume_breakout_score(df)
            technical = ShortTermFactors.technical_signal_score(df)
            position = ShortTermFactors.price_position_score(df)

            # ML预测加分
            ml_score = self._get_ml_prediction(df)

            # 综合评分（满分100）
            total = momentum + volume + technical + position + ml_score

            latest = df.iloc[-1]
            return {
                'code': code,
                'name': latest.get('name', code),
                'price': float(latest['close']),
                'change_pct': float((latest['close'] - df.iloc[-2]['close']) / df.iloc[-2]['close'] * 100) if len(df) > 1 else 0,
                'momentum_score': momentum,
                'volume_score': volume,
                'technical_score': technical,
                'position_score': position,
                'ml_score': ml_score,
                'total_score': total,
                'type': 'short_term',
                'hold_days': '1-3天',
                'stop_loss': -0.03,
                'take_profit': 0.05,
            }
        except Exception as e:
            logger.debug(f"计算{code}短线评分失败: {e}")
            return None

    def calculate_long_term_score(self, code: str) -> Optional[Dict]:
        """计算长线评分"""
        df = self.get_stock_data(code, days=250)
        if df is None or len(df) < 60:
            return None

        try:
            # 获取基本面数据
            fundamental = self.get_fundamental_data(code)

            # 计算各因子得分
            value = LongTermFactors.value_score(
                fundamental['pe'], fundamental['pb'], fundamental['dividend_yield'])
            growth = LongTermFactors.growth_score(
                fundamental['revenue_growth'], fundamental['profit_growth'], fundamental['roe'])
            quality = LongTermFactors.quality_score(
                fundamental['debt_ratio'], fundamental['current_ratio'], fundamental['gross_margin'])
            trend = LongTermFactors.trend_score(df)

            # 综合评分（满分100）
            total = value + growth + quality + trend

            latest = df.iloc[-1]
            return {
                'code': code,
                'name': latest.get('name', code),
                'price': float(latest['close']),
                'pe': fundamental['pe'],
                'pb': fundamental['pb'],
                'roe': fundamental['roe'],
                'value_score': value,
                'growth_score': growth,
                'quality_score': quality,
                'trend_score': trend,
                'total_score': total,
                'type': 'long_term',
                'hold_period': '1年',
                'stop_loss': -0.15,
                'take_profit': 0.50,
            }
        except Exception as e:
            logger.debug(f"计算{code}长线评分失败: {e}")
            return None

    def _get_ml_prediction(self, df: pd.DataFrame) -> float:
        """获取ML预测得分"""
        if not self.ml_models or len(df) < 10:
            return 0

        try:
            # 提取特征
            close = df['close'].values
            volume = df['volume'].values

            features = [
                (close[-1] - close[-2]) / close[-2] if len(close) > 1 else 0,  # 日涨跌
                (close[-1] - close[-5]) / close[-5] if len(close) > 5 else 0,  # 5日涨跌
                volume[-1] / np.mean(volume[-5:]) if len(volume) > 5 else 1,   # 量比
                np.std(np.diff(close[-10:]) / close[-11:-1]) if len(close) > 10 else 0,  # 波动率
            ]

            # 补齐特征
            while len(features) < 8:
                features.append(0)

            X = np.array(features[:8]).reshape(1, -1)

            # 模型预测
            scores = []
            for model in self.ml_models.values():
                try:
                    if hasattr(model, 'predict_proba'):
                        proba = model.predict_proba(X)[0]
                        scores.append(proba[1] if len(proba) > 1 else proba[0])
                except:
                    pass

            if scores:
                return np.mean(scores) * 20  # 最高20分

        except:
            pass

        return 0

    def recommend_short_term(self, top_n: int = 5, min_score: int = 40) -> List[Dict]:
        """短线推荐：每3天推荐5只潜力股"""
        logger.info("=" * 60)
        logger.info(f"开始短线选股 - {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        logger.info("=" * 60)

        # 获取股票池
        stocks = self.get_stock_pool('hs300')
        logger.info(f"股票池: {len(stocks)}只")

        # 预先批量获取基本信息（优化API调用）
        if self.tushare_fetcher and hasattr(self.tushare_fetcher, 'batch_get_stock_basic_info'):
            logger.info("预加载股票基本信息...")
            self.tushare_fetcher.batch_get_stock_basic_info(stocks[:200])

        # 并发计算评分
        results = []
        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = {executor.submit(self.calculate_short_term_score, code): code
                      for code in stocks[:200]}

            for future in as_completed(futures):
                result = future.result()
                if result and result['total_score'] >= min_score:
                    results.append(result)

        # 排序
        results.sort(key=lambda x: x['total_score'], reverse=True)

        # 过滤已推荐的股票（3天内不重复推荐）
        recent_codes = set()
        for rec in self.recommendation_history.get('short_term', [])[-15:]:
            if (datetime.now() - datetime.fromisoformat(rec['date'])).days < 3:
                recent_codes.update(rec.get('codes', []))

        filtered = [r for r in results if r['code'] not in recent_codes]

        # 取TOP N
        recommendations = filtered[:top_n]

        # 记录历史
        if recommendations:
            self.recommendation_history['short_term'].append({
                'date': datetime.now().isoformat(),
                'codes': [r['code'] for r in recommendations],
                'count': len(recommendations)
            })
            self._save_history()

        logger.info(f"短线推荐完成: {len(recommendations)}只")
        return recommendations

    def recommend_long_term(self, top_n: int = 5, min_score: int = 30) -> List[Dict]:
        """长线推荐：推荐5只价值股（持有1年）"""
        logger.info("=" * 60)
        logger.info(f"开始长线选股 - {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        logger.info("=" * 60)

        # 获取股票池
        stocks = self.get_stock_pool('hs300')
        logger.info(f"股票池: {len(stocks)}只")

        # 预先批量获取基本信息（优化API调用）
        if self.tushare_fetcher and hasattr(self.tushare_fetcher, 'batch_get_stock_basic_info'):
            logger.info("预加载股票基本信息...")
            self.tushare_fetcher.batch_get_stock_basic_info(stocks[:200])

        # 并发计算评分
        results = []
        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = {executor.submit(self.calculate_long_term_score, code): code
                      for code in stocks[:200]}

            for future in as_completed(futures):
                result = future.result()
                if result and result['total_score'] >= min_score:
                    results.append(result)

        # 排序
        results.sort(key=lambda x: x['total_score'], reverse=True)

        # 取TOP N
        recommendations = results[:top_n]

        # 记录历史
        if recommendations:
            self.recommendation_history['long_term'].append({
                'date': datetime.now().isoformat(),
                'codes': [r['code'] for r in recommendations],
                'count': len(recommendations)
            })
            self._save_history()

        logger.info(f"长线推荐完成: {len(recommendations)}只")
        return recommendations

    def format_short_term_message(self, recommendations: List[Dict]) -> Tuple[str, str]:
        """格式化短线推荐消息"""
        title = f"📈 短线潜力股推荐 ({datetime.now().strftime('%m-%d')})"

        lines = [
            "=" * 40,
            "🚀 短线潜力股 TOP5（持有1-3天）",
            "=" * 40,
            ""
        ]

        for i, stock in enumerate(recommendations, 1):
            change_str = f"+{stock['change_pct']:.2f}%" if stock['change_pct'] > 0 else f"{stock['change_pct']:.2f}%"
            lines.extend([
                f"{i}. {stock['name']} ({stock['code']})",
                f"   💰 现价: {stock['price']:.2f}元 ({change_str})",
                f"   📊 综合评分: {stock['total_score']:.0f}分",
                f"   📈 动量: {stock['momentum_score']:.0f} | 放量: {stock['volume_score']:.0f}",
                f"   🎯 技术: {stock['technical_score']:.0f} | 位置: {stock['position_score']:.0f}",
                f"   ⚠️ 止损: {stock['stop_loss']*100:.0f}% | 止盈: {stock['take_profit']*100:.0f}%",
                ""
            ])

        lines.extend([
            "=" * 40,
            "💡 操作建议:",
            "• 分批建仓，单只不超过总资金10%",
            "• 严格执行止损止盈",
            "• 持有1-3天，快进快出",
            "",
            "⚠️ 风险提示: 仅供参考，投资需谨慎",
            f"🕐 生成时间: {datetime.now().strftime('%H:%M:%S')}"
        ])

        return title, "\n".join(lines)

    def format_long_term_message(self, recommendations: List[Dict]) -> Tuple[str, str]:
        """格式化长线推荐消息"""
        title = f"💎 长线价值股推荐 ({datetime.now().strftime('%m-%d')})"

        lines = [
            "=" * 40,
            "💎 长线价值股 TOP5（持有1年）",
            "=" * 40,
            ""
        ]

        for i, stock in enumerate(recommendations, 1):
            lines.extend([
                f"{i}. {stock['name']} ({stock['code']})",
                f"   💰 现价: {stock['price']:.2f}元",
                f"   📊 综合评分: {stock['total_score']:.0f}分",
                f"   📈 PE: {stock['pe']:.1f} | PB: {stock['pb']:.2f} | ROE: {stock['roe']*100:.1f}%",
                f"   🎯 价值: {stock['value_score']:.0f} | 成长: {stock['growth_score']:.0f}",
                f"   ✨ 质量: {stock['quality_score']:.0f} | 趋势: {stock['trend_score']:.0f}",
                f"   ⚠️ 止损: {stock['stop_loss']*100:.0f}% | 目标: +{stock['take_profit']*100:.0f}%",
                ""
            ])

        lines.extend([
            "=" * 40,
            "💡 投资建议:",
            "• 分批建仓，逢低加仓",
            "• 长期持有，忽略短期波动",
            "• 定期检视基本面变化",
            "",
            "⚠️ 风险提示: 仅供参考，投资需谨慎",
            f"🕐 生成时间: {datetime.now().strftime('%H:%M:%S')}"
        ])

        return title, "\n".join(lines)

    def send_notification(self, title: str, message: str) -> bool:
        """发送通知"""
        success = False

        # 微信通知
        try:
            from wechat_notifier import WeChatNotifier
            notifier = WeChatNotifier()
            if notifier.send(title, message):
                logger.info("微信通知发送成功")
                success = True
        except Exception as e:
            logger.warning(f"微信通知失败: {e}")

        # 打印到控制台（处理编码问题）
        try:
            print("\n" + message)
        except UnicodeEncodeError:
            # Windows GBK编码不支持emoji，移除后打印
            import re
            clean_msg = re.sub(r'[^\x00-\x7F\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]+', '', message)
            print("\n" + clean_msg)

        return success

    def save_recommendations(self, short_term: List[Dict], long_term: List[Dict]):
        """保存推荐结果"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

        # 保存JSON
        result = {
            'timestamp': datetime.now().isoformat(),
            'short_term': short_term,
            'long_term': long_term
        }

        json_file = self.output_dir / f'recommendations_{timestamp}.json'
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)

        # 保存CSV
        if short_term:
            df_short = pd.DataFrame(short_term)
            df_short.to_csv(self.output_dir / f'short_term_{timestamp}.csv',
                          index=False, encoding='utf-8-sig')

        if long_term:
            df_long = pd.DataFrame(long_term)
            df_long.to_csv(self.output_dir / f'long_term_{timestamp}.csv',
                         index=False, encoding='utf-8-sig')

        logger.info(f"推荐结果已保存: {json_file}")

    def run(self, send_notification: bool = True):
        """运行推荐系统"""
        logger.info("=" * 60)
        logger.info("统一股票推荐系统启动")
        logger.info("=" * 60)

        # 短线推荐
        short_term = self.recommend_short_term(top_n=5)

        # 长线推荐
        long_term = self.recommend_long_term(top_n=5)

        # 保存结果
        self.save_recommendations(short_term, long_term)

        # 发送通知
        if send_notification:
            if short_term:
                title, msg = self.format_short_term_message(short_term)
                self.send_notification(title, msg)

            if long_term:
                title, msg = self.format_long_term_message(long_term)
                self.send_notification(title, msg)

        return {'short_term': short_term, 'long_term': long_term}


# ==================== 定时任务调度器 ====================
class RecommendationScheduler:
    """推荐任务调度器"""

    def __init__(self):
        self.recommender = UnifiedStockRecommender()
        self.last_short_term_date = None

    def should_run_short_term(self) -> bool:
        """检查是否应该运行短线推荐（每3天一次）"""
        if self.last_short_term_date is None:
            return True

        days_since_last = (datetime.now() - self.last_short_term_date).days
        return days_since_last >= 3

    def run_short_term_task(self):
        """运行短线推荐任务"""
        if not self.should_run_short_term():
            logger.info("距离上次短线推荐不足3天，跳过")
            return

        logger.info("执行短线推荐任务")
        short_term = self.recommender.recommend_short_term(top_n=5)

        if short_term:
            title, msg = self.recommender.format_short_term_message(short_term)
            self.recommender.send_notification(title, msg)
            self.last_short_term_date = datetime.now()

    def run_long_term_task(self):
        """运行长线推荐任务（每月一次）"""
        logger.info("执行长线推荐任务")
        long_term = self.recommender.recommend_long_term(top_n=5)

        if long_term:
            title, msg = self.recommender.format_long_term_message(long_term)
            self.recommender.send_notification(title, msg)

    def start_scheduler(self, short_term_time: str = "09:00", long_term_day: int = 1):
        """启动定时调度"""
        import schedule

        # 短线推荐：每天9点检查（实际每3天执行一次）
        schedule.every().day.at(short_term_time).do(self.run_short_term_task)

        # 长线推荐：每月1号
        schedule.every().day.at("09:30").do(
            lambda: self.run_long_term_task() if datetime.now().day == long_term_day else None
        )

        logger.info(f"定时任务已设置:")
        logger.info(f"  短线推荐: 每3天 {short_term_time}")
        logger.info(f"  长线推荐: 每月{long_term_day}号")

        try:
            while True:
                schedule.run_pending()
                import time
                time.sleep(60)
        except KeyboardInterrupt:
            logger.info("调度器已停止")


# ==================== 主函数 ====================
def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description='统一股票推荐系统')
    parser.add_argument('--mode', type=str, default='all',
                       choices=['all', 'short', 'long', 'schedule'],
                       help='运行模式: all=全部, short=短线, long=长线, schedule=定时')
    parser.add_argument('--notify', action='store_true', default=True,
                       help='是否发送通知')
    parser.add_argument('--top-n', type=int, default=5,
                       help='推荐数量')

    args = parser.parse_args()

    print("=" * 60)
    print("[Stock Recommender] 统一股票推荐系统")
    print("=" * 60)

    if args.mode == 'schedule':
        scheduler = RecommendationScheduler()
        scheduler.start_scheduler()
    else:
        recommender = UnifiedStockRecommender()

        if args.mode in ['all', 'short']:
            short_term = recommender.recommend_short_term(top_n=args.top_n)
            if short_term and args.notify:
                title, msg = recommender.format_short_term_message(short_term)
                recommender.send_notification(title, msg)

        if args.mode in ['all', 'long']:
            long_term = recommender.recommend_long_term(top_n=args.top_n)
            if long_term and args.notify:
                title, msg = recommender.format_long_term_message(long_term)
                recommender.send_notification(title, msg)

        if args.mode == 'all':
            recommender.save_recommendations(
                short_term if args.mode in ['all', 'short'] else [],
                long_term if args.mode in ['all', 'long'] else []
            )


if __name__ == '__main__':
    main()
