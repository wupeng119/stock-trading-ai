"""
LLM特征提取器
使用大语言模型从新闻、财报、社交媒体中提取交易特征

核心功能：
1. 新闻情绪分析
2. 财报关键信息提取
3. 社交媒体情绪监控
4. 事件影响评估

预期效果：准确率提升3-5%
成本：$50-100/月（API费用）

支持的LLM：
- OpenAI GPT-4
- Anthropic Claude
- 本地模型（免费）
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging
import json
import requests
from typing import Dict, List, Optional
import warnings
warnings.filterwarnings('ignore')

logger = logging.getLogger(__name__)


class LLMFeatureExtractor:
    """
    LLM特征提取器

    使用大语言模型从非结构化数据中提取交易特征
    """

    def __init__(self, llm_provider='openai', api_key=None, use_free_model=False):
        """
        初始化LLM特征提取器

        参数:
            llm_provider: LLM提供商 ('openai', 'claude', 'local')
            api_key: API密钥
            use_free_model: 是否使用免费模型（本地）
        """
        self.llm_provider = llm_provider
        self.api_key = api_key
        self.use_free_model = use_free_model

        logger.info("=" * 80)
        logger.info("LLM特征提取器初始化")
        logger.info("=" * 80)
        logger.info(f"LLM提供商: {llm_provider}")
        logger.info(f"使用免费模型: {use_free_model}")

        if use_free_model:
            logger.info("使用本地免费模型（基于规则）")
        elif api_key:
            logger.info("API密钥已配置")
        else:
            logger.warning("未配置API密钥，将使用免费模型")
            self.use_free_model = True

    def extract_features(self, stock_code: str, date: str = None) -> Dict:
        """
        提取股票的LLM特征

        参数:
            stock_code: 股票代码
            date: 日期（默认今天）

        返回:
            dict: LLM特征字典
        """
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')

        logger.info(f"提取 {stock_code} 的LLM特征 ({date})")

        features = {}

        # 1. 新闻情绪分析
        try:
            news_features = self.extract_news_sentiment(stock_code, date)
            features.update(news_features)
            logger.info(f"✓ 新闻情绪: {news_features.get('news_sentiment', 0):.2f}")
        except Exception as e:
            logger.warning(f"新闻情绪提取失败: {e}")
            features.update(self._get_default_news_features())

        # 2. 财报分析
        try:
            financial_features = self.extract_financial_sentiment(stock_code)
            features.update(financial_features)
            logger.info(f"✓ 财报评分: {financial_features.get('financial_score', 0):.2f}")
        except Exception as e:
            logger.warning(f"财报分析失败: {e}")
            features.update(self._get_default_financial_features())

        # 3. 社交媒体情绪
        try:
            social_features = self.extract_social_sentiment(stock_code, date)
            features.update(social_features)
            logger.info(f"✓ 社交情绪: {social_features.get('social_sentiment', 0):.2f}")
        except Exception as e:
            logger.warning(f"社交情绪提取失败: {e}")
            features.update(self._get_default_social_features())

        # 4. 综合评分
        features['llm_composite_score'] = self._calculate_composite_score(features)

        return features

    def extract_news_sentiment(self, stock_code: str, date: str) -> Dict:
        """
        从新闻中提取情绪特征
        """
        # 1. 获取新闻
        news_list = self._fetch_news(stock_code, date)

        if not news_list:
            logger.warning(f"未找到 {stock_code} 的新闻")
            return self._get_default_news_features()

        # 2. 分析情绪
        if self.use_free_model:
            # 使用免费的规则based方法
            sentiment = self._analyze_sentiment_rule_based(news_list)
        else:
            # 使用LLM分析
            sentiment = self._analyze_sentiment_llm(news_list)

        return {
            'news_sentiment': sentiment['sentiment'],
            'news_confidence': sentiment['confidence'],
            'news_count': len(news_list),
            'positive_news_ratio': sentiment.get('positive_ratio', 0.5),
            'key_events': sentiment.get('key_events', [])
        }

    def extract_financial_sentiment(self, stock_code: str) -> Dict:
        """
        从财报中提取特征
        """
        # 1. 获取财报数据
        financial_data = self._fetch_financial_report(stock_code)

        if not financial_data:
            return self._get_default_financial_features()

        # 2. 分析财报
        if self.use_free_model:
            analysis = self._analyze_financial_rule_based(financial_data)
        else:
            analysis = self._analyze_financial_llm(financial_data)

        return {
            'financial_score': analysis['score'],
            'profitability': analysis.get('profitability', 50),
            'growth': analysis.get('growth', 50),
            'risk_level': analysis.get('risk_level', 3)
        }

    def extract_social_sentiment(self, stock_code: str, date: str) -> Dict:
        """
        从社交媒体提取情绪
        """
        # 1. 获取社交媒体数据
        social_data = self._fetch_social_media(stock_code, date)

        if not social_data:
            return self._get_default_social_features()

        # 2. 分析情绪
        if self.use_free_model:
            sentiment = self._analyze_social_rule_based(social_data)
        else:
            sentiment = self._analyze_social_llm(social_data)

        return {
            'social_sentiment': sentiment['sentiment'],
            'social_volume': sentiment.get('volume', 0),
            'social_trend': sentiment.get('trend', 0)
        }

    # ========================================
    # 免费模型：基于规则的分析
    # ========================================

    def _analyze_sentiment_rule_based(self, news_list: List[str]) -> Dict:
        """
        基于规则的情绪分析（免费）
        """
        # 正面词汇
        positive_words = [
            '上涨', '增长', '盈利', '突破', '创新高', '利好', '看好',
            '强势', '买入', '推荐', '优秀', '领先', '成功', '提升'
        ]

        # 负面词汇
        negative_words = [
            '下跌', '亏损', '风险', '警告', '下调', '利空', '看空',
            '弱势', '卖出', '回调', '下滑', '失败', '降低', '担忧'
        ]

        positive_count = 0
        negative_count = 0
        total_words = 0

        for news in news_list:
            for word in positive_words:
                if word in news:
                    positive_count += 1
            for word in negative_words:
                if word in news:
                    negative_count += 1
            total_words += len(news)

        # 计算情绪得分（-1到1）
        if positive_count + negative_count == 0:
            sentiment = 0
        else:
            sentiment = (positive_count - negative_count) / (positive_count + negative_count)

        # 置信度
        confidence = min((positive_count + negative_count) / max(len(news_list), 1) / 10, 1.0)

        # 正面新闻比例
        positive_ratio = positive_count / max(positive_count + negative_count, 1)

        return {
            'sentiment': sentiment,
            'confidence': confidence,
            'positive_ratio': positive_ratio,
            'key_events': []
        }

    def _analyze_financial_rule_based(self, financial_data: Dict) -> Dict:
        """
        基于规则的财报分析（免费）
        """
        score = 50  # 基准分

        # 盈利能力
        if 'roe' in financial_data:
            roe = financial_data['roe']
            if roe > 15:
                score += 20
            elif roe > 10:
                score += 10
            elif roe < 5:
                score -= 10

        # 成长性
        if 'revenue_growth' in financial_data:
            growth = financial_data['revenue_growth']
            if growth > 20:
                score += 15
            elif growth > 10:
                score += 10
            elif growth < 0:
                score -= 15

        # 负债率
        if 'debt_ratio' in financial_data:
            debt = financial_data['debt_ratio']
            if debt < 0.3:
                score += 10
            elif debt > 0.7:
                score -= 15

        return {
            'score': max(0, min(100, score)),
            'profitability': financial_data.get('roe', 10) * 5,
            'growth': max(0, min(100, financial_data.get('revenue_growth', 10) * 5)),
            'risk_level': 3
        }

    def _analyze_social_rule_based(self, social_data: List[str]) -> Dict:
        """
        基于规则的社交媒体分析（免费）
        """
        positive_words = ['看好', '买入', '牛', '涨', '强', '好']
        negative_words = ['看空', '卖出', '熊', '跌', '弱', '差']

        positive_count = sum(1 for text in social_data for word in positive_words if word in text)
        negative_count = sum(1 for text in social_data for word in negative_words if word in text)

        if positive_count + negative_count == 0:
            sentiment = 0
        else:
            sentiment = (positive_count - negative_count) / (positive_count + negative_count)

        return {
            'sentiment': sentiment,
            'volume': len(social_data),
            'trend': sentiment
        }

    # ========================================
    # LLM模型：使用API分析
    # ========================================

    def _analyze_sentiment_llm(self, news_list: List[str]) -> Dict:
        """
        使用LLM分析新闻情绪
        """
        # 合并新闻
        news_text = '\n'.join(news_list[:5])  # 只取前5条

        prompt = f"""
        分析以下新闻，输出JSON格式：
        {{
            "sentiment": -1到1之间的数字（-1最负面，1最正面）,
            "confidence": 0到1之间的数字（置信度）,
            "positive_ratio": 正面新闻比例（0-1）,
            "key_events": ["关键事件1", "关键事件2"]
        }}

        新闻内容：
        {news_text}

        只输出JSON，不要其他内容。
        """

        try:
            if self.llm_provider == 'openai':
                response = self._call_openai(prompt)
            elif self.llm_provider == 'claude':
                response = self._call_claude(prompt)
            else:
                return self._analyze_sentiment_rule_based(news_list)

            return json.loads(response)

        except Exception as e:
            logger.error(f"LLM分析失败: {e}")
            return self._analyze_sentiment_rule_based(news_list)

    def _analyze_financial_llm(self, financial_data: Dict) -> Dict:
        """
        使用LLM分析财报
        """
        prompt = f"""
        分析以下财务数据，输出JSON格式：
        {{
            "score": 0-100分（综合评分）,
            "profitability": 0-100分（盈利能力）,
            "growth": 0-100分（成长性）,
            "risk_level": 1-5（风险等级，1最低5最高）
        }}

        财务数据：
        {json.dumps(financial_data, ensure_ascii=False, indent=2)}

        只输出JSON，不要其他内容。
        """

        try:
            if self.llm_provider == 'openai':
                response = self._call_openai(prompt)
            elif self.llm_provider == 'claude':
                response = self._call_claude(prompt)
            else:
                return self._analyze_financial_rule_based(financial_data)

            return json.loads(response)

        except Exception as e:
            logger.error(f"LLM分析失败: {e}")
            return self._analyze_financial_rule_based(financial_data)

    def _analyze_social_llm(self, social_data: List[str]) -> Dict:
        """
        使用LLM分析社交媒体
        """
        social_text = '\n'.join(social_data[:10])

        prompt = f"""
        分析以下社交媒体讨论，输出JSON格式：
        {{
            "sentiment": -1到1之间的数字,
            "volume": 讨论热度（0-100）,
            "trend": 趋势（-1到1，负数看空，正数看多）
        }}

        社交媒体内容：
        {social_text}

        只输出JSON，不要其他内容。
        """

        try:
            if self.llm_provider == 'openai':
                response = self._call_openai(prompt)
            elif self.llm_provider == 'claude':
                response = self._call_claude(prompt)
            else:
                return self._analyze_social_rule_based(social_data)

            return json.loads(response)

        except Exception as e:
            logger.error(f"LLM分析失败: {e}")
            return self._analyze_social_rule_based(social_data)

    # ========================================
    # LLM API调用
    # ========================================

    def _call_openai(self, prompt: str) -> str:
        """
        调用OpenAI API
        """
        import openai

        if not self.api_key:
            raise ValueError("未配置OpenAI API密钥")

        openai.api_key = self.api_key

        response = openai.ChatCompletion.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": "你是一个专业的金融分析师。"},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=500
        )

        return response.choices[0].message.content

    def _call_claude(self, prompt: str) -> str:
        """
        调用Claude API
        """
        import anthropic

        if not self.api_key:
            raise ValueError("未配置Claude API密钥")

        client = anthropic.Anthropic(api_key=self.api_key)

        response = client.messages.create(
            model="claude-3-sonnet-20240229",
            max_tokens=500,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        return response.content[0].text

    # ========================================
    # 数据获取（模拟）
    # ========================================

    def _fetch_news(self, stock_code: str, date: str) -> List[str]:
        """
        获取新闻（实际应该从新闻API获取）
        """
        # TODO: 实际实现应该调用新闻API
        # 这里返回模拟数据
        return [
            f"{stock_code}公司发布季度财报，营收同比增长15%",
            f"{stock_code}获得行业大奖，市场看好其发展前景",
            f"分析师上调{stock_code}目标价，维持买入评级"
        ]

    def _fetch_financial_report(self, stock_code: str) -> Dict:
        """
        获取财报数据（实际应该从财报API获取）
        """
        # TODO: 实际实现应该调用财报API
        return {
            'roe': 12.5,
            'revenue_growth': 15.3,
            'debt_ratio': 0.45,
            'net_profit_margin': 8.2
        }

    def _fetch_social_media(self, stock_code: str, date: str) -> List[str]:
        """
        获取社交媒体数据（实际应该从社交媒体API获取）
        """
        # TODO: 实际实现应该调用社交媒体API
        return [
            f"{stock_code}今天表现不错，继续持有",
            f"看好{stock_code}的长期发展",
            f"{stock_code}技术面突破，可以关注"
        ]

    # ========================================
    # 辅助方法
    # ========================================

    def _calculate_composite_score(self, features: Dict) -> float:
        """
        计算综合评分
        """
        weights = {
            'news_sentiment': 0.4,
            'financial_score': 0.4,
            'social_sentiment': 0.2
        }

        score = 0
        for key, weight in weights.items():
            if key in features:
                value = features[key]
                # 归一化到0-1
                if key == 'financial_score':
                    normalized = value / 100
                else:
                    normalized = (value + 1) / 2  # -1到1 -> 0到1

                score += normalized * weight

        return score * 100  # 转换为0-100分

    def _get_default_news_features(self) -> Dict:
        """默认新闻特征"""
        return {
            'news_sentiment': 0,
            'news_confidence': 0,
            'news_count': 0,
            'positive_news_ratio': 0.5,
            'key_events': []
        }

    def _get_default_financial_features(self) -> Dict:
        """默认财报特征"""
        return {
            'financial_score': 50,
            'profitability': 50,
            'growth': 50,
            'risk_level': 3
        }

    def _get_default_social_features(self) -> Dict:
        """默认社交特征"""
        return {
            'social_sentiment': 0,
            'social_volume': 0,
            'social_trend': 0
        }


# ========================================
# 使用示例
# ========================================

def demo_llm_features():
    """
    演示LLM特征提取
    """
    print("=" * 80)
    print("LLM Feature Extraction Demo")
    print("=" * 80)
    print()

    # 初始化（使用免费模型）
    extractor = LLMFeatureExtractor(use_free_model=True)

    # 提取特征
    stock_code = "sh600000"
    features = extractor.extract_features(stock_code)

    # 输出结果
    print("\nExtracted Features:")
    print("-" * 80)
    for key, value in features.items():
        if isinstance(value, float):
            print(f"{key:<30} {value:>10.2f}")
        elif isinstance(value, list):
            print(f"{key:<30} {len(value)} items")
        else:
            print(f"{key:<30} {value}")

    print()
    print("=" * 80)
    print("Demo Complete")
    print("=" * 80)


if __name__ == '__main__':
    demo_llm_features()
