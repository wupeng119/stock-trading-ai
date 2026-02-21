"""
金融数据快速使用示例
展示如何使用本地金融数据进行回测和分析
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from financial_data_loader import FinancialDataLoader
from ml_data_integrator import MLDataIntegrator
import pandas as pd

print("=" * 70)
print("金融数据快速使用示例")
print("=" * 70)

# 示例1: 加载单只股票数据
print("\n[示例1] 加载浦发银行(600000)2025年数据")
print("-" * 70)

loader = FinancialDataLoader()
data = loader.get_stock_data_for_symbol('600000', '2025-01-01', '2025-12-31')

if not data.empty:
    print(f"[OK] 加载成功: {len(data)} 条记录")
    print(f"\n基本信息:")
    print(f"  股票代码: {data['股票代码'].iloc[0]}")
    print(f"  股票名称: {data['股票名称'].iloc[0]}")
    print(f"  日期范围: {data['日期'].min()} 至 {data['日期'].max()}")
    print(f"  最高价: {data['最高价'].max():.2f}")
    print(f"  最低价: {data['最低价'].min():.2f}")
    print(f"  平均成交量: {data['成交量(手)'].mean():,.0f} 手")

    print(f"\n数据预览:")
    print(data[['日期', '股票名称', '开盘价', '收盘价', '涨幅(%)']].head(10))
else:
    print("[FAIL] 数据加载失败")

# 示例2: 批量加载多只股票
print("\n[示例2] 批量加载银行股数据")
print("-" * 70)

bank_stocks = {
    '600000': '浦发银行',
    '600036': '招商银行',
    '601318': '中国平安',
    '601398': '工商银行'
}

print(f"加载 {len(bank_stocks)} 只银行股...")

results = {}
for code, name in bank_stocks.items():
    data = loader.get_stock_data_for_symbol(code, '2025-01-01', '2025-12-31')
    if not data.empty:
        results[code] = {
            'name': name,
            'records': len(data),
            'avg_price': data['收盘价'].mean(),
            'max_price': data['最高价'].max(),
            'min_price': data['最低价'].min(),
            'total_return': (data['收盘价'].iloc[-1] / data['收盘价'].iloc[0] - 1) * 100
        }

print(f"\n[OK] 成功加载 {len(results)} 只股票\n")
print(f"{'代码':<10} {'名称':<10} {'记录数':<8} {'平均价':<8} {'年度收益率':<10}")
print("-" * 70)
for code, info in results.items():
    print(f"{code:<10} {info['name']:<10} {info['records']:<8} {info['avg_price']:<8.2f} {info['total_return']:>9.2f}%")

# 示例3: 加载指数数据
print("\n[示例3] 加载上证指数2025年数据")
print("-" * 70)

index_data = loader.load_index_data(start_year=2025, end_year=2025)

if not index_data.empty:
    # 筛选上证指数
    sh_index = index_data[index_data['指数代码'] == 'sh000001'].copy()

    if not sh_index.empty:
        print(f"[OK] 加载成功: {len(sh_index)} 条记录")
        print(f"\n上证指数统计:")
        print(f"  最高点: {sh_index['最高价'].max():.2f}")
        print(f"  最低点: {sh_index['最低价'].min():.2f}")
        print(f"  年初: {sh_index['收盘价'].iloc[0]:.2f}")
        print(f"  年末: {sh_index['收盘价'].iloc[-1]:.2f}")
        print(f"  年度涨跌: {(sh_index['收盘价'].iloc[-1] / sh_index['收盘价'].iloc[0] - 1) * 100:.2f}%")

# 示例4: 转换为Backtrader格式
print("\n[示例4] 转换为Backtrader格式")
print("-" * 70)

data = loader.get_stock_data_for_symbol('600000', '2025-01-01', '2025-06-30')

if not data.empty:
    bt_data = loader.convert_to_backtrader_format(data)
    print(f"[OK] 转换成功: {len(bt_data)} 条记录")
    print(f"\nBacktrader格式数据:")
    print(bt_data.head())

# 示例5: 准备机器学习数据
print("\n[示例5] 准备机器学习数据")
print("-" * 70)

integrator = MLDataIntegrator()
ml_data = integrator.prepare_data_for_backtest('600000', '2025-01-01', '2025-12-31')

if not ml_data.empty:
    print(f"[OK] 数据准备成功: {len(ml_data)} 条记录")
    print(f"\n数据统计:")
    print(ml_data.describe())

# 示例6: 数据分析
print("\n[示例6] 简单数据分析")
print("-" * 70)

data = loader.get_stock_data_for_symbol('600000', '2025-01-01', '2025-12-31')

if not data.empty:
    # 计算一些简单指标
    data['日收益率'] = data['收盘价'].pct_change() * 100
    data['累计收益率'] = (data['收盘价'] / data['收盘价'].iloc[0] - 1) * 100

    print(f"[OK] 分析完成")
    print(f"\n收益率统计:")
    print(f"  平均日收益率: {data['日收益率'].mean():.3f}%")
    print(f"  收益率标准差: {data['日收益率'].std():.3f}%")
    print(f"  最大单日涨幅: {data['日收益率'].max():.2f}%")
    print(f"  最大单日跌幅: {data['日收益率'].min():.2f}%")
    print(f"  累计收益率: {data['累计收益率'].iloc[-1]:.2f}%")

    # 计算夏普比率（简化版）
    risk_free_rate = 0.03 / 252  # 假设无风险利率3%年化
    excess_return = data['日收益率'].mean() / 100 - risk_free_rate
    sharpe_ratio = excess_return / (data['日收益率'].std() / 100) * (252 ** 0.5)
    print(f"  夏普比率: {sharpe_ratio:.2f}")

print("\n" + "=" * 70)
print("示例完成")
print("=" * 70)
print("\n提示:")
print("  - 所有数据来自本地文件，无需API")
print("  - 支持2016-2026年历史数据")
print("  - 可用于回测、优化、机器学习")
print("  - 详细文档: ML_DATA_INTEGRATION_COMPLETE.md")
print("=" * 70)
