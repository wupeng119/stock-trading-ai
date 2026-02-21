"""
早盘推荐 - 每天9:25推荐10只股票
基于技术分析、基本面和市场情绪综合评分
"""
from stock_selector import StockSelector
from wechat_notifier import WeChatNotifier
from datetime import datetime
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/morning_recommendation.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def get_morning_recommendations(top_n=10):
    """获取早盘推荐股票"""
    logger.info("=" * 80)
    logger.info(f"早盘选股开始 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 80)

    try:
        # 创建选股器（不使用ML，提高速度）
        selector = StockSelector(stock_pool='hs300', use_ml=False, use_multi_source=False)

        # 获取股票池
        logger.info("获取沪深300成分股...")
        selector.get_stock_pool()
        logger.info(f"股票池: {len(selector.stock_list)} 只股票")

        # 选股分析
        logger.info(f"开始分析，目标推荐 {top_n} 只股票...")
        results = []

        for i, stock in enumerate(selector.stock_list, 1):
            try:
                # 获取数据
                df = selector.fetch_stock_data(stock, days=60)

                if df is None or len(df) < 20:
                    continue

                # 计算技术指标
                tech_indicators = selector.calculate_technical_indicators(df)

                # 获取基本面数据
                fundamental = selector.get_fundamental_data(stock)

                # 计算技术分数（60分）- 降低要求
                tech_score = 0
                signals = []

                if tech_indicators.get('ma_trend') == 'up':
                    tech_score += 20
                    signals.append('均线多头')
                elif tech_indicators.get('ma_trend') == 'neutral':
                    tech_score += 10  # 中性也给分

                if tech_indicators.get('macd_signal') == 'golden_cross':
                    tech_score += 20
                    signals.append('MACD金叉')
                elif tech_indicators.get('macd_signal') == 'bullish':
                    tech_score += 10  # 多头也给分

                if tech_indicators.get('kdj_signal') == 'buy':
                    tech_score += 10
                    signals.append('KDJ买入')
                elif tech_indicators.get('kdj_signal') == 'neutral':
                    tech_score += 5  # 中性也给分

                if tech_indicators.get('rsi', 50) < 80:  # 从70放宽到80
                    tech_score += 10
                    signals.append('RSI健康')

                # 计算基本面分数（20分）- 放宽条件
                fundamental_score = 0
                pe = fundamental.get('pe', 0)
                pb = fundamental.get('pb', 0)
                if 0 < pe < 50:  # 从30放宽到50
                    fundamental_score += 10
                elif 0 < pe < 100:  # 更宽松的条件
                    fundamental_score += 5
                if 0 < pb < 8:  # 从5放宽到8
                    fundamental_score += 10
                elif 0 < pb < 15:  # 更宽松的条件
                    fundamental_score += 5

                # 成交量分数（20分）- 放宽条件
                volume_score = 0
                if tech_indicators.get('volume_surge', False):
                    volume_score += 20
                    signals.append('放量')
                elif tech_indicators.get('volume_ratio', 1.0) > 0.8:  # 成交量不太低也给分
                    volume_score += 10
                    signals.append('成交活跃')

                # 总分
                total_score = tech_score + fundamental_score + volume_score

                # 降低筛选阈值：从40分降到25分
                if total_score >= 25:
                    latest_price = df['close'].iloc[-1]
                    change_pct = df['change_pct'].iloc[-1] if 'change_pct' in df.columns else 0

                    results.append({
                        'code': stock,
                        'name': fundamental.get('name', stock),
                        'price': latest_price,
                        'change_pct': change_pct,
                        'score': total_score,
                        'tech_score': tech_score,
                        'fundamental_score': fundamental_score,
                        'volume_score': volume_score,
                        'signals': signals,
                        'industry': fundamental.get('industry', '未知')
                    })

                # 每分析10只股票输出一次进度
                if i % 10 == 0:
                    logger.info(f"进度: {i}/{len(selector.stock_list)}, 已筛选: {len(results)} 只")

            except Exception as e:
                logger.debug(f"分析 {stock} 失败: {e}")
                continue

        # 排序并返回TOP N
        results.sort(key=lambda x: x['score'], reverse=True)
        top_stocks = results[:top_n]

        logger.info(f"选股完成，共筛选出 {len(results)} 只，推荐TOP {len(top_stocks)} 只")

        return top_stocks

    except Exception as e:
        logger.error(f"早盘选股失败: {e}")
        return []

def send_morning_push(stocks):
    """发送早盘推荐到微信"""
    if not stocks:
        logger.warning("没有推荐股票，跳过推送")
        return False

    # 构造推送消息
    title = f"早盘推荐 ({datetime.now().strftime('%m月%d日 %H:%M')})"

    message = f"""
## 📈 今日早盘推荐 TOP {len(stocks)}

"""

    for i, stock in enumerate(stocks, 1):
        stars = '⭐' * (stock['score'] // 20)
        signals_text = '、'.join(stock['signals'][:3]) if stock['signals'] else '观察'

        message += f"""
### {i}. {stock['name']} ({stock['code']})
**评分**: {stock['score']}/100 {stars}
**现价**: ¥{stock['price']:.2f} ({stock['change_pct']:+.2f}%)
**信号**: {signals_text}
**行业**: {stock['industry']}

"""

    # 提取代码列表
    codes = [s['code'] for s in stocks]
    codes_str = ', '.join(codes)

    message += f"""
---

## 📋 快速代码列表

`{codes_str}`

---

## 💡 操作建议

### 开盘策略
- **9:30-10:00**: 观察开盘走势，不急于追高
- **10:00-10:30**: 如有回调，可分批建仓
- **优先考虑**: 评分80分以上的股票

### 仓位管理
- 单只股票不超过 **15%**
- 今日建仓不超过总资产的 **30%**
- 保留现金应对午盘机会

### 风险提示
- 设置止损线 **-5%**
- 关注大盘走势
- 避免追涨杀跌

---

**市场提醒**: 开盘前15分钟波动较大，建议观察后再操作

*量化交易系统 - 早盘推荐*
*生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""

    # 发送微信推送
    wechat = WeChatNotifier()
    if wechat.is_enabled():
        success = wechat.send(title, message, level='INFO')
        if success:
            logger.info("早盘推荐已推送到微信")
            return True
        else:
            logger.error("微信推送失败")
            return False
    else:
        logger.warning("微信推送未配置")
        return False

if __name__ == '__main__':
    try:
        # 获取推荐
        stocks = get_morning_recommendations(top_n=10)

        # 推送到微信
        if stocks:
            send_morning_push(stocks)

            # 保存到文件
            import json
            output = {
                'date': datetime.now().strftime('%Y-%m-%d'),
                'time': datetime.now().strftime('%H:%M:%S'),
                'type': 'morning',
                'stocks': stocks
            }
            with open('data/morning_recommendations.json', 'w', encoding='utf-8') as f:
                json.dump(output, f, ensure_ascii=False, indent=2)

            logger.info("早盘推荐完成")
        else:
            logger.warning("未找到符合条件的推荐股票")

    except Exception as e:
        logger.error(f"早盘推荐异常: {e}", exc_info=True)
