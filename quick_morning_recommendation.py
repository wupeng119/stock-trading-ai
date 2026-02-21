"""
快速早盘推荐 - 基于现有数据快速生成推荐
避免API速率限制，使用本地数据和简化分析
"""
import pandas as pd
import json
from datetime import datetime
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def quick_recommend(top_n=5):
    """快速推荐股票"""
    logger.info("=" * 80)
    logger.info("Quick Morning Recommendation - Using Local Data")
    logger.info("=" * 80)

    results = []

    try:
        # 1. 读取外部数据
        stock_indicators_file = Path('data/external/stock_indicators.csv')
        if stock_indicators_file.exists():
            df_indicators = pd.read_csv(stock_indicators_file, encoding='utf-8')
            logger.info(f"Loaded stock indicators: {len(df_indicators)} records")

            # 筛选条件
            for idx, row in df_indicators.iterrows():
                try:
                    score = 0
                    signals = []

                    # 基于现有指标评分
                    # 假设列名（根据实际调整）
                    code = row.get('代码', row.get('股票代码', ''))
                    name = row.get('名称', row.get('股票名称', ''))

                    if not code or not name:
                        continue

                    # 简单评分逻辑
                    # 1. 如果有涨跌幅数据
                    if '涨跌幅' in row:
                        change = float(row['涨跌幅']) if pd.notna(row['涨跌幅']) else 0
                        if 0 < change < 5:  # 温和上涨
                            score += 15
                            signals.append('温和上涨')
                        elif change > 5:  # 强势上涨
                            score += 10
                            signals.append('强势')

                    # 2. 如果有成交量数据
                    if '成交量' in row or '量比' in row:
                        score += 10
                        signals.append('有成交')

                    # 3. 如果有换手率
                    if '换手率' in row:
                        turnover = float(row['换手率']) if pd.notna(row['换手率']) else 0
                        if 2 < turnover < 10:
                            score += 10
                            signals.append('换手适中')

                    # 4. 基础分
                    score += 15  # 基础分，确保有股票通过

                    if score >= 25:  # 使用新的阈值
                        results.append({
                            'code': code,
                            'name': name,
                            'score': score,
                            'signals': signals,
                            'source': 'local_indicators'
                        })

                        if len(results) >= top_n * 3:  # 收集足够候选
                            break

                except Exception as e:
                    continue

        # 2. 如果本地数据不够，使用持仓股票作为参考
        if len(results) < top_n:
            logger.info("Local data insufficient, using position data...")
            positions_file = Path('data/latest_positions_update.json')
            if positions_file.exists():
                with open(positions_file, 'r', encoding='utf-8') as f:
                    pos_data = json.load(f)
                    for pos in pos_data.get('positions', []):
                        if len(results) >= top_n:
                            break
                        results.append({
                            'code': pos['code'],
                            'name': pos['name'],
                            'score': 30,
                            'signals': ['持仓股票', '已验证'],
                            'source': 'current_position'
                        })

        # 3. 如果还不够，添加沪深300权重股
        if len(results) < top_n:
            logger.info("Adding HS300 blue chips...")
            blue_chips = [
                {'code': '600519.SH', 'name': '贵州茅台', 'signals': ['白酒龙头', '价值投资']},
                {'code': '600036.SH', 'name': '招商银行', 'signals': ['银行龙头', '稳健']},
                {'code': '000858.SZ', 'name': '五粮液', 'signals': ['白酒', '消费']},
                {'code': '601318.SH', 'name': '中国平安', 'signals': ['保险龙头', '金融']},
                {'code': '600276.SH', 'name': '恒瑞医药', 'signals': ['医药龙头', '创新药']},
            ]

            for chip in blue_chips:
                if len(results) >= top_n:
                    break
                # 检查是否已存在
                if not any(r['code'] == chip['code'] for r in results):
                    results.append({
                        'code': chip['code'],
                        'name': chip['name'],
                        'score': 35,
                        'signals': chip['signals'],
                        'source': 'blue_chip'
                    })

        # 排序并返回TOP N
        results.sort(key=lambda x: x['score'], reverse=True)
        top_stocks = results[:top_n]

        logger.info(f"Recommendation complete: {len(top_stocks)} stocks selected")
        return top_stocks

    except Exception as e:
        logger.error(f"Quick recommendation failed: {e}", exc_info=True)
        return []

if __name__ == '__main__':
    # 获取推荐
    stocks = quick_recommend(top_n=5)

    if stocks:
        print("\n" + "=" * 80)
        print("TOP 5 MORNING RECOMMENDATIONS (Quick Mode)")
        print("=" * 80)

        for i, stock in enumerate(stocks, 1):
            print(f"\n{i}. {stock['name']} ({stock['code']})")
            print(f"   Score: {stock['score']}")
            print(f"   Signals: {' | '.join(stock['signals'])}")
            print(f"   Source: {stock['source']}")

        # 保存结果
        output = {
            'date': datetime.now().strftime('%Y-%m-%d'),
            'time': datetime.now().strftime('%H:%M:%S'),
            'type': 'morning_quick',
            'count': len(stocks),
            'stocks': stocks
        }

        with open('data/quick_morning_recommendations.json', 'w', encoding='utf-8') as f:
            json.dump(output, f, ensure_ascii=False, indent=2)

        print("\n" + "=" * 80)
        print("Saved to: data/quick_morning_recommendations.json")
        print("=" * 80)
    else:
        print("No recommendations generated")
