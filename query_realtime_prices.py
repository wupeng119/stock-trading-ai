"""
查询持仓股票的实时价格
"""
import akshare as ak
import json
from datetime import datetime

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
    print("正在查询实时价格，请稍候...")
    print()

    # 获取A股实时行情
    try:
        df = ak.stock_zh_a_spot_em()

        print("=" * 80)
        print(f"{'股票名称':<12} {'代码':<12} {'最新价':<10} {'涨跌幅':<10} {'成交量':<15} {'成交额':<15}")
        print("-" * 80)

        results = []

        for code, info in positions.items():
            name = info.get('名称', '')
            quantity = info.get('数量', 0)
            cost_price = info.get('成本', 0)

            # 提取股票代码（去掉sh/sz前缀）
            symbol = code[2:]

            # 查询该股票
            stock = df[df['代码'] == symbol]

            if not stock.empty:
                current_price = float(stock.iloc[0]['最新价'])
                change_pct = float(stock.iloc[0]['涨跌幅'])
                volume = stock.iloc[0]['成交量']
                amount = stock.iloc[0]['成交额']

                # 计算盈亏
                position_cost = quantity * cost_price
                market_value = quantity * current_price
                profit_loss = market_value - position_cost
                profit_loss_pct = (profit_loss / position_cost) * 100

                print(f"{name:<12} {code:<12} {current_price:<10.2f} {change_pct:<10.2f}% {volume:<15} {amount:<15}")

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
                print(f"{name:<12} {code:<12} {'未找到数据':<10}")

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

    except Exception as e:
        print(f"查询失败: {e}")
        print("请检查网络连接或稍后重试")

print("=" * 80)
