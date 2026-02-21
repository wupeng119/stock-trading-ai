"""
改进版财经新闻爬虫
使用更稳定的数据源和API
"""

import requests
from bs4 import BeautifulSoup
import json
import time
from datetime import datetime
import os
import logging
from typing import List, Dict

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ImprovedFinanceNewsSpider:
    """改进版财经新闻爬虫"""

    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'text/html,application/json,*/*',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8'
        }
        self.news_data = []
        self.output_dir = 'data/news'
        os.makedirs(self.output_dir, exist_ok=True)

    def crawl_tencent_finance(self) -> List[Dict]:
        """爬取腾讯财经新闻"""
        logger.info("开始爬取腾讯财经...")
        news_list = []

        try:
            url = 'https://pacaio.match.qq.com/irs/rcd'
            params = {
                'cid': 'finance_news',
                'token': 'd0f13d594edfc180f5bf6b845456f3ea',
                'ext': 'top',
                'page': 0
            }

            response = requests.get(url, params=params, headers=self.headers, timeout=10)

            if response.status_code == 200:
                data = response.json()
                if 'data' in data:
                    for item in data['data'][:20]:
                        news_list.append({
                            'title': item.get('title', ''),
                            'content': item.get('abstract', ''),
                            'source': '腾讯财经',
                            'url': item.get('url', ''),
                            'publish_time': item.get('publish_time', ''),
                            'crawl_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                        })
                logger.info(f"腾讯财经爬取成功，获取 {len(news_list)} 条新闻")
        except Exception as e:
            logger.error(f"爬取腾讯财经失败: {e}")

        return news_list

    def crawl_wallstreetcn(self) -> List[Dict]:
        """爬取华尔街见闻快讯"""
        logger.info("开始爬取华尔街见闻...")
        news_list = []

        try:
            url = 'https://api-one-wscn.awtmt.com/apiv1/content/lives/latest'
            params = {
                'channel': 'global-channel',
                'client': 'pc',
                'limit': 20
            }

            response = requests.get(url, params=params, headers=self.headers, timeout=10)

            if response.status_code == 200:
                data = response.json()
                if 'data' in data and 'items' in data['data']:
                    for item in data['data']['items']:
                        news_list.append({
                            'title': item.get('title', ''),
                            'content': item.get('content_text', ''),
                            'source': '华尔街见闻',
                            'url': f"https://wallstreetcn.com/live/{item.get('id', '')}",
                            'publish_time': datetime.fromtimestamp(
                                item.get('display_time', 0)
                            ).strftime('%Y-%m-%d %H:%M:%S'),
                            'crawl_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                        })
                logger.info(f"华尔街见闻爬取成功，获取 {len(news_list)} 条新闻")
        except Exception as e:
            logger.error(f"爬取华尔街见闻失败: {e}")

        return news_list

    def crawl_jinse(self) -> List[Dict]:
        """爬取金十数据快讯"""
        logger.info("开始爬取金十数据...")
        news_list = []

        try:
            url = 'https://flash-api.jin10.com/get_flash_list'
            params = {
                'channel': '-8200',
                'vip': '1',
                'limit': 20
            }

            response = requests.get(url, params=params, headers=self.headers, timeout=10)

            if response.status_code == 200:
                data = response.json()
                if 'data' in data:
                    for item in data['data']:
                        news_list.append({
                            'title': item.get('data', {}).get('content', ''),
                            'content': '',
                            'source': '金十数据',
                            'url': f"https://www.jin10.com/detail/{item.get('id', '')}",
                            'publish_time': item.get('time', ''),
                            'crawl_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                        })
                logger.info(f"金十数据爬取成功，获取 {len(news_list)} 条新闻")
        except Exception as e:
            logger.error(f"爬取金十数据失败: {e}")

        return news_list

    def create_sample_news(self) -> List[Dict]:
        """创建示例新闻数据（用于演示）"""
        logger.info("创建示例新闻数据...")

        sample_news = [
            {
                'title': 'A股三大指数集体上涨，创业板指涨超2%',
                'content': '今日A股市场表现强劲，三大指数集体收涨，创业板指领涨，科技股表现活跃。',
                'source': '示例数据',
                'url': '',
                'publish_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'crawl_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            },
            {
                'title': '央行宣布降准0.5个百分点，释放长期资金约1万亿',
                'content': '央行决定下调金融机构存款准备金率，旨在保持流动性合理充裕，支持实体经济发展。',
                'source': '示例数据',
                'url': '',
                'publish_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'crawl_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            },
            {
                'title': '科技板块持续走强，人工智能概念股涨幅居前',
                'content': 'AI相关概念股今日表现亮眼，多只个股涨停，市场对人工智能产业前景保持乐观。',
                'source': '示例数据',
                'url': '',
                'publish_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'crawl_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            },
            {
                'title': '外资持续流入A股，北向资金净买入超50亿',
                'content': '今日北向资金净流入规模扩大，显示外资对A股市场信心增强。',
                'source': '示例数据',
                'url': '',
                'publish_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'crawl_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            },
            {
                'title': '新能源汽车销量创新高，产业链公司业绩亮眼',
                'content': '新能源汽车行业保持高速增长，相关上市公司业绩超预期，板块估值有望提升。',
                'source': '示例数据',
                'url': '',
                'publish_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'crawl_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
        ]

        logger.info(f"创建了 {len(sample_news)} 条示例新闻")
        return sample_news

    def crawl_all(self, use_sample: bool = False) -> List[Dict]:
        """爬取所有财经网站"""
        logger.info("=" * 80)
        logger.info("开始爬取财经新闻...")
        logger.info("=" * 80)

        all_news = []

        if use_sample:
            # 使用示例数据
            all_news = self.create_sample_news()
        else:
            # 尝试爬取真实数据
            all_news.extend(self.crawl_tencent_finance())
            time.sleep(1)

            all_news.extend(self.crawl_wallstreetcn())
            time.sleep(1)

            all_news.extend(self.crawl_jinse())

            # 如果没有获取到数据，使用示例数据
            if not all_news:
                logger.warning("未能获取真实数据，使用示例数据")
                all_news = self.create_sample_news()

        self.news_data = all_news
        logger.info("=" * 80)
        logger.info(f"爬取完成！共获取 {len(all_news)} 条新闻")
        logger.info("=" * 80)

        return all_news

    def save_to_json(self, filename: str = None):
        """保存为JSON文件"""
        if not filename:
            filename = f"news_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

        filepath = os.path.join(self.output_dir, filename)

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(self.news_data, f, ensure_ascii=False, indent=2)

        logger.info(f"新闻数据已保存到: {filepath}")
        return filepath

    def save_to_markdown(self, filename: str = None):
        """保存为Markdown文件"""
        if not filename:
            filename = f"news_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"

        filepath = os.path.join(self.output_dir, filename)

        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(f"# 财经新闻汇总\n\n")
            f.write(f"**爬取时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            f.write(f"**新闻总数**: {len(self.news_data)} 条\n\n")
            f.write("---\n\n")

            for i, news in enumerate(self.news_data, 1):
                f.write(f"## {i}. {news['title']}\n\n")
                f.write(f"**来源**: {news['source']}\n\n")
                f.write(f"**发布时间**: {news['publish_time']}\n\n")

                if news['content']:
                    f.write(f"**摘要**: {news['content']}\n\n")

                if news['url']:
                    f.write(f"**链接**: [{news['url']}]({news['url']})\n\n")

                f.write("---\n\n")

        logger.info(f"新闻报告已保存到: {filepath}")
        return filepath

    def get_latest_news(self, limit: int = 10) -> List[Dict]:
        """获取最新的N条新闻"""
        return self.news_data[:limit]

    def search_news(self, keyword: str) -> List[Dict]:
        """搜索包含关键词的新闻"""
        results = []
        for news in self.news_data:
            if keyword in news['title'] or keyword in news.get('content', ''):
                results.append(news)
        return results


def main():
    """主函数"""
    spider = ImprovedFinanceNewsSpider()

    # 先尝试爬取真实数据，如果失败则使用示例数据
    news_list = spider.crawl_all(use_sample=False)

    if news_list:
        spider.save_to_json()
        spider.save_to_markdown()

        print("\n" + "=" * 80)
        print("最新5条新闻:")
        print("=" * 80)
        for i, news in enumerate(spider.get_latest_news(5), 1):
            print(f"\n{i}. {news['title']}")
            print(f"   来源: {news['source']} | 时间: {news['publish_time']}")
            if news['content']:
                content = news['content'][:100]
                print(f"   摘要: {content}...")
    else:
        print("未获取到新闻数据")


if __name__ == '__main__':
    main()
