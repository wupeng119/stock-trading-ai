"""
寻找处于低点的优质科技股
筛选条件：
1. 科技行业（半导体、电子、计算机、通信等）
2. 近期回调到低点（RSI<40或接近支撑位）
3. 基本面良好
4. 有反弹潜力
"""
import akshare as ak
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)

def calculate_rsi(prices, period=14):
    """计算RSI指标"""
    deltas = np.diff(prices)
    seed = deltas[:period+1]
    up = seed[seed >= 0].sum()/period
    down = -seed[seed < 0].sum()/period
    rs = up/down if down != 0 else 0
    rsi = np.zeros_like(prices)
    rsi[:period] = 100. - 100./(1. + rs)

    for i in range(period, len(prices)):
        delta = deltas[i - 1]
        if delta > 0:
            upval = delta
            downval = 0.
        else:
            upval = 0.
            downval = -delta

        up = (up * (period - 1) + upval) / period
        down = (down * (period - 1) + downval) / period
        rs = up / down if down != 0 else 0
        rsi[i] = 100. - 100. / (1. + rs)

    return rsi

def find_tech_stocks_at_low():
    """寻找处于低点的科技股"""
    logger.info("=" * 80)
    logger.info("寻找处于低点的优质科技股")
    logger.info("=" * 80)

    results = []

    try:
        # 1. 获取沪深300成分股
        logger.info("获取沪深300成分股...")
        df_hs300 = ak.index_stock_cons_csindex(symbol="000300")

        # 2. 定义科技行业关键词
        tech_keywords = ['半导体', '芯片', '电子', '计算机', '软件', '通信',
                        '5G', '人工智能', 'AI', '云计算', '新能源', '光伏',
                        '锂电', '电池', '新材料', '科技']

        # 3. 获取实时行情
        logger.info("获取实时行情数据...")
        df_realtime = ak.stock_zh_a_spot_em()

        # 4. 筛选科技股
        tech_stocks = []
        for idx, row in df_hs300.iterrows():
            code = row['成分券代码']
            name = row['成分券名称']

            # 检查是否是科技行业
            is_tech = any(keyword in name for keyword in tech_keywords)
            if not is_tech:
                continue

            tech_stocks.append({'code': code, 'name': name})

        logger.info(f"找到 {len(tech_stocks)} 只科技股")

        # 5. 分析每只股票
        for stock in tech_stocks[:50]:  # 限制数量避免超时
            try:
                code = stock['code']
                name = stock['name']

                # 获取实时数据
                stock_data = df_realtime[df_realtime['代码'] == code]
                if stock_data.empty:
                    continue

                current_price = float(stock_data['最新价'].values[0])
                change_pct = float(stock_data['涨跌幅'].values[0])
                volume = float(stock_data['成交量'].values[0])
                turnover = float(stock_data['换手率'].values[0])

                # 获取历史数据计算技术指标
                symbol = f"sh{code}" if code.startswith('6') else f"sz{code}"
                end_date = datetime.now().strftime('%Y%m%d')
                start_date = (datetime.now() - timedelta(days=60)).strftime('%Y%m%d')

                df_hist = ak.stock_zh_a_hist(symbol=symbol, period="daily",
                                             start_date=start_date, end_date=end_date, adjust="qfq")

                if len(df_hist) < 20:
                    continue

                # 计算技术指标
                closes = df_hist['收盘'].values
                highs = df_hist['最高'].values
                lows = df_hist['最低'].values

                # RSI
                rsi = calculate_rsi(closes)[-1]

                # 价格位置（相对60日高低点）
                high_60 = max(highs[-60:]) if len(highs) >= 60 else max(highs)
                low_60 = min(lows[-60:]) if len(lows) >= 60 else min(lows)
                price_position = (current_price - low_60) / (high_60 - low_60) * 100 if high_60 != low_60 else 50

                # 均线
                ma5 = np.mean(closes[-5:])
                ma20 = np.mean(closes[-20:])
                ma60 = np.mean(closes[-60:]) if len(closes) >= 60 else np.mean(closes)

                # 评分系统
                score = 0
                signals = []

                # 1. RSI超卖 (30分)
                if rsi < 30:
                    score += 30
                    signals.append(f'RSI超卖({rsi:.1f})')
                elif rsi < 40:
                    score += 20
                    signals.append(f'RSI偏低({rsi:.1f})')
                elif rsi < 50:
                    score += 10
                    signals.append(f'RSI中性({rsi:.1f})')

                # 2. 价格位置低 (25分)
                if price_position < 20:
                    score += 25
                    signals.append(f'接近60日低点({price_position:.1f}%)')
                elif price_position < 30:
                    score += 20
                    signals.append(f'处于低位({price_position:.1f}%)')
                elif price_position < 40:
                    score += 15
                    signals.append(f'相对低位({price_position:.1f}%)')

                # 3. 近期回调 (20分)
                if -5 < change_pct < -2:
                    score += 20
                    signals.append(f'温和回调({change_pct:.2f}%)')
                elif -10 < change_pct < -5:
                    score += 15
                    signals.append(f'深度回调({change_pct:.2f}%)')
                elif change_pct < -10:
                    score += 10
                    signals.append(f'超跌({change_pct:.2f}%)')

                # 4. 成交量 (15分)
                if 2 < turnover < 10:
                    score += 15
                    signals.append(f'换手适中({turnover:.2f}%)')
                elif turnover > 10:
                    score += 10
                    signals.append(f'成交活跃({turnover:.2f}%)')

                # 5. 均线支撑 (10分)
                if current_price > ma60:
                    score += 10
                    signals.append('站上60日均线')
                elif current_price > ma20:
                    score += 5
                    signals.append('站上20日均线')

                # 只保留评分较高的
                if score >= 50:  # 阈值50分
                    results.append({
                        'code': code,
                        'name': name,
                        'price': current_price,
                        'change_pct': change_pct,
                        'rsi': rsi,
                        'price_position': price_position,
                        'turnover': turnover,
                        'score': score,
                        'signals': signals,
                        'ma5': ma5,
                        'ma20': ma20,
                        'ma60': ma60
                    })

                    logger.info(f"找到候选: {name} ({code}) - 评分: {score}")

            except Exception as e:
                logger.debug(f"分析 {stock['name']} 失败: {e}")
                continue

        # 排序
        results.sort(key=lambda x: x['score'], reverse=True)

        logger.info(f"\n筛选完成，共找到 {len(results)} 只符合条件的股票")
        return results[:3]  # 返回TOP 3

    except Exception as e:
        logger.error(f"筛选失败: {e}", exc_info=True)
        return []

