"""
服务管理脚本
用于启动、停止和查看服务状态
"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import subprocess
import json
from pathlib import Path
from datetime import datetime


def start_service():
    """启动服务"""
    print("\n🚀 启动综合交易服务...")

    # 使用Python直接运行，不使用nohup
    subprocess.Popen(
        ['python', 'auto_trading_service.py'],
        stdout=open('logs/service_output.log', 'w', encoding='utf-8'),
        stderr=subprocess.STDOUT,
        cwd=Path(__file__).parent
    )

    print("✓ 服务已启动")
    print("✓ 日志文件: logs/service_output.log")
    print("\n提示: 使用 'python service_manager.py status' 查看状态")


def stop_service():
    """停止服务"""
    print("\n⏹️  停止服务...")

    # 在Windows上使用taskkill
    try:
        result = subprocess.run(
            ['taskkill', '/F', '/FI', 'WINDOWTITLE eq auto_trading_service*'],
            capture_output=True,
            text=True
        )
        print("✓ 服务已停止")
    except Exception as e:
        print(f"停止服务失败: {e}")


def show_status():
    """显示服务状态"""
    print("\n" + "=" * 80)
    print("📊 服务状态")
    print("=" * 80)

    # 读取状态文件
    status_file = Path('data/service_status.json')

    if status_file.exists():
        with open(status_file, 'r', encoding='utf-8') as f:
            status = json.load(f)

        print(f"\n服务启动时间: {status.get('service_start_time', 'N/A')}")
        print(f"最后数据更新: {status.get('last_data_update', 'N/A')}")
        print(f"最后推荐推送: {status.get('last_recommendation_push', 'N/A')}")
        print(f"\n统计:")
        print(f"  • 数据更新次数: {status.get('total_updates', 0)}")
        print(f"  • 推送次数: {status.get('total_pushes', 0)}")
    else:
        print("\n⚠️  状态文件不存在，服务可能未启动")

    # 显示最新日志
    log_file = Path('logs/service_output.log')
    if log_file.exists():
        print("\n" + "=" * 80)
        print("📝 最新日志 (最后10行)")
        print("=" * 80)

        with open(log_file, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
            for line in lines[-10:]:
                print(line.rstrip())

    print("\n" + "=" * 80)


def show_help():
    """显示帮助"""
    print("\n" + "=" * 80)
    print("服务管理脚本")
    print("=" * 80)
    print("\n用法:")
    print("  python service_manager.py start   - 启动服务")
    print("  python service_manager.py stop    - 停止服务")
    print("  python service_manager.py status  - 查看状态")
    print("  python service_manager.py restart - 重启服务")
    print("  python service_manager.py help    - 显示帮助")
    print("\n" + "=" * 80)


def main():
    """主函数"""
    if len(sys.argv) < 2:
        show_help()
        return

    command = sys.argv[1].lower()

    if command == 'start':
        start_service()
    elif command == 'stop':
        stop_service()
    elif command == 'status':
        show_status()
    elif command == 'restart':
        stop_service()
        import time
        time.sleep(2)
        start_service()
    elif command == 'help':
        show_help()
    else:
        print(f"未知命令: {command}")
        show_help()


if __name__ == '__main__':
    main()
