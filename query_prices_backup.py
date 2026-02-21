"""
查询持仓股票的实时价格（备用方法）
"""
import akshare as ak
import json
from datetime import datetime
import time

print("=" * 80)
print("查询持仓股票实时价格")
print("=" * 80)
print(f"查询时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print()

# 读取持仓数据
with open('data/positions.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

positions = data.get('positions', {})

if not positions:
    print("当前无持仓")
else:
    print("正在逐个查询股票价格...")
    print()

    print("=" * 80)
    print(f"{'股票名称':<12} {'代码':<12} {'最新价':<10} {'涨跌幅':<10} {'状态':<10}")
    print("-" * 80)

    results = []

    for code, info in positions.items():
        name = info.get('名称', '')
        quantity = info.get('数量', 0)
        cost_price = info.get('成本', 0)

        # 提取股票代码（去掉sh/sz前缀）
        symbol = code[2:]

        try:
            # 使用个股实时行情接口
            if code.startswith('sh'):
                stock_code = f"sh{symbol}"
            else:
                stock_code = f"sz{symbol}"

            # 尝试获取实时行情
            df = ak.stock_zh_a_hist(symbol=symbol, period="daily", start_date="20260201", end_date="20260210", adjust="")

            if not df.empty:
                # 获取最新一天的数据
                latest = df.iloc[-1]
                current_price = float(latest['收盘'])

                # 计算涨跌幅（简单估算）
                if len(df) > 1:
                    prev_price = float(df.iloc[-2]['收盘'])
                    change_pct = ((current_price - prev_price) / prev_price) * 100
                else:
                    change_pct = 0.0

                # 计算盈亏
                position_cost = quantity * cost_price
                market_value = quantity * current_price
                profit_loss = market_value - position_cost
                profit_loss_pct = (profit_loss / position_cost) * 100

                print(f"{name:<12} {code:<12} {current_price:<10.2f} {change_pct:<10.2f}% {'成功':<10}")

                results.append({
                    'name': name,
                    'code': code,
                    'quantity': quantity,
                    'cost_price': cost_price,
                    'current_price': current_price,
                    'change_pct': change_pct,
                    'position_cost': position_cost,
                    'market_value': market_value,
                    'profit_loss': profit_loss,
                    'profit_loss_pct': profit_loss_pct,
                    'update_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                })
            else:
                print(f"{name:<12} {code:<12} {'--':<10} {'--':<10} {'无数据':<10}")

            time.sleep(0.5)  # 避免请求过快

        except Exception as e:
            print(f"{name:<12} {code:<12} {'--':<10} {'--':<10} {'失败':<10}")
            print(f"  错误: {str(e)[:50]}")

    print("-" * 80)
    print()

    # 显示详细盈亏
    if results:
        print("=" * 80)
        print("持仓盈亏详情")
        print("=" * 80)
        print(f"{'股票':<10} {'数量':<8} {'成本价':<8} {'现价':<8} {'持仓成本':<12} {'市值':<12} {'盈亏':<12} {'盈亏率':<10}")
        print("-" * 80)

        total_cost = 0
        total_value = 0

        for r in results:
            print(f"{r['name']:<10} {r['quantity']:<8} {r['cost_price']:<8.2f} {r['current_price']:<8.2f} "
                  f"{r['position_cost']:<12.2f} {r['market_value']:<12.2f} {r['profit_loss']:<12.2f} {r['profit_loss_pct']:<10.2f}%")
            total_cost += r['position_cost']
            total_value += r['market_value']

        total_profit = total_value - total_cost
        total_profit_pct = (total_profit / total_cost) * 100 if total_cost > 0 else 0

        print("-" * 80)
        print(f"{'合计':<10} {'':<8} {'':<8} {'':<8} {total_cost:<12.2f} {total_value:<12.2f} {total_profit:<12.2f} {total_profit_pct:<10.2f}%")
        print("=" * 80)

        # 保存到实时持仓文件
        realtime_data = {
            'update_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'positions': results,
            'summary': {
                'total_cost': total_cost,
                'total_market_value': total_value,
                'total_profit_loss': total_profit,
                'total_profit_loss_pct': total_profit_pct
            }
        }

        with open('data/realtime_positions.json', 'w', encoding='utf-8') as f:
            json.dump(realtime_data, f, ensure_ascii=False, indent=2)

        print()
        print("实时数据已保存到: data/realtime_positions.json")
    else:
        print("未能获取任何股票价格数据")

print("=" * 80)