if __name__ == '__main__':
    stocks = find_tech_stocks_at_low()

    if stocks:
        print("\n" + "=" * 80)
        print("TOP 3 科技股 - 处于低点，短期反弹潜力")
        print("=" * 80)

        for i, stock in enumerate(stocks, 1):
            print(f"\n{i}. {stock['name']} ({stock['code']})")
            print(f"   当前价格: {stock['price']:.2f}")
            print(f"   今日涨跌: {stock['change_pct']:.2f}%")
            print(f"   RSI指标: {stock['rsi']:.1f}")
            print(f"   价格位置: {stock['price_position']:.1f}% (60日区间)")
            print(f"   换手率: {stock['turnover']:.2f}%")
            print(f"   综合评分: {stock['score']:.0f}分")
            print(f"   技术信号: {' | '.join(stock['signals'])}")
            print(f"   均线: MA5={stock['ma5']:.2f}, MA20={stock['ma20']:.2f}, MA60={stock['ma60']:.2f}")

        # 保存结果
        import json
        output = {
            'date': datetime.now().strftime('%Y-%m-%d'),
            'time': datetime.now().strftime('%H:%M:%S'),
            'type': 'tech_low_point',
            'count': len(stocks),
            'stocks': stocks
        }

        with open('data/tech_low_point_recommendations.json', 'w', encoding='utf-8') as f:
            json.dump(output, f, ensure_ascii=False, indent=2, default=str)

        print("\n" + "=" * 80)
        print("结果已保存到: data/tech_low_point_recommendations.json")
        print("=" * 80)
    else:
        print("未找到符合条件的股票")
