# -*- coding: utf-8 -*-
"""
2026最前沿智能量化交易系统 - 实战启动脚本
"""

import sys
import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

print("=" * 80)
print("2026年最前沿智能量化交易系统 - 启动中...")
print("=" * 80)
print(f"启动时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("=" * 80)

# 导入系统组件
print("\n[1/5] 加载系统组件...")

try:
    from ultra_advanced_system_2026 import UltraAdvancedQuantSystem2026
    print("  [OK] 主系统加载成功")
except Exception as e:
    print(f"  [FAIL] 主系统加载失败: {e}")
    sys.exit(1)

try:
    from advanced_strategies_2026 import AdvancedTradingStrategies2026
    print("  [OK] 12种先进策略加载成功")
except Exception as e:
    print(f"  [WARN] 策略加载失败: {e}")

try:
    import tushare as ts
    print("  [OK] Tushare数据接口加载成功")
    TUSHARE_AVAILABLE = True
except:
    print("  [WARN] Tushare未安装，将使用模拟数据")
    TUSHARE_AVAILABLE = False

try:
    from stock_selector import StockSelector
    print("  [OK] 股票选择器加载成功")
    STOCK_SELECTOR_AVAILABLE = True
except:
    print("  [WARN] 股票选择器加载失败")
    STOCK_SELECTOR_AVAILABLE = False

# 初始化系统
print("\n[2/5] 初始化系统...")
try:
    system = UltraAdvancedQuantSystem2026()
    print(f"  [OK] 系统初始化完成")
    print(f"  - 已加载模型: {len(system.models)}")
    print(f"  - 已加载策略: {len(system.strategies)}")
except Exception as e:
    print(f"  [FAIL] 系统初始化失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# 获取股票池
print("\n[3/5] 获取股票池...")

if STOCK_SELECTOR_AVAILABLE:
    try:
        selector = StockSelector()
        stock_pool = selector.get_stock_pool()
        print(f"  [OK] 获取到 {len(stock_pool)} 只股票")
    except Exception as e:
        print(f"  [WARN] 股票池获取失败: {e}")
        stock_pool = ['sh600519', 'sz000858', 'sh600036', 'sz002594', 'sh601318']
        print(f"  [INFO] 使用默认股票池: {stock_pool}")
else:
    # 默认股票池（优质股票）
    stock_pool = [
        'sh600519',  # 贵州茅台
        'sz000858',  # 五粮液
        'sh600036',  # 招商银行
        'sz002594',  # 比亚迪
        'sh601318',  # 中国平安
        'sh600276',  # 恒瑞医药
        'sz000333',  # 美的集团
        'sh601888',  # 中国中免
        'sz300750',  # 宁德时代
        'sh688981',  # 中芯国际
    ]
    print(f"  [INFO] 使用默认优质股票池: {len(stock_pool)} 只")

# 获取实时数据
print("\n[4/5] 获取实时数据...")

def get_stock_data(stock_code, days=500):
    """获取股票数据"""
    if TUSHARE_AVAILABLE:
        try:
            # 使用Tushare获取真实数据
            ts_code = stock_code.replace('sh', '').replace('sz', '')
            if stock_code.startswith('sh'):
                ts_code += '.SH'
            else:
                ts_code += '.SZ'

            end_date = datetime.now().strftime('%Y%m%d')
            start_date = (datetime.now() - timedelta(days=days+100)).strftime('%Y%m%d')

            df = ts.pro_bar(ts_code=ts_code, start_date=start_date, end_date=end_date)
            if df is not None and len(df) > 0:
                df = df.sort_values('trade_date')
                df['date'] = pd.to_datetime(df['trade_date'])
                return df[['date', 'open', 'high', 'low', 'close', 'vol']].tail(days)
        except Exception as e:
            print(f"    [WARN] {stock_code} 真实数据获取失败: {e}")

    # 生成模拟数据
    dates = pd.date_range(end=datetime.now(), periods=days, freq='D')
    np.random.seed(hash(stock_code) % 2**32)
    price = 100 + np.cumsum(np.random.randn(days) * 2)

    return pd.DataFrame({
        'date': dates,
        'open': price + np.random.randn(days) * 0.5,
        'high': price + abs(np.random.randn(days)) * 1.5,
        'low': price - abs(np.random.randn(days)) * 1.5,
        'close': price,
        'volume': np.random.randint(1000000, 10000000, days),
    })

# 分析股票池
print("\n[5/5] 开始分析股票池...")
print("=" * 80)

recommendations = []

for i, stock_code in enumerate(stock_pool[:10], 1):  # 分析前10只
    print(f"\n[{i}/{min(10, len(stock_pool))}] 分析 {stock_code}...")

    try:
        # 获取数据
        data = get_stock_data(stock_code, days=500)

        if data is None or len(data) < 100:
            print(f"  [SKIP] 数据不足")
            continue

        print(f"  - 数据天数: {len(data)}")
        print(f"  - 当前价格: ¥{data['close'].iloc[-1]:.2f}")
        print(f"  - 价格区间: ¥{data['close'].min():.2f} - ¥{data['close'].max():.2f}")

        # 生成交易信号
        signals = system.generate_trading_signals(stock_code, data)

        if signals is not None and len(signals) > 0:
            latest_signal = signals.iloc[-1]

            # 获取信号统计
            buy_signals = (signals['signal'] == 1).sum()
            sell_signals = (signals['signal'] == -1).sum()

            print(f"  - 买入信号数: {buy_signals}")
            print(f"  - 卖出信号数: {sell_signals}")
            print(f"  - 最新信号: {latest_signal.get('signal', 0)}")

            # 如果是买入信号，添加到推荐列表
            if latest_signal.get('signal', 0) == 1:
                recommendations.append({
                    'stock_code': stock_code,
                    'price': data['close'].iloc[-1],
                    'signal': 'BUY',
                    'buy_signals': buy_signals,
                    'sell_signals': sell_signals
                })
                print(f"  >>> 推荐买入 <<<")
            elif latest_signal.get('signal', 0) == -1:
                print(f"  >>> 建议卖出 <<<")
            else:
                print(f"  >>> 持有观望 <<<")

    except Exception as e:
        print(f"  [ERROR] 分析失败: {e}")
        continue

# 输出推荐结果
print("\n" + "=" * 80)
print("今日推荐买入股票")
print("=" * 80)

if len(recommendations) > 0:
    print(f"\n找到 {len(recommendations)} 只推荐买入的股票:\n")

    for i, rec in enumerate(recommendations, 1):
        print(f"{i}. {rec['stock_code']}")
        print(f"   当前价格: ¥{rec['price']:.2f}")
        print(f"   信号强度: {rec['buy_signals']} 个买入信号")
        print(f"   推荐操作: {rec['signal']}")
        print()
else:
    print("\n暂无推荐买入的股票，建议持币观望。")

print("=" * 80)
print("分析完成！")
print("=" * 80)

# 保存结果
if len(recommendations) > 0:
    df_rec = pd.DataFrame(recommendations)
    filename = f"recommendations_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    df_rec.to_csv(filename, index=False, encoding='utf-8-sig')
    print(f"\n推荐结果已保存到: {filename}")

print("\n提示:")
print("1. 以上推荐仅供参考，不构成投资建议")
print("2. 投资有风险，入市需谨慎")
print("3. 建议结合自己的风险承受能力做出决策")
print("\n系统运行完毕！")
