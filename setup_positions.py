"""
快速设置持仓脚本
帮助用户快速设置当前持仓信息
"""

from position_manager import PositionManager

def main():
    print("=" * 60)
    print("持仓信息设置向导")
    print("=" * 60)

    # 输入总资金
    while True:
        try:
            total_capital = input("\n请输入总资金（元）[默认1200000]: ").strip()
            if not total_capital:
                total_capital = 1200000
            else:
                total_capital = float(total_capital)
            break
        except:
            print("输入无效，请输入数字")

    # 创建持仓管理器
    pm = PositionManager(total_capital=total_capital)

    print(f"\n总资金: ¥{total_capital:,.2f}")

    # 输入持仓
    positions = {}

    while True:
        print("\n" + "-" * 60)
        print("添加持仓（输入空代码结束）")

        code = input("股票代码（如sh600000）: ").strip()
        if not code:
            break

        name = input("股票名称: ").strip()

        while True:
            try:
                quantity = int(input("持仓数量（股）: ").strip())
                break
            except:
                print("请输入整数")

        while True:
            try:
                cost = float(input("成本价（元）: ").strip())
                break
            except:
                print("请输入数字")

        positions[code] = {
            '名称': name,
            '数量': quantity,
            '成本': cost
        }

        print(f"\n已添加: {name} ({code}) {quantity}股 @¥{cost:.2f}")

    # 保存持仓
    if positions:
        pm.set_positions(positions)

        print("\n" + "=" * 60)
        print("持仓设置完成！")
        print("=" * 60)

        # 显示摘要
        used_capital = sum(pos['数量'] * pos['成本'] for pos in positions.values())
        print(f"\n持仓股票数: {len(positions)}")
        print(f"已用资金: ¥{used_capital:,.2f}")
        print(f"可用资金: ¥{pm.available_cash:,.2f}")

        print("\n持仓明细:")
        for code, pos in positions.items():
            market_value = pos['数量'] * pos['成本']
            print(f"  {pos['名称']} ({code}): {pos['数量']}股 @¥{pos['成本']:.2f} = ¥{market_value:,.2f}")

        print("\n持仓信息已保存到: data/positions.json")
    else:
        print("\n未添加任何持仓")

    print("\n下一步:")
    print("1. 训练ML模型: python ml_continuous_learning.py")
    print("2. 测试系统: python daily_stock_selector.py --mode both --capital", int(total_capital))
    print("3. 启动定时任务: python daily_stock_selector.py --mode schedule --capital", int(total_capital))


if __name__ == '__main__':
    main()
