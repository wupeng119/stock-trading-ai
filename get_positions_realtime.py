"""
获取持仓股票的最新行情
"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from datetime import datetime
from tushare_data import TushareDataFetcher
import json

# 读取持仓数据
with open('data/positions.json', 'r', encoding='utf-8') as f:
    positions_data = json.load(f)

positions = positions_data['positions']

print("=" * 80)
print("📊 持仓股票最新行情")
print("=" * 80)
print(f"\n更新时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

fetcher = TushareDataFetcher()

total_cost = 0
total_market_value = 0
results = []

for code, info in positions.items():
    name = info['名称']
    quantity = info['数量']
    cost_price = info['成本']

    # 转换代码格式 (sh603377 -> 603377.SH)
    if code.startswith('sh'):
        ts_code = code[2:] + '.SH'
    elif code.startswith('sz'):
        ts_code = code[2:] + '.SZ'
    else:
        ts_code = code

    print(f"正在获取 {name}({code}) 的最新数据...")

    try:
        data = fetcher.fetch_stock_data(ts_code, days=5)

        if data is not None and len(data) > 0:
            latest = data.iloc[-1]
            current_price = latest['close']
            change_pct = latest['change_pct']
            volume = latest['volume']

            # 计算持仓盈亏
            position_cost = quantity * cost_price
            market_value = quantity * current_price
            profit_loss = market_value - position_cost
            profit_loss_pct = (profit_loss / position_cost) * 100

            total_cost += position_cost
            total_market_value += market_value

            results.append({
                'name': name,
                'code': code,
                'quantity': quantity,
                'cost_price': cost_price,
                'current_price': current_price,
                'change_pct': change_pct,
                'volume': volume,
                'position_cost': position_cost,
                'market_value': market_value,
                'profit_loss': profit_loss,
                'profit_loss_pct': profit_loss_pct,
                'date': latest.name.strftime('%Y-%m-%d')
            })

            print(f"✓ 成功获取")
        else:
            print(f"✗ 获取失败")
            results.append({
                'name': name,
                'code': code,
                'status': '获取失败'
            })
    except Exception as e:
        print(f"✗ 获取失败: {e}")
        results.append({
            'name': name,
            'code': code,
            'status': f'错误: {e}'
        })

print("\n" + "=" * 80)
print("📈 持仓详情")
print("=" * 80)

for result in results:
    if 'current_price' in result:
        print(f"\n### {result['name']} ({result['code']})")
        print(f"{'─' * 80}")
        print(f"  数据日期: {result['date']}")
        print(f"  持仓数量: {result['quantity']:,} 股")
        print(f"  成本价格: ¥{result['cost_price']:.3f}")
        print(f"  当前价格: ¥{result['current_price']:.3f}")
        print(f"  今日涨跌: {result['change_pct']:+.2f}%")
        print(f"  成交量:   {result['volume']:,.0f} 手")
        print(f"  ───────────────────────────────────────")
        print(f"  持仓成本: ¥{result['position_cost']:,.2f}")
        print(f"  当前市值: ¥{result['market_value']:,.2f}")

        # 根据盈亏显示不同颜色标记
        if result['profit_loss'] >= 0:
            status = "📈 盈利"
        else:
            status = "📉 亏损"

        print(f"  {status}:     ¥{result['profit_loss']:+,.2f} ({result['profit_loss_pct']:+.2f}%)")

        # 风险提示
        if result['profit_loss_pct'] < -50:
            print(f"  ⚠️  严重亏损！建议考虑止损")
        elif result['profit_loss_pct'] < -10:
            print(f"  ⚠️  亏损较大，需关注")
        elif result['profit_loss_pct'] > 20:
            print(f"  ✅ 盈利良好，可考虑止盈")
    else:
        print(f"\n### {result['name']} ({result['code']})")
        print(f"{'─' * 80}")
        print(f"  状态: {result['status']}")

print("\n" + "=" * 80)
print("💰 账户总览")
print("=" * 80)

total_profit_loss = total_market_value - total_cost
total_profit_loss_pct = (total_profit_loss / total_cost) * 100 if total_cost > 0 else 0

print(f"\n  总持仓成本: ¥{total_cost:,.2f}")
print(f"  当前总市值: ¥{total_market_value:,.2f}")
print(f"  总盈亏金额: ¥{total_profit_loss:+,.2f}")
print(f"  总盈亏比例: {total_profit_loss_pct:+.2f}%")

if total_profit_loss >= 0:
    print(f"\n  📈 账户整体盈利")
else:
    print(f"\n  📉 账户整体亏损")

print("\n" + "=" * 80)

# 保存结果供后续使用
with open('data/latest_positions_update.json', 'w', encoding='utf-8') as f:
    json.dump({
        'update_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'positions': results,
        'summary': {
            'total_cost': total_cost,
            'total_market_value': total_market_value,
            'total_profit_loss': total_profit_loss,
            'total_profit_loss_pct': total_profit_loss_pct
        }
    }, f, ensure_ascii=False, indent=2)

print("\n✓ 行情数据已保存到 data/latest_positions_update.json")
