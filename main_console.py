"""
量化交易系统 - 主控制台
集成所有功能的统一入口
"""

import os
import sys
from datetime import datetime
import json


def clear_screen():
    """清屏"""
    os.system('cls' if os.name == 'nt' else 'clear')


def print_header(title):
    """打印标题"""
    print("=" * 80)
    print(title.center(80))
    print("=" * 80)
    print()


def show_market_sentiment():
    """显示市场情绪"""
    clear_screen()
    print_header("当前市场情绪分析")

    from news_integration_example import NewsIntegration

    integration = NewsIntegration()
    sentiment = integration.get_market_sentiment()
    position_adj = integration.get_position_adjustment()
    strategy = integration.get_trading_strategy()

    print(f"情绪得分: {sentiment['overall_score']:.2f}")
    print(f"情绪倾向: {sentiment['overall_sentiment']}")
    print(f"正面新闻: {sentiment['positive_news']} 条")
    print(f"负面新闻: {sentiment['negative_news']} 条")
    print(f"中性新闻: {sentiment['neutral_news']} 条")
    print()
    print(f"仓位调整: {position_adj:.2%}")
    print(f"推荐策略: {strategy}")
    print()


def update_news():
    """更新新闻"""
    clear_screen()
    print_header("更新新闻数据")

    print("[1/2] 正在爬取最新财经新闻...")
    os.system('python news_spider_v2.py')

    print("\n[2/2] 正在分析新闻情绪...")
    os.system('python news_analyzer.py')

    print("\n更新完成！")


def show_system_status():
    """显示系统状态"""
    clear_screen()
    print_header("系统运行状态")

    # 检查持续学习服务
    print("持续学习服务:")
    log_file = 'logs/continuous_learning.log'
    if os.path.exists(log_file):
        with open(log_file, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
            if lines:
                print(f"  最后更新: {lines[-1][:19] if len(lines[-1]) > 19 else '未知'}")
                print(f"  日志行数: {len(lines)}")
    else:
        print("  状态: 未运行")

    print()

    # 检查新闻数据
    print("新闻数据:")
    news_dir = 'data/news'
    if os.path.exists(news_dir):
        files = [f for f in os.listdir(news_dir) if f.endswith('.json')]
        if files:
            latest = sorted(files)[-1]
            print(f"  最新数据: {latest}")
        else:
            print("  状态: 无数据")
    else:
        print("  状态: 目录不存在")

    print()

    # 检查学习结果
    print("学习结果:")
    param_file = 'data/learning_results/best_parameters.json'
    if os.path.exists(param_file):
        with open(param_file, 'r') as f:
            params = json.load(f)
            print(f"  短期均线: {params.get('short_ma', 'N/A')}")
            print(f"  长期均线: {params.get('long_ma', 'N/A')}")
            print(f"  止损: {params.get('stop_loss', 0)*100:.2f}%")
            print(f"  止盈: {params.get('take_profit', 0)*100:.2f}%")
    else:
        print("  状态: 无数据")

    print()


def show_learning_results():
    """显示学习结果"""
    clear_screen()
    print_header("最新学习结果")

    param_file = 'data/learning_results/best_parameters.json'
    if os.path.exists(param_file):
        with open(param_file, 'r') as f:
            params = json.load(f)
            print("最佳参数配置:")
            print(f"  短期均线: {params.get('short_ma', 'N/A')} 日")
            print(f"  长期均线: {params.get('long_ma', 'N/A')} 日")
            print(f"  成交量阈值: {params.get('volume_threshold', 'N/A'):.2f}")
            print(f"  止损比例: {params.get('stop_loss', 0)*100:.2f}%")
            print(f"  止盈比例: {params.get('take_profit', 0)*100:.2f}%")
            print(f"  优化得分: {params.get('score', 'N/A')}")
    else:
        print("未找到学习结果文件")

    print()


def show_recommendations():
    """显示股票推荐"""
    clear_screen()
    print_header("最新股票推荐")

    log_file = 'logs/continuous_learning.log'
    if os.path.exists(log_file):
        print("最近的推荐记录:\n")
        with open(log_file, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
            recommendations = [line for line in lines if '推荐' in line or '股票' in line]

            if recommendations:
                for line in recommendations[-5:]:
                    print(line.strip())
            else:
                print("暂无推荐记录")
    else:
        print("未找到推荐记录")

    print()


def run_demo():
    """运行完整演示"""
    clear_screen()
    os.system('python demo_complete_workflow.py')


def main_menu():
    """主菜单"""
    while True:
        clear_screen()
        print_header("量化交易系统 - 主控制台")

        print("请选择操作:\n")
        print("[1] 查看当前市场情绪和交易建议")
        print("[2] 更新新闻数据并分析")
        print("[3] 查看系统运行状态")
        print("[4] 查看最新学习结果")
        print("[5] 查看最新股票推荐")
        print("[6] 运行完整演示")
        print("[0] 退出")
        print()

        choice = input("请输入选项 (0-6): ").strip()

        if choice == '1':
            show_market_sentiment()
            input("\n按回车键继续...")
        elif choice == '2':
            update_news()
            input("\n按回车键继续...")
        elif choice == '3':
            show_system_status()
            input("\n按回车键继续...")
        elif choice == '4':
            show_learning_results()
            input("\n按回车键继续...")
        elif choice == '5':
            show_recommendations()
            input("\n按回车键继续...")
        elif choice == '6':
            run_demo()
            input("\n按回车键继续...")
        elif choice == '0':
            print("\n感谢使用！\n")
            break
        else:
            print("\n无效选项，请重新选择")
            input("按回车键继续...")


if __name__ == '__main__':
    try:
        main_menu()
    except KeyboardInterrupt:
        print("\n\n程序已中断")
    except Exception as e:
        print(f"\n发生错误: {e}")
        input("按回车键退出...")
