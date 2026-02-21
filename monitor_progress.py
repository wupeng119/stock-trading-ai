"""
实时监控训练和下载进度
Real-time Progress Monitor
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import time
import os
from pathlib import Path
from datetime import datetime

def monitor_download_progress():
    """监控tushare下载进度"""
    data_dir = Path('data/historical_data')
    if not data_dir.exists():
        return 0, 0

    csv_files = list(data_dir.glob('*.csv'))
    csv_files = [f for f in csv_files if 'report' not in f.name.lower()]

    return len(csv_files), 5190  # 总共5190只股票

def monitor_training_progress():
    """监控训练进度"""
    log_file = Path('logs/comprehensive_training_final.log')

    if not log_file.exists():
        return "训练未开始"

    try:
        with open(log_file, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()

        if len(lines) == 0:
            return "训练未开始"

        # 获取最后几行
        last_lines = lines[-20:]
        status = []

        for line in last_lines:
            if '步骤' in line or '加载' in line or '训练' in line or '完成' in line:
                status.append(line.strip())

        if status:
            return '\n'.join(status[-5:])
        else:
            return "训练进行中..."

    except Exception as e:
        return f"读取日志失败: {e}"

def main():
    """主监控循环"""
    print("=" * 80)
    print("综合训练系统 - 实时进度监控")
    print("=" * 80)
    print()

    while True:
        os.system('cls' if os.name == 'nt' else 'clear')

        print("=" * 80)
        print(f"监控时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 80)
        print()

        # 1. Tushare下载进度
        downloaded, total = monitor_download_progress()
        progress_pct = (downloaded / total * 100) if total > 0 else 0

        print("【1】Tushare历史数据下载")
        print("-" * 80)
        print(f"进度: {downloaded}/{total} ({progress_pct:.1f}%)")
        print(f"状态: {'✓ 下载完成' if downloaded >= total else '⏳ 下载中...'}")
        print()

        # 2. 训练进度
        training_status = monitor_training_progress()

        print("【2】综合模型训练")
        print("-" * 80)
        print(training_status)
        print()

        # 3. 模型输出
        model_dir = Path('models/comprehensive_trained')
        if model_dir.exists():
            models = list(model_dir.glob('*.pkl')) + list(model_dir.glob('*.h5'))
            print("【3】已训练模型")
            print("-" * 80)
            print(f"模型数量: {len(models)}")
            if models:
                for model in models[:5]:
                    print(f"  - {model.name}")
            print()

        print("=" * 80)
        print("按 Ctrl+C 退出监控")
        print("=" * 80)

        time.sleep(10)  # 每10秒刷新一次

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n监控已停止")
