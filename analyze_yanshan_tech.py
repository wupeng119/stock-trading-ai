"""
岩山科技（002195）技术分析脚本
"""

import sys
import io
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import akshare as ak
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

def calculate_technical_indicators(df):
    """计算技术指标"""

    # 1. 移动平均线
    df['MA5'] = df['close'].rolling(window=5).mean()
    df['MA10'] = df['close'].rolling(window=10).mean()
    df['MA20'] = df['close'].rolling(window=20).mean()
    df['MA60'] = df['close'].rolling(window=60).mean()

    # 2. MACD
    exp1 = df['close'].ewm(span=12, adjust=False).mean()
    exp2 = df['close'].ewm(span=26, adjust=False).mean()
    df['MACD'] = exp1 - exp2
    df['Signal'] = df['MACD'].ewm(span=9, adjust=False).mean()
    df['MACD_Hist'] = df['MACD'] - df['Signal']

    # 3. RSI
    delta = df['close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df['RSI'] = 100 - (100 / (1 + rs))

    # 4. 布林带
    df['BB_Middle'] = df['close'].rolling(window=20).mean()
    bb_std = df['close'].rolling(window=20).std()
    df['BB_Upper'] = df['BB_Middle'] + (bb_std * 2)
    df['BB_Lower'] = df['BB_Middle'] - (bb_std * 2)

    # 5. KDJ
    low_min = df['low'].rolling(window=9).min()
    high_max = df['high'].rolling(window=9).max()
    rsv = (df['close'] - low_min) / (high_max - low_min) * 100
    df['K'] = rsv.ewm(com=2, adjust=False).mean()
    df['D'] = df['K'].ewm(com=2, adjust=False).mean()
    df['J'] = 3 * df['K'] - 2 * df['D']

    # 6. 成交量指标
    df['Volume_MA5'] = df['volume'].rolling(window=5).mean()
    df['Volume_MA10'] = df['volume'].rolling(window=10).mean()

    return df

def analyze_trend(df):
    """趋势分析"""
    latest = df.iloc[-1]
    prev = df.iloc[-2]

    signals = []

    # 均线趋势
    if latest['close'] > latest['MA5'] > latest['MA10'] > latest['MA20']:
        signals.append(('均线多头排列', '看涨', 3))
    elif latest['close'] < latest['MA5'] < latest['MA10'] < latest['MA20']:
        signals.append(('均线空头排列', '看跌', -3))
    elif latest['close'] > latest['MA20']:
        signals.append(('价格在MA20上方', '偏多', 1))
    else:
        signals.append(('价格在MA20下方', '偏空', -1))

    # 金叉死叉
    if prev['MA5'] <= prev['MA10'] and latest['MA5'] > latest['MA10']:
        signals.append(('MA5金叉MA10', '看涨', 2))
    elif prev['MA5'] >= prev['MA10'] and latest['MA5'] < latest['MA10']:
        signals.append(('MA5死叉MA10', '看跌', -2))

    # MACD
    if latest['MACD'] > latest['Signal'] and latest['MACD'] > 0:
        signals.append(('MACD多头', '看涨', 2))
    elif latest['MACD'] < latest['Signal'] and latest['MACD'] < 0:
        signals.append(('MACD空头', '看跌', -2))

    if prev['MACD'] <= prev['Signal'] and latest['MACD'] > latest['Signal']:
        signals.append(('MACD金叉', '看涨', 2))
    elif prev['MACD'] >= prev['Signal'] and latest['MACD'] < latest['Signal']:
        signals.append(('MACD死叉', '看跌', -2))

    # RSI
    if latest['RSI'] < 30:
        signals.append(('RSI超卖', '看涨', 2))
    elif latest['RSI'] > 70:
        signals.append(('RSI超买', '看跌', -2))
    elif 40 < latest['RSI'] < 60:
        signals.append(('RSI中性', '中性', 0))

    # 布林带
    if latest['close'] < latest['BB_Lower']:
        signals.append(('价格触及下轨', '看涨', 2))
    elif latest['close'] > latest['BB_Upper']:
        signals.append(('价格触及上轨', '看跌', -2))

    # KDJ
    if latest['K'] < 20 and latest['D'] < 20:
        signals.append(('KDJ超卖', '看涨', 1))
    elif latest['K'] > 80 and latest['D'] > 80:
        signals.append(('KDJ超买', '看跌', -1))

    if prev['K'] <= prev['D'] and latest['K'] > latest['D']:
        signals.append(('KDJ金叉', '看涨', 1))
    elif prev['K'] >= prev['D'] and latest['K'] < latest['D']:
        signals.append(('KDJ死叉', '看跌', -1))

    # 成交量
    if latest['volume'] > latest['Volume_MA5'] * 1.5:
        signals.append(('成交量放大', '关注', 1))
    elif latest['volume'] < latest['Volume_MA5'] * 0.5:
        signals.append(('成交量萎缩', '观望', -1))

    return signals

def calculate_support_resistance(df):
    """计算支撑位和压力位"""
    recent = df.tail(20)

    # 支撑位：近期低点
    support_levels = recent.nsmallest(3, 'low')['low'].values

    # 压力位：近期高点
    resistance_levels = recent.nlargest(3, 'high')['high'].values

    return support_levels, resistance_levels

def main():
    print("=" * 70)
    print("岩山科技（002195）技术分析报告")
    print("=" * 70)
    print(f"分析时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()

    try:
        # 获取数据
        print("正在获取数据...")
        stock_code = "002195"

        # 获取历史数据（最近120个交易日）
        end_date = datetime.now().strftime('%Y%m%d')
        start_date = (datetime.now() - timedelta(days=180)).strftime('%Y%m%d')

        df = ak.stock_zh_a_hist(symbol=stock_code, period="daily",
                                start_date=start_date, end_date=end_date, adjust="qfq")

        if df is None or len(df) == 0:
            print("❌ 无法获取数据")
            return

        # 重命名列（12列）
        df.columns = ['date', 'stock_code', 'open', 'close', 'high', 'low', 'volume',
                      'amount', 'amplitude', 'change_pct', 'change_amount', 'turnover']

        # 计算技术指标
        df = calculate_technical_indicators(df)

        # 最新数据
        latest = df.iloc[-1]
        prev = df.iloc[-2]

        # 基本信息
        print("【基本信息】")
        print(f"股票代码: {stock_code}")
        print(f"股票名称: 岩山科技")
        print(f"最新日期: {latest['date']}")
        print(f"最新价格: {latest['close']:.2f}元")
        print(f"涨跌幅: {latest['change_pct']:.2f}%")
        print(f"成交量: {latest['volume']/10000:.2f}万手")
        print(f"成交额: {latest['amount']/100000000:.2f}亿元")
        print(f"换手率: {latest['turnover']:.2f}%")
        print()

        # 价格变动
        print("【价格变动】")
        df_recent = df.tail(30)
        change_5d = (latest['close'] - df_recent.iloc[-6]['close']) / df_recent.iloc[-6]['close'] * 100
        change_10d = (latest['close'] - df_recent.iloc[-11]['close']) / df_recent.iloc[-11]['close'] * 100
        change_20d = (latest['close'] - df_recent.iloc[-21]['close']) / df_recent.iloc[-21]['close'] * 100

        print(f"5日涨跌: {change_5d:+.2f}%")
        print(f"10日涨跌: {change_10d:+.2f}%")
        print(f"20日涨跌: {change_20d:+.2f}%")
        print()

        # 技术指标
        print("【技术指标】")
        print(f"MA5:  {latest['MA5']:.2f}元")
        print(f"MA10: {latest['MA10']:.2f}元")
        print(f"MA20: {latest['MA20']:.2f}元")
        print(f"MA60: {latest['MA60']:.2f}元")
        print()

        print(f"MACD: {latest['MACD']:.4f}")
        print(f"Signal: {latest['Signal']:.4f}")
        print(f"MACD柱: {latest['MACD_Hist']:.4f}")
        print()

        print(f"RSI(14): {latest['RSI']:.2f}")
        print()

        print(f"布林带上轨: {latest['BB_Upper']:.2f}元")
        print(f"布林带中轨: {latest['BB_Middle']:.2f}元")
        print(f"布林带下轨: {latest['BB_Lower']:.2f}元")
        print()

        print(f"KDJ - K: {latest['K']:.2f}, D: {latest['D']:.2f}, J: {latest['J']:.2f}")
        print()

        # 支撑位和压力位
        support_levels, resistance_levels = calculate_support_resistance(df)
        print("【支撑位和压力位】")
        print(f"支撑位: {', '.join([f'{s:.2f}' for s in sorted(support_levels)])}元")
        print(f"压力位: {', '.join([f'{r:.2f}' for r in sorted(resistance_levels, reverse=True)])}元")
        print()

        # 趋势分析
        signals = analyze_trend(df)

        print("【技术信号】")
        bullish_score = 0
        bearish_score = 0

        for signal, direction, score in signals:
            if score > 0:
                bullish_score += score
                print(f"✓ {signal}: {direction} (+{score})")
            elif score < 0:
                bearish_score += abs(score)
                print(f"✗ {signal}: {direction} ({score})")
            else:
                print(f"○ {signal}: {direction}")

        print()

        # 综合评分
        total_score = bullish_score - bearish_score

        print("【综合评分】")
        print(f"看涨信号得分: {bullish_score}")
        print(f"看跌信号得分: {bearish_score}")
        print(f"综合得分: {total_score:+d}")
        print()

        # 结论
        print("【技术分析结论】")
        if total_score >= 5:
            conclusion = "强烈看涨"
            suggestion = "技术面偏强，可考虑关注"
        elif total_score >= 2:
            conclusion = "偏多"
            suggestion = "技术面偏多，谨慎乐观"
        elif total_score >= -1:
            conclusion = "中性"
            suggestion = "技术面中性，观望为主"
        elif total_score >= -4:
            conclusion = "偏空"
            suggestion = "技术面偏弱，谨慎操作"
        else:
            conclusion = "看跌"
            suggestion = "技术面较弱，建议观望"

        print(f"技术面判断: {conclusion}")
        print(f"操作建议: {suggestion}")
        print()

        # 风险提示
        print("【风险提示】")
        volatility = df['close'].tail(20).pct_change().std() * np.sqrt(252)
        print(f"近20日波动率: {volatility:.2%}")

        if volatility > 0.40:
            print("⚠️ 波动率较高，风险较大")
        elif volatility > 0.25:
            print("⚠️ 波动率中等，注意风险")
        else:
            print("✓ 波动率较低")

        if latest['turnover'] > 10:
            print("⚠️ 换手率较高，注意短期波动")

        print()
        print("=" * 70)
        print("⚠️ 重要提示：")
        print("1. 本分析仅基于技术指标，不构成投资建议")
        print("2. 投资需结合基本面、市场环境等综合判断")
        print("3. 股市有风险，投资需谨慎")
        print("=" * 70)

    except Exception as e:
        print(f"❌ 分析出错: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    main()
