"""
快速演示 - 早盘推荐（使用Tushare）
只分析前10只股票作为演示
"""

from stock_selector import StockSelector
from position_manager import PositionManager
import logging
from datetime import datetime

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

print("=" * 60)
print(f"早盘选股推荐 ({datetime.now().strftime('%Y-%m-%d %H:%M')})")
print("=" * 60)

# 创建选股器（不使用ML，避免训练问题）
print("\n[1/4] 初始化选股器...")
selector = StockSelector(stock_pool='hs300', use_ml=False, use_multi_source=False)

# 获取股票池
print("\n[2/4] 获取股票池...")
selector.get_stock_pool()
print(f"股票池: {len(selector.stock_list)} 只股票")

# 只分析前10只作为演示
demo_stocks = selector.stock_list[:10]
print(f"演示模式: 分析前 {len(demo_stocks)} 只股票")

# 选股
print("\n[3/4] 开始选股分析...")
results = []

for i, stock in enumerate(demo_stocks, 1):
    print(f"  [{i}/{len(demo_stocks)}] 分析 {stock}...")

    try:
        # 获取数据
        df = selector.fetch_stock_data(stock, days=60)

        if df is None or len(df) < 20:
            print(f"    跳过（数据不足）")
            continue

        # 计算技术指标
        tech_indicators = selector.calculate_technical_indicators(df)

        # 获取基本面数据
        fundamental = selector.get_fundamental_data(stock)

        # 计算技术分数（50分）
        tech_score = 0
        if tech_indicators.get('ma_trend') == 'up':
            tech_score += 15
        if tech_indicators.get('macd_signal') == 'golden_cross':
            tech_score += 15
        if tech_indicators.get('kdj_signal') == 'buy':
            tech_score += 10
        if tech_indicators.get('rsi', 50) < 70:
            tech_score += 10

        # 计算基本面分数（20分）
        fundamental_score = 0
        pe = fundamental.get('pe', 0)
        pb = fundamental.get('pb', 0)
        if 0 < pe < 30:
            fundamental_score += 10
        if 0 < pb < 5:
            fundamental_score += 10

        # 总分
        total_score = tech_score + fundamental_score

        # 获取最新价格
        latest_price = df['close'].iloc[-1]
        change_pct = df['change_pct'].iloc[-1] if 'change_pct' in df.columns else 0

        results.append({
            'code': stock,
            'price': latest_price,
            'change_pct': change_pct,
            'score': total_score,
            'tech_score': tech_score,
            'fundamental_score': fundamental_score,
            'ma_trend': tech_indicators.get('ma_trend', 'N/A'),
            'macd_signal': tech_indicators.get('macd_signal', 'N/A')
        })

        print(f"    评分: {total_score}/70 (技术:{tech_score} 基本面:{fundamental_score})")

    except Exception as e:
        print(f"    错误: {e}")
        continue

# 排序并显示结果
print("\n[4/4] 生成推荐...")
results.sort(key=lambda x: x['score'], reverse=True)

print("\n" + "=" * 60)
print("TOP 3 推荐股票")
print("=" * 60)

for i, stock in enumerate(results[:3], 1):
    print(f"\n{i}. {stock['code']}")
    print(f"   当前价格: {stock['price']:.2f} ({stock['change_pct']:+.2f}%)")
    print(f"   综合评分: {stock['score']}/70")
    print(f"   技术分析: {stock['tech_score']}/50 (趋势:{stock['ma_trend']}, MACD:{stock['macd_signal']})")
    print(f"   基本面: {stock['fundamental_score']}/20")

# 显示持仓信息
print("\n" + "=" * 60)
print("当前持仓")
print("=" * 60)

pm = PositionManager(1335632.50)
if pm.positions:
    for code, pos in pm.positions.items():
        print(f"{pos['名称']} ({code}): {pos['数量']}股 @ {pos['成本']:.2f}")
else:
    print("暂无持仓")

print(f"\n可用资金: {pm.available_cash:,.2f} 元")

print("\n" + "=" * 60)
print("演示完成！")
print("=" * 60)
print("\n提示: 这是演示版本，只分析了前10只股票")
print("完整版本会分析全部319只股票并使用ML模型")
