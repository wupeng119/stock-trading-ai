#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Windows计划任务设置脚本

功能: 自动创建Windows计划任务，每天15:30执行选股分析
"""

import subprocess
import sys
import os
from pathlib import Path

def create_scheduled_task():
    """创建Windows计划任务"""

    # 获取当前脚本目录
    script_dir = Path(__file__).parent.absolute()
    python_script = script_dir / "daily_stock_selector.py"

    # 获取Python解释器路径
    python_exe = sys.executable

    # 任务名称
    task_name = "QuantTradingDailySelector"

    # 构建命令
    task_command = f'"{python_exe}" "{python_script}" --time 15:30'

    print("=" * 60)
    print("量化交易系统 - 每日选股任务设置")
    print("=" * 60)
    print()
    print(f"任务名称: {task_name}")
    print(f"执行时间: 每天 15:30")
    print(f"Python路径: {python_exe}")
    print(f"脚本路径: {python_script}")
    print()

    # 删除已存在的任务
    print("检查并删除旧任务...")
    try:
        subprocess.run(
            ['schtasks', '/Delete', '/TN', task_name, '/F'],
            capture_output=True,
            text=True
        )
    except Exception:
        pass

    # 创建新任务
    print("创建新的计划任务...")
    try:
        result = subprocess.run(
            [
                'schtasks', '/Create',
                '/TN', task_name,
                '/TR', task_command,
                '/SC', 'DAILY',
                '/ST', '15:30',
                '/F'
            ],
            capture_output=True,
            text=True,
            encoding='gbk'
        )

        if result.returncode == 0:
            print()
            print("✓ 计划任务创建成功！")
            print()
            print("任务详情:")
            print("- 每天15:30自动运行选股分析")
            print("- 分析结果自动推送到您的微信")
            print("- 报告保存在 reports/ 目录")
            print()
            print("管理任务:")
            print(f"- 查看任务: schtasks /Query /TN \"{task_name}\"")
            print(f"- 立即运行: schtasks /Run /TN \"{task_name}\"")
            print(f"- 删除任务: schtasks /Delete /TN \"{task_name}\" /F")
            print()

            # 询问是否立即测试
            response = input("是否立即运行一次测试？(y/n): ").strip().lower()
            if response == 'y':
                print("\n正在执行测试...")
                test_result = subprocess.run(
                    ['schtasks', '/Run', '/TN', task_name],
                    capture_output=True,
                    text=True,
                    encoding='gbk'
                )
                if test_result.returncode == 0:
                    print("✓ 任务已触发，请稍后查看微信通知")
                else:
                    print(f"✗ 任务触发失败: {test_result.stderr}")
        else:
            print()
            print("✗ 任务创建失败！")
            print(f"错误信息: {result.stderr}")
            print()
            print("可能的原因:")
            print("1. 需要管理员权限")
            print("2. 任务名称冲突")
            print()
            print("解决方法:")
            print("- 右键点击命令提示符，选择'以管理员身份运行'")
            print("- 然后重新运行此脚本")

    except Exception as e:
        print()
        print(f"✗ 创建任务时发生错误: {e}")
        print()


if __name__ == '__main__':
    try:
        create_scheduled_task()
    except KeyboardInterrupt:
        print("\n\n操作已取消")
    except Exception as e:
        print(f"\n发生错误: {e}")

    input("\n按回车键退出...")
