"""
财经新闻情绪分析模块
分析新闻的情绪倾向，用于辅助交易决策
"""

import json
import os
from datetime import datetime
from typing import List, Dict
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class NewsAnalyzer:
    """新闻情绪分析器"""

    def __init__(self):
        # 定义正面和负面关键词
        self.positive_keywords = [
            '上涨', '增长', '利好', '突破', '创新高', '盈利', '增加',
            '提升', '改善', '强劲', '乐观', '看好', '买入', '推荐',
            '机会', '复苏', '回暖', '向好', '积极', '超预期'
        ]

        self.negative_keywords = [
            '下跌', '下降', '利空', '暴跌', '创新低', '亏损', '减少',
            '下滑', '恶化', '疲软', '悲观', '看空', '卖出', '风险',
            '危机', '衰退', '下行', '承压', '消极', '不及预期'
        ]

    def analyze_sentiment(self, text: str) -> Dict:
        """分析文本情绪"""
        if not text:
            return {'score': 0, 'sentiment': 'neutral'}

        positive_count = sum(1 for keyword in self.positive_keywords if keyword in text)
        negative_count = sum(1 for keyword in self.negative_keywords if keyword in text)

        # 计算情绪得分 (-1 到 1)
        total = positive_count + negative_count
        if total == 0:
            score = 0
            sentiment = 'neutral'
        else:
            score = (positive_count - negative_count) / total
            if score > 0.2:
                sentiment = 'positive'
            elif score < -0.2:
                sentiment = 'negative'
            else:
                sentiment = 'neutral'

        return {
            'score': round(score, 2),
            'sentiment': sentiment,
            'positive_count': positive_count,
            'negative_count': negative_count
        }

    def analyze_news_list(self, news_list: List[Dict]) -> List[Dict]:
        """分析新闻列表"""
        analyzed_news = []

        for news in news_list:
            text = news.get('title', '') + ' ' + news.get('content', '')
            sentiment = self.analyze_sentiment(text)

            analyzed_news.append({
                **news,
                'sentiment_score': sentiment['score'],
                'sentiment': sentiment['sentiment'],
                'positive_keywords': sentiment['positive_count'],
                'negative_keywords': sentiment['negative_count']
            })

        return analyzed_news

    def get_market_sentiment(self, news_list: List[Dict]) -> Dict:
        """获取整体市场情绪"""
        if not news_list:
            return {'overall_score': 0, 'overall_sentiment': 'neutral'}

        total_score = 0
        positive_count = 0
        negative_count = 0
        neutral_count = 0

        for news in news_list:
            text = news.get('title', '') + ' ' + news.get('content', '')
            sentiment = self.analyze_sentiment(text)

            total_score += sentiment['score']

            if sentiment['sentiment'] == 'positive':
                positive_count += 1
            elif sentiment['sentiment'] == 'negative':
                negative_count += 1
            else:
                neutral_count += 1

        avg_score = total_score / len(news_list)

        if avg_score > 0.1:
            overall_sentiment = 'positive'
        elif avg_score < -0.1:
            overall_sentiment = 'negative'
        else:
            overall_sentiment = 'neutral'

        return {
            'overall_score': round(avg_score, 2),
            'overall_sentiment': overall_sentiment,
            'positive_news': positive_count,
            'negative_news': negative_count,
            'neutral_news': neutral_count,
            'total_news': len(news_list)
        }

    def generate_report(self, news_list: List[Dict], output_file: str = None):
        """生成情绪分析报告"""
        analyzed_news = self.analyze_news_list(news_list)
        market_sentiment = self.get_market_sentiment(news_list)

        if not output_file:
            output_file = f"data/news/sentiment_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"

        os.makedirs(os.path.dirname(output_file), exist_ok=True)

        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("# 财经新闻情绪分析报告\n\n")
            f.write(f"**分析时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")

            # 整体市场情绪
            f.write("## 整体市场情绪\n\n")
            f.write(f"- **情绪得分**: {market_sentiment['overall_score']}\n")
            f.write(f"- **情绪倾向**: {market_sentiment['overall_sentiment']}\n")
            f.write(f"- **正面新闻**: {market_sentiment['positive_news']} 条\n")
            f.write(f"- **负面新闻**: {market_sentiment['negative_news']} 条\n")
            f.write(f"- **中性新闻**: {market_sentiment['neutral_news']} 条\n")
            f.write(f"- **新闻总数**: {market_sentiment['total_news']} 条\n\n")

            # 情绪建议
            f.write("## 交易建议\n\n")
            if market_sentiment['overall_sentiment'] == 'positive':
                f.write("✅ **市场情绪偏向乐观**，可考虑适度增加仓位或持有优质股票。\n\n")
            elif market_sentiment['overall_sentiment'] == 'negative':
                f.write("⚠️ **市场情绪偏向悲观**，建议谨慎操作，控制仓位或观望为主。\n\n")
            else:
                f.write("➡️ **市场情绪中性**，建议保持现有策略，关注个股机会。\n\n")

            # 详细新闻列表
            f.write("## 新闻详情\n\n")

            # 按情绪分类
            positive_news = [n for n in analyzed_news if n['sentiment'] == 'positive']
            negative_news = [n for n in analyzed_news if n['sentiment'] == 'negative']

            if positive_news:
                f.write("### 正面新闻\n\n")
                for i, news in enumerate(positive_news[:10], 1):
                    f.write(f"{i}. **{news['title']}** (得分: {news['sentiment_score']})\n")
                    f.write(f"   - 来源: {news['source']} | 时间: {news['publish_time']}\n\n")

            if negative_news:
                f.write("### 负面新闻\n\n")
                for i, news in enumerate(negative_news[:10], 1):
                    f.write(f"{i}. **{news['title']}** (得分: {news['sentiment_score']})\n")
                    f.write(f"   - 来源: {news['source']} | 时间: {news['publish_time']}\n\n")

        logger.info(f"情绪分析报告已保存到: {output_file}")
        return output_file, market_sentiment


def main():
    """主函数"""
    # 查找最新的新闻数据文件
    news_dir = 'data/news'
    if not os.path.exists(news_dir):
        print("未找到新闻数据目录，请先运行 news_spider.py 爬取新闻")
        return

    json_files = [f for f in os.listdir(news_dir) if f.startswith('news_') and f.endswith('.json')]
    if not json_files:
        print("未找到新闻数据文件，请先运行 news_spider.py 爬取新闻")
        return

    # 使用最新的文件
    latest_file = sorted(json_files)[-1]
    filepath = os.path.join(news_dir, latest_file)

    print(f"正在分析新闻文件: {filepath}")

    # 读取新闻数据
    with open(filepath, 'r', encoding='utf-8') as f:
        news_list = json.load(f)

    # 创建分析器
    analyzer = NewsAnalyzer()

    # 生成报告
    report_file, sentiment = analyzer.generate_report(news_list)

    # 显示结果
    print("\n" + "=" * 80)
    print("市场情绪分析结果:")
    print("=" * 80)
    print(f"情绪得分: {sentiment['overall_score']}")
    print(f"情绪倾向: {sentiment['overall_sentiment']}")
    print(f"正面新闻: {sentiment['positive_news']} 条")
    print(f"负面新闻: {sentiment['negative_news']} 条")
    print(f"中性新闻: {sentiment['neutral_news']} 条")
    print(f"\n报告已保存到: {report_file}")


if __name__ == '__main__':
    main()
