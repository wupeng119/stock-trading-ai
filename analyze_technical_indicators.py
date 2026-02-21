"""
分析持仓股票的技术指标并给出买卖建议
"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from datetime import datetime
from tushare_data import TushareDataFetcher
import json
import pandas as pd
import numpy as np

def calculate_technical_indicators(data):
    """计算技术指标"""
    if data is None or len(data) < 20:
        return None

    df = data.copy()

    # 均线
    df['MA5'] = df['close'].rolling(window=5).mean()
    df['MA10'] = df['close'].rolling(window=10).mean()
    df['MA20'] = df['close'].rolling(window=20).mean()

    # MACD
    exp1 = df['close'].ewm(span=12, adjust=False).mean()
    exp2 = df['close'].ewm(span=26, adjust=False).mean()
    df['MACD'] = exp1 - exp2
    df['Signal'] = df['MACD'].ewm(span=9, adjust=False).mean()
    df['Histogram'] = df['MACD'] - df['Signal']

    # RSI
    delta = df['close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df['RSI'] = 100 - (100 / (1 + rs))

    # 布林带
    df['BB_Middle'] = df['close'].rolling(window=20).mean()
    bb_std = df['close'].rolling(window=20).std()
    df['BB_Upper'] = df['BB_Middle'] + (bb_std * 2)
    df['BB_Lower'] = df['BB_Middle'] - (bb_std * 2)

    # KDJ
    low_list = df['low'].rolling(window=9).min()
    high_list = df['high'].rolling(window=9).max()
    rsv = (df['close'] - low_list) / (high_list - low_list) * 100
    df['K'] = rsv.ewm(com=2, adjust=False).mean()
    df['D'] = df['K'].ewm(com=2, adjust=False).mean()
    df['J'] = 3 * df['K'] - 2 * df['D']

    return df

def analyze_signals(df, position_info):
    """分析交易信号"""
    if df is None or len(df) < 20:
        return None

    latest = df.iloc[-1]
    prev = df.iloc[-2]

    signals = {
        'buy_signals': [],
        'sell_signals': [],
        'hold_signals': [],
        'score': 0  # 综合评分 -100到100
    }

    # 1. 均线分析
    if latest['close'] > latest['MA5'] > latest['MA10'] > latest['MA20']:
        signals['buy_signals'].append('多头排列，趋势向上')
        signals['score'] += 20
    elif latest['close'] < latest['MA5'] < latest['MA10'] < latest['MA20']:
        signals['sell_signals'].append('空头排列，趋势向下')
        signals['score'] -= 20

    # 金叉/死叉
    if prev['MA5'] <= prev['MA10'] and latest['MA5'] > latest['MA10']:
        signals['buy_signals'].append('MA5上穿MA10，金叉信号')
        signals['score'] += 15
    elif prev['MA5'] >= prev['MA10'] and latest['MA5'] < latest['MA10']:
        signals['sell_signals'].append('MA5下穿MA10，死叉信号')
        signals['score'] -= 15

    # 2. MACD分析
    if latest['MACD'] > latest['Signal'] and latest['MACD'] > 0:
        signals['buy_signals'].append('MACD金叉且在零轴上方')
        signals['score'] += 15
    elif latest['MACD'] < latest['Signal'] and latest['MACD'] < 0:
        signals['sell_signals'].append('MACD死叉且在零轴下方')
        signals['score'] -= 15

    if prev['MACD'] <= prev['Signal'] and latest['MACD'] > latest['Signal']:
        signals['buy_signals'].append('MACD金叉形成')
        signals['score'] += 10
    elif prev['MACD'] >= prev['Signal'] and latest['MACD'] < latest['Signal']:
        signals['sell_signals'].append('MACD死叉形成')
        signals['score'] -= 10

    # 3. RSI分析
    if latest['RSI'] < 30:
        signals['buy_signals'].append(f'RSI超卖({latest["RSI"]:.1f})，可能反弹')
        signals['score'] += 15
    elif latest['RSI'] > 70:
        signals['sell_signals'].append(f'RSI超买({latest["RSI"]:.1f})，可能回调')
        signals['score'] -= 15
    elif 40 <= latest['RSI'] <= 60:
        signals['hold_signals'].append(f'RSI中性({latest["RSI"]:.1f})')

    # 4. 布林带分析
    if latest['close'] < latest['BB_Lower']:
        signals['buy_signals'].append('价格触及布林带下轨，超卖')
        signals['score'] += 10
    elif latest['close'] > latest['BB_Upper']:
        signals['sell_signals'].append('价格触及布林带上轨，超买')
        signals['score'] -= 10

    # 5. KDJ分析
    if latest['K'] < 20 and latest['D'] < 20:
        signals['buy_signals'].append(f'KDJ超卖(K:{latest["K"]:.1f}, D:{latest["D"]:.1f})')
        signals['score'] += 10
    elif latest['K'] > 80 and latest['D'] > 80:
        signals['sell_signals'].append(f'KDJ超买(K:{latest["K"]:.1f}, D:{latest["D"]:.1f})')
        signals['score'] -= 10

    if prev['K'] <= prev['D'] and latest['K'] > latest['D']:
        signals['buy_signals'].append('KDJ金叉')
        signals['score'] += 10
    elif prev['K'] >= prev['D'] and latest['K'] < latest['D']:
        signals['sell_signals'].append('KDJ死叉')
        signals['score'] -= 10

    # 6. 成交量分析
    vol_ma5 = df['volume'].rolling(window=5).mean().iloc[-1]
    if latest['volume'] > vol_ma5 * 1.5:
        if latest['close'] > prev['close']:
            signals['buy_signals'].append('放量上涨')
            signals['score'] += 10
        else:
            signals['sell_signals'].append('放量下跌')
            signals['score'] -= 10

    # 7. 持仓盈亏考虑
    profit_loss_pct = position_info['profit_loss_pct']
    if profit_loss_pct < -10:
        signals['hold_signals'].append(f'当前亏损{profit_loss_pct:.2f}%，需谨慎操作')
    elif profit_loss_pct > 20:
        signals['hold_signals'].append(f'当前盈利{profit_loss_pct:.2f}%，可考虑止盈')

    # 生成建议
    if signals['score'] >= 30:
        signals['recommendation'] = '强烈建议买入'
        signals['action'] = 'BUY'
    elif signals['score'] >= 15:
        signals['recommendation'] = '建议买入'
        signals['action'] = 'BUY'
    elif signals['score'] <= -30:
        signals['recommendation'] = '强烈建议卖出'
        signals['action'] = 'SELL'
    elif signals['score'] <= -15:
        signals['recommendation'] = '建议卖出'
        signals['action'] = 'SELL'
    else:
        signals['recommendation'] = '建议持有观望'
        signals['action'] = 'HOLD'

    # 添加技术指标数值
    signals['indicators'] = {
        'MA5': latest['MA5'],
        'MA10': latest['MA10'],
        'MA20': latest['MA20'],
        'MACD': latest['MACD'],
        'Signal': latest['Signal'],
        'RSI': latest['RSI'],
        'K': latest['K'],
        'D': latest['D'],
        'J': latest['J'],
        'BB_Upper': latest['BB_Upper'],
        'BB_Middle': latest['BB_Middle'],
        'BB_Lower': latest['BB_Lower'],
        'Close': latest['close']
    }

    return signals

# 读取持仓数据
with open('data/positions.json', 'r', encoding='utf-8') as f:
    positions_data = json.load(f)

with open('data/latest_positions_update.json', 'r', encoding='utf-8') as f:
    latest_data = json.load(f)

positions = positions_data['positions']

print("=" * 80)
print("📊 持仓股票技术分析与买卖建议")
print("=" * 80)
print(f"\n分析时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

fetcher = TushareDataFetcher()
analysis_results = []

for pos_info in latest_data['positions']:
    if 'current_price' not in pos_info:
        continue

    code = pos_info['code']
    name = pos_info['name']

    # 转换代码格式
    if code.startswith('sh'):
        ts_code = code[2:] + '.SH'
    elif code.startswith('sz'):
        ts_code = code[2:] + '.SZ'
    else:
        ts_code = code

    print(f"\n{'=' * 80}")
    print(f"分析 {name} ({code})")
    print(f"{'=' * 80}")

    try:
        # 获取60天数据用于技术分析
        data = fetcher.fetch_stock_data(ts_code, days=60)

        if data is not None and len(data) >= 20:
            # 计算技术指标
            df = calculate_technical_indicators(data)

            # 分析信号
            signals = analyze_signals(df, pos_info)

            if signals:
                print(f"\n当前价格: ¥{pos_info['current_price']:.3f}")
                print(f"持仓盈亏: {pos_info['profit_loss_pct']:+.2f}%")
                print(f"\n技术指标:")
                print(f"  MA5:  ¥{signals['indicators']['MA5']:.3f}")
                print(f"  MA10: ¥{signals['indicators']['MA10']:.3f}")
                print(f"  MA20: ¥{signals['indicators']['MA20']:.3f}")
                print(f"  MACD: {signals['indicators']['MACD']:.4f}")
                print(f"  RSI:  {signals['indicators']['RSI']:.1f}")
                print(f"  KDJ:  K={signals['indicators']['K']:.1f}, D={signals['indicators']['D']:.1f}, J={signals['indicators']['J']:.1f}")
                print(f"  布林带: 上轨¥{signals['indicators']['BB_Upper']:.3f}, 中轨¥{signals['indicators']['BB_Middle']:.3f}, 下轨¥{signals['indicators']['BB_Lower']:.3f}")

                print(f"\n综合评分: {signals['score']} 分")

                if signals['buy_signals']:
                    print(f"\n✅ 买入信号 ({len(signals['buy_signals'])}个):")
                    for sig in signals['buy_signals']:
                        print(f"  • {sig}")

                if signals['sell_signals']:
                    print(f"\n❌ 卖出信号 ({len(signals['sell_signals'])}个):")
                    for sig in signals['sell_signals']:
                        print(f"  • {sig}")

                if signals['hold_signals']:
                    print(f"\n⚠️  注意事项:")
                    for sig in signals['hold_signals']:
                        print(f"  • {sig}")

                print(f"\n{'─' * 80}")
                print(f"💡 操作建议: {signals['recommendation']}")
                print(f"{'─' * 80}")

                # 具体操作建议
                if signals['action'] == 'BUY':
                    print(f"\n建议操作:")
                    print(f"  • 可考虑加仓或买入")
                    print(f"  • 建议分批买入，控制风险")
                    print(f"  • 止损位: ¥{pos_info['current_price'] * 0.95:.3f} (-5%)")
                    print(f"  • 目标位: ¥{pos_info['current_price'] * 1.10:.3f} (+10%)")
                elif signals['action'] == 'SELL':
                    print(f"\n建议操作:")
                    print(f"  • 建议减仓或卖出")
                    print(f"  • 可分批卖出，避免踏空")
                    if pos_info['profit_loss_pct'] < -10:
                        print(f"  • 当前已亏损{pos_info['profit_loss_pct']:.2f}%，建议止损")
                    print(f"  • 反弹至¥{pos_info['current_price'] * 1.03:.3f}可考虑卖出")
                else:
                    print(f"\n建议操作:")
                    print(f"  • 继续持有观望")
                    print(f"  • 设置止损: ¥{pos_info['current_price'] * 0.95:.3f} (-5%)")
                    print(f"  • 设置止盈: ¥{pos_info['current_price'] * 1.15:.3f} (+15%)")

                analysis_results.append({
                    'name': name,
                    'code': code,
                    'signals': signals,
                    'position': pos_info
                })
        else:
            print(f"✗ 数据不足，无法进行技术分析")

    except Exception as e:
        print(f"✗ 分析失败: {e}")

print(f"\n\n{'=' * 80}")
print("📋 总体建议汇总")
print(f"{'=' * 80}\n")

buy_list = []
sell_list = []
hold_list = []

for result in analysis_results:
    action = result['signals']['action']
    if action == 'BUY':
        buy_list.append(result)
    elif action == 'SELL':
        sell_list.append(result)
    else:
        hold_list.append(result)

if buy_list:
    print("✅ 建议买入/加仓:")
    for r in buy_list:
        print(f"  • {r['name']} ({r['code']}) - 评分: {r['signals']['score']}分")

if sell_list:
    print("\n❌ 建议卖出/减仓:")
    for r in sell_list:
        print(f"  • {r['name']} ({r['code']}) - 评分: {r['signals']['score']}分")

if hold_list:
    print("\n⏸️  建议持有观望:")
    for r in hold_list:
        print(f"  • {r['name']} ({r['code']}) - 评分: {r['signals']['score']}分")

print(f"\n{'=' * 80}")

# 保存分析结果
with open('data/technical_analysis_results.json', 'w', encoding='utf-8') as f:
    json.dump({
        'analysis_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'results': analysis_results
    }, f, ensure_ascii=False, indent=2)

print("\n✓ 技术分析结果已保存到 data/technical_analysis_results.json")
