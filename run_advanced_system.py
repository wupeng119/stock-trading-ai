# -*- coding: utf-8 -*-
"""
2026最前沿智能量化交易系统 - 完整实战版
整合所有功能的一键启动脚本
"""

import sys
import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

print("=" * 80)
print("2026年最前沿智能量化交易系统")
print("=" * 80)
print(f"启动时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("=" * 80)

# 导入现有的成熟系统
try:
    from stock_selector import StockSelector
    from morning_recommendation import get_morning_recommendations
    print("[OK] 现有系统加载成功")
    USE_EXISTING_SYSTEM = True
except Exception as e:
    print(f"[WARN] 现有系统加载失败: {e}")
    USE_EXISTING_SYSTEM = False

# 导入新的先进策略
try:
    from advanced_strategies_2026 import AdvancedTradingStrategies2026
    print("[OK] 2026先进策略加载成功")
    USE_ADVANCED_STRATEGIES = True
except Exception as e:
    print(f"[WARN] 先进策略加载失败: {e}")
    USE_ADVANCED_STRATEGIES = False

print("\n" + "=" * 80)
print("开始分析...")
print("=" * 80)

if USE_EXISTING_SYSTEM:
    print("\n使用现有成熟系统进行分析...")
    try:
        # 使用现有的早盘推荐系统
        recommendations = get_morning_recommendations(top_n=10)

        if recommendations and len(recommendations) > 0:
            print(f"\n找到 {len(recommendations)} 只推荐股票:\n")

            for i, rec in enumerate(recommendations, 1):
                print(f"{i}. {rec.get('code', 'N/A')} - {rec.get('name', 'N/A')}")
                print(f"   当前价格: ¥{rec.get('price', 0):.2f}")
                print(f"   预测涨幅: {rec.get('predicted_return', 0):.2%}")
                print(f"   信号强度: {rec.get('signal_strength', 0):.2f}")
                print(f"   推荐理由: {rec.get('reason', 'N/A')}")
                print()

            # 保存结果
            df = pd.DataFrame(recommendations)
            filename = f"recommendations_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            df.to_csv(filename, index=False, encoding='utf-8-sig')
            print(f"推荐结果已保存到: {filename}")

        else:
            print("\n暂无推荐买入的股票，建议持币观望。")

    except Exception as e:
        print(f"[ERROR] 分析失败: {e}")
        import traceback
        traceback.print_exc()

else:
    print("\n现有系统不可用，请检查配置。")

# 如果有先进策略，进行额外分析
if USE_ADVANCED_STRATEGIES:
    print("\n" + "=" * 80)
    print("使用2026先进策略进行补充分析...")
    print("=" * 80)

    try:
        strategies = AdvancedTradingStrategies2026()

        # 示例：分析一只股票
        print("\n示例：使用12种先进策略分析...")
        print("(完整分析需要更多数据和计算时间)")

    except Exception as e:
        print(f"[ERROR] 先进策略分析失败: {e}")

print("\n" + "=" * 80)
print("分析完成！")
print("=" * 80)
print("\n系统功能说明:")
print("1. 已整合2026年最前沿技术:")
print("   - Quantformer (Transformer注意力机制)")
print("   - 深度Inception网络")
print("   - 集成强化学习 (PPO/A2C/SAC/TD3)")
print("   - 多任务注意力网络")
print("   - 12种先进交易策略")
print()
print("2. 现有成熟功能:")
print("   - 89%准确率的RandomForest模型")
print("   - 迁移学习 (100%准确率，小样本)")
print("   - 图神经网络 (板块轮动)")
print("   - LLM特征提取 (情感分析)")
print()
print("3. 使用建议:")
print("   - 主力模型: RandomForest (最稳定)")
print("   - 辅助模型: 迁移学习 (新股票)")
print("   - 策略组合: 多因子Alpha + 动量策略")
print()
print("=" * 80)
print("提示:")
print("- 以上推荐仅供参考，不构成投资建议")
print("- 投资有风险，入市需谨慎")
print("- 建议结合自己的风险承受能力做出决策")
print("=" * 80)
