#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
快速启动脚本 - 一键设置自动选股推送

使用方法:
    python quick_start.py
"""

import sys
import subprocess
import os
from pathlib import Path

def print_header():
    """打印标题"""
    print("\n" + "=" * 60)
    print("    量化交易系统 - 自动选股推送 快速启动")
    print("=" * 60)
    print()

def print_menu():
    """打印菜单"""
    print("请选择操作：")
    print()
    print("  1. 设置自动任务（推荐）")
    print("     - 创建Windows计划任务")
    print("     - 每天15:30自动执行")
    print()
    print("  2. 启动后台服务")
    print("     - Python后台服务")
    print("     - 持续运行，每天15:30执行")
    print()
    print("  3. 立即执行一次测试")
    print("     - 马上运行选股分析")
    print("     - 推送结果到微信")
    print()
    print("  4. 查看服务状态")
    print("     - 检查任务是否在运行")
    print()
    print("  5. 打开Web监控面板")
    print("     - 启动Streamlit界面")
    print()
    print("  6. 查看使用文档")
    print("     - 打开完整配置指南")
    print()
    print("  0. 退出")
    print()

def setup_scheduled_task():
    """设置计划任务"""
    print("\n正在设置Windows计划任务...")
    print("-" * 60)
    try:
        subprocess.run([sys.executable, 'setup_task.py'], check=True)
    except Exception as e:
        print(f"设置失败: {e}")
        input("\n按回车键返回...")

def start_background_service():
    """启动后台服务"""
    print("\n正在启动后台服务...")
    print("-" * 60)
    print("提示: 按 Ctrl+C 可停止服务")
    print()
    try:
        subprocess.run([sys.executable, 'daily_service.py', 'start'])
    except KeyboardInterrupt:
        print("\n\n服务已停止")
    except Exception as e:
        print(f"启动失败: {e}")
    input("\n按回车键返回...")

def run_test():
    """立即执行测试"""
    print("\n正在执行选股分析...")
    print("-" * 60)
    try:
        subprocess.run([sys.executable, 'daily_stock_selector.py', '--time', '15:30'], check=True)
        print("\n✓ 执行完成！请查看微信通知")
    except Exception as e:
        print(f"执行失败: {e}")
    input("\n按回车键返回...")

def check_status():
    """查看状态"""
    print("\n正在检查服务状态...")
    print("-" * 60)

    # 检查计划任务
    print("\n【Windows计划任务】")
    try:
        result = subprocess.run(
            ['schtasks', '/Query', '/TN', 'QuantTradingDailySelector'],
            capture_output=True,
            text=True,
            encoding='gbk'
        )
        if result.returncode == 0:
            print("✓ 计划任务已创建")
            # 提取状态信息
            for line in result.stdout.split('\n'):
                if '状态' in line or 'Status' in line:
                    print(f"  {line.strip()}")
                if '下次运行时间' in line or 'Next Run Time' in line:
                    print(f"  {line.strip()}")
        else:
            print("✗ 计划任务未创建")
    except Exception as e:
        print(f"✗ 无法检查计划任务: {e}")

    # 检查后台服务
    print("\n【Python后台服务】")
    try:
        subprocess.run([sys.executable, 'daily_service.py', 'status'], check=True)
    except Exception:
        pass

    # 检查配置
    print("\n【系统配置】")
    try:
        import config
        print(f"✓ Tushare Token: {'已配置' if config.TUSHARE_TOKEN else '未配置'}")
        print(f"✓ 微信通知: {'已启用' if config.ENABLE_NOTIFICATIONS else '未启用'}")
        print(f"✓ SendKey: {'已配置' if config.WECHAT_SENDKEY else '未配置'}")
    except Exception as e:
        print(f"✗ 配置检查失败: {e}")

    input("\n按回车键返回...")

def open_web_dashboard():
    """打开Web监控面板"""
    print("\n正在启动Web监控面板...")
    print("-" * 60)
    print("提示: 按 Ctrl+C 可停止服务")
    print("访问地址: http://localhost:8501")
    print()
    try:
        subprocess.run([sys.executable, 'main.py', '--mode', 'web'])
    except KeyboardInterrupt:
        print("\n\nWeb服务已停止")
    except Exception as e:
        print(f"启动失败: {e}")
    input("\n按回车键返回...")

def view_documentation():
    """查看文档"""
    print("\n可用文档：")
    print("-" * 60)
    print("1. SETUP_COMPLETE.md - 配置完成总结")
    print("2. AUTO_PUSH_GUIDE.md - 自动推送详细指南")
    print("3. DEPLOYMENT_COMPLETE.md - 系统部署文档")
    print()

    docs = {
        '1': 'SETUP_COMPLETE.md',
        '2': 'AUTO_PUSH_GUIDE.md',
        '3': 'DEPLOYMENT_COMPLETE.md'
    }

    choice = input("请选择要打开的文档 (1-3, 0返回): ").strip()

    if choice in docs:
        doc_path = Path(docs[choice])
        if doc_path.exists():
            try:
                os.startfile(str(doc_path))
                print(f"\n✓ 已打开 {docs[choice]}")
            except Exception as e:
                print(f"\n✗ 打开失败: {e}")
                print(f"请手动打开: {doc_path.absolute()}")
        else:
            print(f"\n✗ 文档不存在: {docs[choice]}")
    elif choice != '0':
        print("\n✗ 无效选择")

    input("\n按回车键返回...")

def main():
    """主函数"""
    while True:
        os.system('cls' if os.name == 'nt' else 'clear')
        print_header()
        print_menu()

        choice = input("请输入选项 (0-6): ").strip()

        if choice == '1':
            setup_scheduled_task()
        elif choice == '2':
            start_background_service()
        elif choice == '3':
            run_test()
        elif choice == '4':
            check_status()
        elif choice == '5':
            open_web_dashboard()
        elif choice == '6':
            view_documentation()
        elif choice == '0':
            print("\n感谢使用！祝您投资顺利！\n")
            break
        else:
            print("\n✗ 无效选项，请重新选择")
            input("\n按回车键继续...")

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n操作已取消，再见！\n")
    except Exception as e:
        print(f"\n发生错误: {e}\n")
        input("按回车键退出...")
