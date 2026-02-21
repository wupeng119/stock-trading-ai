"""
新闻情绪集成示例
展示如何在量化交易系统中使用新闻情绪数据
"""

import json
import os
from datetime import datetime
from news_spider_v2 import ImprovedFinanceNewsSpider
from news_analyzer import NewsAnalyzer


class NewsIntegration:
    """新闻情绪集成类"""

    def __init__(self):
        self.spider = ImprovedFinanceNewsSpider()
        self.analyzer = NewsAnalyzer()
        self.sentiment_cache = {}

    def update_news(self):
        """更新新闻数据"""
        print("正在更新新闻数据...")
        news_list = self.spider.crawl_all(use_sample=False)

        if news_list:
            self.spider.save_to_json()
            print(f"[OK] 成功获取 {len(news_list)} 条新闻")
            return news_list
        else:
            print("[ERROR] 未能获取新闻数据")
            return []

    def get_market_sentiment(self) -> dict:
        """获取市场情绪"""
        news_dir = 'data/news'

        if not os.path.exists(news_dir):
            return {'overall_score': 0, 'overall_sentiment': 'neutral'}

        # 查找最新的新闻文件
        json_files = [f for f in os.listdir(news_dir)
                      if f.startswith('news_') and f.endswith('.json')]

        if not json_files:
            return {'overall_score': 0, 'overall_sentiment': 'neutral'}

        # 使用最新文件
        latest_file = sorted(json_files)[-1]
        filepath = os.path.join(news_dir, latest_file)

        with open(filepath, 'r', encoding='utf-8') as f:
            news_list = json.load(f)

        sentiment = self.analyzer.get_market_sentiment(news_list)
        return sentiment

    def get_position_adjustment(self) -> float:
        """根据新闻情绪获取仓位调整系数"""
        sentiment = self.get_market_sentiment()
        score = sentiment['overall_score']

        if score > 0.5:
            # 强烈正面情绪，增加20%仓位
            return 1.2
        elif score > 0.2:
            # 正面情绪，增加10%仓位
            return 1.1
        elif score < -0.5:
            # 强烈负面情绪，减少30%仓位
            return 0.7
        elif score < -0.2:
            # 负面情绪，减少15%仓位
            return 0.85
        else:
            # 中性情绪，保持正常仓位
            return 1.0

    def should_trade_today(self) -> bool:
        """判断今天是否适合交易"""
        sentiment = self.get_market_sentiment()
        score = sentiment['overall_score']

        # 如果市场情绪极度悲观，建议观望
        if score < -0.7:
            return False

        return True

    def get_trading_strategy(self) -> str:
        """获取交易策略建议"""
        sentiment = self.get_market_sentiment()
        score = sentiment['overall_score']

        if score > 0.5:
            return "aggressive"  # 激进策略
        elif score > 0.2:
            return "moderate"    # 稳健策略
        elif score < -0.5:
            return "defensive"   # 防守策略
        elif score < -0.2:
            return "conservative"  # 保守策略
        else:
            return "balanced"    # 平衡策略

    def generate_daily_report(self):
        """生成每日新闻情绪报告"""
        print("\n" + "=" * 80)
        print("每日新闻情绪报告")
        print("=" * 80)

        # 更新新闻
        news_list = self.update_news()

        if not news_list:
            print("无法生成报告：未获取到新闻数据")
            return

        # 分析情绪
        sentiment = self.analyzer.get_market_sentiment(news_list)

        print(f"\n【市场情绪】")
        print(f"  情绪得分: {sentiment['overall_score']}")
        print(f"  情绪倾向: {sentiment['overall_sentiment']}")
        print(f"  正面新闻: {sentiment['positive_news']} 条")
        print(f"  负面新闻: {sentiment['negative_news']} 条")
        print(f"  中性新闻: {sentiment['neutral_news']} 条")

        print(f"\n【交易建议】")
        position_adj = self.get_position_adjustment()
        print(f"  仓位调整: {position_adj:.1%}")

        strategy = self.get_trading_strategy()
        print(f"  推荐策略: {strategy}")

        should_trade = self.should_trade_today()
        print(f"  是否交易: {'是' if should_trade else '否(建议观望)'}")

        # 生成详细报告
        self.analyzer.generate_report(news_list)

        print("\n" + "=" * 80)


def example_usage():
    """使用示例"""
    integration = NewsIntegration()

    # 示例1: 生成每日报告
    print("示例1: 生成每日新闻情绪报告")
    integration.generate_daily_report()

    # 示例2: 在交易策略中使用
    print("\n\n示例2: 在交易策略中使用新闻情绪")
    print("=" * 80)

    sentiment = integration.get_market_sentiment()
    position_adj = integration.get_position_adjustment()
    strategy = integration.get_trading_strategy()

    print(f"当前市场情绪得分: {sentiment['overall_score']}")
    print(f"建议仓位调整系数: {position_adj}")
    print(f"推荐交易策略: {strategy}")

    # 模拟交易决策
    base_position = 100000  # 基础仓位10万
    adjusted_position = base_position * position_adj

    print(f"\n交易决策:")
    print(f"  基础仓位: {base_position:,.0f} 元")
    print(f"  调整后仓位: {adjusted_position:,.0f} 元")
    print(f"  调整幅度: {(position_adj - 1) * 100:+.1f}%")


if __name__ == '__main__':
    example_usage()
