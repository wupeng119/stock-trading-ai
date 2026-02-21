"""
后台服务状态监控脚本
实时查看下载进度和服务状态
"""

import json
import sys
from pathlib import Path
from datetime import datetime
import time

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))


def load_status():
    """加载下载状态"""
    status_file = Path(__file__).parent / 'data' / 'download_status.json'

    if status_file.exists():
        with open(status_file, 'r') as f:
            return json.load(f)
    return {}


def load_stock_pool():
    """加载股票池"""
    pool_file = Path(__file__).parent / 'data' / 'stock_pool.txt'

    if pool_file.exists():
        with open(pool_file, 'r') as f:
            return [line.strip() for line in f if line.strip() and not line.startswith('#')]

    # 默认股票池
    return [
        '600000.SH', '600036.SH', '601318.SH', '600519.SH',
        '000001.SZ', '000002.SZ', '000333.SZ', '300502.SZ',
        '510300.SH', '510050.SH', '159915.SZ', '510500.SH'
    ]


def get_data_files():
    """获取数据文件列表"""
    data_dir = Path(__file__).parent / 'data' / 'historical'

    if data_dir.exists():
        return list(data_dir.glob('*.csv'))
    return []


def format_size(size_bytes):
    """格式化文件大小"""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} TB"


def display_status(continuous=False):
    """显示服务状态"""

    while True:
        # 清屏（Windows）
        import os
        os.system('cls' if os.name == 'nt' else 'clear')

        print("=" * 70)
        print("后台数据下载服务 - 状态监控")
        print("=" * 70)
        print(f"更新时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()

        # 加载数据
        status = load_status()
        stock_pool = load_stock_pool()
        data_files = get_data_files()

        # 统计信息
        total_stocks = len(stock_pool)
        downloaded = sum(1 for s in status.values() if s.get('status') == 'success')
        failed = sum(1 for s in status.values() if s.get('status') in ['error', 'no_data'])
        pending = total_stocks - downloaded - failed

        # 总体进度
        print("[总体进度]")
        print("-" * 70)
        print(f"股票池大小: {total_stocks} 只")
        print(f"已下载: {downloaded} 只 ({downloaded/total_stocks*100:.1f}%)" if total_stocks > 0 else "已下载: 0 只")
        print(f"失败: {failed} 只")
        print(f"待下载: {pending} 只")
        print()

        # 进度条
        if total_stocks > 0:
            progress = downloaded / total_stocks
            bar_length = 50
            filled = int(bar_length * progress)
            bar = '█' * filled + '░' * (bar_length - filled)
            print(f"[{bar}] {progress*100:.1f}%")
            print()

        # 数据文件统计
        print("[数据文件]")
        print("-" * 70)
        print(f"文件数量: {len(data_files)}")

        if data_files:
            total_size = sum(f.stat().st_size for f in data_files)
            print(f"总大小: {format_size(total_size)}")
            print(f"平均大小: {format_size(total_size / len(data_files))}")
        print()

        # 最近下载
        print("[最近下载]")
        print("-" * 70)

        recent_downloads = sorted(
            [(symbol, info) for symbol, info in status.items() if info.get('status') == 'success'],
            key=lambda x: x[1].get('last_update', ''),
            reverse=True
        )[:10]

        if recent_downloads:
            for symbol, info in recent_downloads:
                records = info.get('records', 0)
                update_time = info.get('last_update', 'N/A')
                print(f"  {symbol:12s} {records:5d} 条  {update_time}")
        else:
            print("  暂无下载记录")
        print()

        # 失败列表
        failed_downloads = [(symbol, info) for symbol, info in status.items()
                           if info.get('status') in ['error', 'no_data']]

        if failed_downloads:
            print("[失败列表]")
            print("-" * 70)
            for symbol, info in failed_downloads[:10]:
                error = info.get('error', info.get('status', 'Unknown'))
                print(f"  {symbol:12s} {error}")
            if len(failed_downloads) > 10:
                print(f"  ... 还有 {len(failed_downloads) - 10} 只")
            print()

        # 日志文件
        log_dir = Path(__file__).parent / 'logs'
        if log_dir.exists():
            log_files = sorted(log_dir.glob('*.log'), key=lambda x: x.stat().st_mtime, reverse=True)
            if log_files:
                latest_log = log_files[0]
                log_size = latest_log.stat().st_size
                print("[日志文件]")
                print("-" * 70)
                print(f"最新日志: {latest_log.name}")
                print(f"文件大小: {format_size(log_size)}")
                print()

        print("=" * 70)

        if continuous:
            print("按 Ctrl+C 退出监控")
            print()
            time.sleep(5)  # 每5秒刷新一次
        else:
            break


def show_details():
    """显示详细信息"""
    status = load_status()

    print("=" * 70)
    print("下载详细信息")
    print("=" * 70)
    print()

    for symbol, info in sorted(status.items()):
        print(f"股票: {symbol}")
        print(f"  状态: {info.get('status', 'unknown')}")
        print(f"  记录数: {info.get('records', 0)}")
        print(f"  更新时间: {info.get('last_update', 'N/A')}")

        if info.get('status') == 'error':
            print(f"  错误: {info.get('error', 'Unknown')}")

        print()


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description='后台服务状态监控')
    parser.add_argument('-c', '--continuous', action='store_true',
                       help='持续监控模式（每5秒刷新）')
    parser.add_argument('-d', '--details', action='store_true',
                       help='显示详细信息')

    args = parser.parse_args()

    try:
        if args.details:
            show_details()
        else:
            display_status(continuous=args.continuous)
    except KeyboardInterrupt:
        print("\n\n监控已停止")


if __name__ == '__main__':
    main()
