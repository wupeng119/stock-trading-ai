"""
财经新闻爬虫
支持爬取多个财经网站的新闻资讯
"""

import requests
from bs4 import BeautifulSoup
import json
import time
from datetime import datetime
import os
import logging
from typing import List, Dict
import re

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class FinanceNewsSpider:
    """财经新闻爬虫"""

    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
        self.news_data = []
        self.output_dir = 'data/news'
        os.makedirs(self.output_dir, exist_ok=True)

    def crawl_eastmoney(self) -> List[Dict]:
        """爬取东方财富网新闻"""
        logger.info("开始爬取东方财富网...")
        news_list = []

        try:
            # 东方财富网要闻API
            url = 'https://np-anotice-stock.eastmoney.com/api/content/ann'
            params = {
                'page_size': 20,
                'page_index': 1,
                'ann_type': 'A',
                'client_source': 'web'
            }

            response = requests.get(url, params=params, headers=self.headers, timeout=10)

            if response.status_code == 200:
                data = response.json()
                if 'data' in data and 'list' in data['data']:
                    for item in data['data']['list']:
                        news_list.append({
                            'title': item.get('title', ''),
                            'content': item.get('content', ''),
                            'source': '东方财富网',
                            'url': item.get('url', ''),
                            'publish_time': item.get('notice_date', ''),
                            'crawl_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                        })
                logger.info(f"东方财富网爬取成功，获取 {len(news_list)} 条新闻")
        except Exception as e:
            logger.error(f"爬取东方财富网失败: {e}")

        return news_list

    def crawl_sina_finance(self) -> List[Dict]:
        """爬取新浪财经新闻"""
        logger.info("开始爬取新浪财经...")
        news_list = []

        try:
            url = 'https://finance.sina.com.cn/roll/index.d.html'
            response = requests.get(url, headers=self.headers, timeout=10)
            response.encoding = 'gb2312'

            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                news_items = soup.select('.list_009 li')[:20]

                for item in news_items:
                    link = item.find('a')
                    time_span = item.find('span')

                    if link and time_span:
                        news_list.append({
                            'title': link.text.strip(),
                            'content': '',
                            'source': '新浪财经',
                            'url': link.get('href', ''),
                            'publish_time': time_span.text.strip(),
                            'crawl_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                        })

                logger.info(f"新浪财经爬取成功，获取 {len(news_list)} 条新闻")
        except Exception as e:
            logger.error(f"爬取新浪财经失败: {e}")

        return news_list

    def crawl_163_finance(self) -> List[Dict]:
        """爬取网易财经新闻"""
        logger.info("开始爬取网易财经...")
        news_list = []

        try:
            url = 'https://money.163.com/special/002557S6/newsdata_idx_index.js'
            response = requests.get(url, headers=self.headers, timeout=10)

            if response.status_code == 200:
                # 提取JSON数据
                content = response.text
                match = re.search(r'data_callback\((.*?)\);', content, re.DOTALL)

                if match:
                    data = json.loads(match.group(1))
                    for item in data[:20]:
                        news_list.append({
                            'title': item.get('title', ''),
                            'content': item.get('digest', ''),
                            'source': '网易财经',
                            'url': item.get('docurl', ''),
                            'publish_time': item.get('ptime', ''),
                            'crawl_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                        })

                logger.info(f"网易财经爬取成功，获取 {len(news_list)} 条新闻")
        except Exception as e:
            logger.error(f"爬取网易财经失败: {e}")

        return news_list

    def crawl_all(self) -> List[Dict]:
        """爬取所有财经网站"""
        logger.info("=" * 80)
        logger.info("开始爬取财经新闻...")
        logger.info("=" * 80)

        all_news = []

        # 爬取各个网站
        all_news.extend(self.crawl_eastmoney())
        time.sleep(1)  # 避免请求过快

        all_news.extend(self.crawl_sina_finance())
        time.sleep(1)

        all_news.extend(self.crawl_163_finance())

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
    # 创建爬虫实例
    spider = FinanceNewsSpider()

    # 爬取新闻
    news_list = spider.crawl_all()

    # 保存数据
    if news_list:
        spider.save_to_json()
        spider.save_to_markdown()

        # 显示最新5条新闻
        print("\n" + "=" * 80)
        print("最新5条新闻:")
        print("=" * 80)
        for i, news in enumerate(spider.get_latest_news(5), 1):
            print(f"\n{i}. {news['title']}")
            print(f"   来源: {news['source']} | 时间: {news['publish_time']}")
            if news['content']:
                print(f"   摘要: {news['content'][:100]}...")
    else:
        print("未获取到新闻数据")


if __name__ == '__main__':
    main()
