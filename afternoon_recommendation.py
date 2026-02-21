"""
午盘强势股推荐 - 每天14:30推荐强势买入股票
基于盘中表现、资金流向和技术突破
"""
from stock_selector import StockSelector
from wechat_notifier import WeChatNotifier
from datetime import datetime
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/afternoon_recommendation.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def get_strong_stocks(top_n=5):
    """获取午盘强势股票"""
    logger.info("=" * 80)
    logger.info(f"午盘强势股筛选开始 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 80)

    try:
        # 创建选股器
        selector = StockSelector(stock_pool='hs300', use_ml=False, use_multi_source=False)

        # 获取股票池
        logger.info("获取沪深300成分股...")
        selector.get_stock_pool()
        logger.info(f"股票池: {len(selector.stock_list)} 只股票")

        # 筛选强势股
        logger.info(f"开始筛选强势股，目标推荐 {top_n} 只...")
        results = []

        for i, stock in enumerate(selector.stock_list, 1):
            try:
                # 获取数据
                df = selector.fetch_stock_data(stock, days=30)

                if df is None or len(df) < 10:
                    continue

                # 获取今日数据
                today_data = df.iloc[-1]
                yesterday_data = df.iloc[-2] if len(df) > 1 else None

                # 计算强势指标
                strength_score = 0
                signals = []

                # 1. 今日涨幅（40分）
                change_pct = today_data.get('change_pct', 0)
                if change_pct > 5:
                    strength_score += 40
                    signals.append('强势上涨')
                elif change_pct > 3:
                    strength_score += 30
                    signals.append('稳步上涨')
                elif change_pct > 1:
                    strength_score += 20
                    signals.append('温和上涨')

                # 2. 成交量放大（30分）
                if yesterday_data is not None:
                    volume_ratio = today_data['volume'] / yesterday_data['volume']
                    if volume_ratio > 2:
                        strength_score += 30
                        signals.append('巨量放大')
                    elif volume_ratio > 1.5:
                        strength_score += 20
                        signals.append('放量上涨')

                # 3. 连续上涨（20分）
                if len(df) >= 3:
                    recent_changes = df['change_pct'].iloc[-3:].tolist()
                    positive_days = sum(1 for x in recent_changes if x > 0)
                    if positive_days == 3:
                        strength_score += 20
                        signals.append('三连阳')
                    elif positive_days == 2:
                        strength_score += 10
                        signals.append('连续上涨')

                # 4. 突破新高（10分）
                recent_high = df['high'].iloc[-5:].max()
                if today_data['high'] >= recent_high:
                    strength_score += 10
                    signals.append('创新高')

                # 只保留强势股（评分>=50）
                if strength_score >= 50:
                    # 获取基本信息
                    fundamental = selector.get_fundamental_data(stock)

                    results.append({
                        'code': stock,
                        'name': fundamental.get('name', stock),
                        'price': today_data['close'],
                        'change_pct': change_pct,
                        'volume_ratio': volume_ratio if yesterday_data is not None else 1.0,
                        'score': strength_score,
                        'signals': signals,
                        'industry': fundamental.get('industry', '未知'),
                        'high': today_data['high'],
                        'low': today_data['low']
                    })

                # 进度输出
                if i % 20 == 0:
                    logger.info(f"进度: {i}/{len(selector.stock_list)}, 已筛选: {len(results)} 只")

            except Exception as e:
                logger.debug(f"分析 {stock} 失败: {e}")
                continue

        # 排序并返回TOP N
        results.sort(key=lambda x: x['score'], reverse=True)
        top_stocks = results[:top_n]

        logger.info(f"筛选完成，共找到 {len(results)} 只强势股，推荐TOP {len(top_stocks)} 只")

        return top_stocks

    except Exception as e:
        logger.error(f"午盘强势股筛选失败: {e}")
        return []

def send_afternoon_push(stocks):
    """发送午盘强势股推荐到微信"""
    if not stocks:
        logger.warning("没有强势股票，跳过推送")
        return False

    # 构造推送消息
    title = f"午盘强势股 ({datetime.now().strftime('%m月%d日 %H:%M')})"

    message = f"""
## 🔥 午盘强势买入推荐

**筛选时间**: {datetime.now().strftime('%H:%M')}
**推荐数量**: {len(stocks)} 只

"""

    for i, stock in enumerate(stocks, 1):
        stars = '🔥' * (stock['score'] // 25)
        signals_text = '、'.join(stock['signals'][:3]) if stock['signals'] else '强势'

        message += f"""
### {i}. {stock['name']} ({stock['code']}) {stars}
**现价**: ¥{stock['price']:.2f} (**{stock['change_pct']:+.2f}%**)
**强度**: {stock['score']}/100
**信号**: {signals_text}
**量比**: {stock['volume_ratio']:.2f}倍
**行业**: {stock['industry']}
**今日区间**: ¥{stock['low']:.2f} - ¥{stock['high']:.2f}

"""

    # 提取代码列表
    codes = [s['code'] for s in stocks]
    codes_str = ', '.join(codes)

    message += f"""
---

## 📋 快速代码列表

`{codes_str}`

---

## 💡 午盘操作建议

### 买入时机
- **14:30-14:45**: 观察强势股是否继续上攻
- **14:45-15:00**: 如果回调不破支撑，可考虑买入
- **避免**: 尾盘最后5分钟追高

### 仓位策略
- 单只股票 **5-10%** 仓位
- 午盘总建仓不超过 **20%**
- 快进快出，不恋战

### 止损止盈
- **止损**: 跌破今日最低价或 **-3%**
- **止盈**: 获利 **5-8%** 考虑减仓
- **尾盘**: 如果盈利，可持股过夜；如果亏损，考虑止损

### 风险提示
⚠️ 强势股波动大，风险高
⚠️ 严格执行止损，控制风险
⚠️ 不要追涨杀跌，保持冷静

---

**交易提醒**:
- 距离收盘还有 **30分钟**
- 建议快速决策，谨慎操作
- 关注大盘走势和个股分时图

*量化交易系统 - 午盘强势股*
*生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""

    # 发送微信推送
    wechat = WeChatNotifier()
    if wechat.is_enabled():
        success = wechat.send(title, message, level='WARNING')  # 使用WARNING级别突出显示
        if success:
            logger.info("午盘强势股已推送到微信")
            return True
        else:
            logger.error("微信推送失败")
            return False
    else:
        logger.warning("微信推送未配置")
        return False

if __name__ == '__main__':
    try:
        # 获取强势股
        stocks = get_strong_stocks(top_n=5)

        # 推送到微信
        if stocks:
            send_afternoon_push(stocks)

            # 保存到文件
            import json
            output = {
                'date': datetime.now().strftime('%Y-%m-%d'),
                'time': datetime.now().strftime('%H:%M:%S'),
                'type': 'afternoon_strong',
                'stocks': stocks
            }
            with open('data/afternoon_recommendations.json', 'w', encoding='utf-8') as f:
                json.dump(output, f, ensure_ascii=False, indent=2)

            logger.info("午盘强势股推荐完成")
        else:
            logger.warning("未找到符合条件的强势股票")

    except Exception as e:
        logger.error(f"午盘推荐异常: {e}", exc_info=True)
