# 财经新闻爬虫使用指南

## 功能介绍

新增了财经新闻爬虫和情绪分析功能，可以：
- 自动爬取主流财经网站的新闻资讯
- 分析新闻情绪倾向（正面/负面/中性）
- 生成市场情绪报告
- 辅助交易决策

## 支持的数据源

1. **东方财富网** - 实时财经要闻
2. **新浪财经** - 财经新闻滚动
3. **网易财经** - 财经资讯

## 快速开始

### 1. 安装依赖

```bash
pip install beautifulsoup4 lxml
```

### 2. 爬取新闻

```bash
python news_spider.py
```

**输出**：
- `data/news/news_YYYYMMDD_HHMMSS.json` - JSON格式新闻数据
- `data/news/news_YYYYMMDD_HHMMSS.md` - Markdown格式新闻报告

### 3. 分析情绪

```bash
python news_analyzer.py
```

**输出**：
- `data/news/sentiment_report_YYYYMMDD_HHMMSS.md` - 情绪分析报告

## 使用示例

### 示例1: 爬取并分析新闻

```python
from news_spider import FinanceNewsSpider
from news_analyzer import NewsAnalyzer

# 爬取新闻
spider = FinanceNewsSpider()
news_list = spider.crawl_all()
spider.save_to_json()

# 分析情绪
analyzer = NewsAnalyzer()
report_file, sentiment = analyzer.generate_report(news_list)

print(f"市场情绪: {sentiment['overall_sentiment']}")
print(f"情绪得分: {sentiment['overall_score']}")
```

### 示例2: 搜索特定关键词

```python
from news_spider import FinanceNewsSpider

spider = FinanceNewsSpider()
spider.crawl_all()

# 搜索包含"A股"的新闻
results = spider.search_news("A股")
print(f"找到 {len(results)} 条相关新闻")
```

### 示例3: 获取最新新闻

```python
from news_spider import FinanceNewsSpider

spider = FinanceNewsSpider()
spider.crawl_all()

# 获取最新10条新闻
latest = spider.get_latest_news(10)
for news in latest:
    print(f"{news['title']} - {news['source']}")
```

## 情绪分析说明

### 情绪得分

- **得分范围**: -1.0 到 1.0
- **正面**: 得分 > 0.2
- **中性**: -0.2 ≤ 得分 ≤ 0.2
- **负面**: 得分 < -0.2

### 关键词库

**正面关键词**：上涨、增长、利好、突破、创新高、盈利等

**负面关键词**：下跌、下降、利空、暴跌、创新低、亏损等

### 交易建议

根据整体市场情绪提供参考建议：

- **正面情绪**: 可考虑适度增加仓位
- **负面情绪**: 建议谨慎操作，控制仓位
- **中性情绪**: 保持现有策略

## 定时任务

### Windows计划任务

每天早上8点自动爬取新闻：

```bash
schtasks /Create /TN "FinanceNewsCrawler" /TR "python C:\Users\55155\quant_trading_pdf\news_spider.py" /SC DAILY /ST 08:00 /F
```

每天早上8:05分析情绪：

```bash
schtasks /Create /TN "NewsAnalyzer" /TR "python C:\Users\55155\quant_trading_pdf\news_analyzer.py" /SC DAILY /ST 08:05 /F
```

## 集成到交易系统

### 在策略中使用新闻情绪

```python
import json
import os
from datetime import datetime

def get_market_sentiment():
    """获取最新的市场情绪"""
    news_dir = 'data/news'

    # 查找最新的情绪报告
    json_files = [f for f in os.listdir(news_dir)
                  if f.startswith('sentiment_') and f.endswith('.json')]

    if json_files:
        latest_file = sorted(json_files)[-1]
        with open(os.path.join(news_dir, latest_file), 'r') as f:
            sentiment = json.load(f)
        return sentiment['overall_score']

    return 0  # 默认中性

# 在交易策略中使用
sentiment_score = get_market_sentiment()

if sentiment_score > 0.3:
    # 市场情绪乐观，可以适当激进
    position_size = 1.2
elif sentiment_score < -0.3:
    # 市场情绪悲观，降低仓位
    position_size = 0.8
else:
    # 中性情绪，正常仓位
    position_size = 1.0
```

## 高级功能

### 自定义关键词

```python
from news_analyzer import NewsAnalyzer

analyzer = NewsAnalyzer()

# 添加自定义正面关键词
analyzer.positive_keywords.extend(['牛市', '反弹', '回升'])

# 添加自定义负面关键词
analyzer.negative_keywords.extend(['熊市', '调整', '回调'])
```

### 过滤特定来源

```python
from news_spider import FinanceNewsSpider

spider = FinanceNewsSpider()

# 只爬取东方财富网
news_list = spider.crawl_eastmoney()

# 只爬取新浪财经
news_list = spider.crawl_sina_finance()
```

## 注意事项

1. **爬虫频率**: 建议每次爬取间隔至少1秒，避免被封IP
2. **数据存储**: 新闻数据会保存在 `data/news/` 目录
3. **网络问题**: 如果爬取失败，会自动跳过该网站继续爬取其他网站
4. **编码问题**: 已处理中文编码，无需担心乱码

## 故障排查

### 问题1: 爬取失败

**原因**: 网络连接问题或网站结构变化

**解决**:
```bash
# 检查网络连接
ping finance.sina.com.cn

# 查看详细错误日志
python news_spider.py
```

### 问题2: 没有生成报告

**原因**: 未找到新闻数据文件

**解决**:
```bash
# 先运行爬虫
python news_spider.py

# 再运行分析
python news_analyzer.py
```

### 问题3: 缺少依赖库

**解决**:
```bash
pip install beautifulsoup4 lxml requests
```

## 未来扩展

可以考虑添加：
- 更多财经网站数据源
- 深度学习情绪分析模型
- 实时新闻推送
- 新闻与股价关联分析
- 舆情监控预警

## 相关文件

- `news_spider.py` - 新闻爬虫主程序
- `news_analyzer.py` - 情绪分析程序
- `data/news/` - 新闻数据存储目录

---

**创建时间**: 2026-02-13
**版本**: 1.0
