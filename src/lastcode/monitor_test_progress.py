"""
实时查看优化测试进度
"""

import time
import os
from pathlib import Path

# 输出文件路径
output_file = Path(r"C:\Users\55155\AppData\Local\Temp\claude\C--Users-55155\tasks\b61adcc.output")

print("=" * 60)
print("完整优化测试 - 实时进度监控")
print("=" * 60)
print(f"\n监控文件: {output_file}")
print("\n按 Ctrl+C 退出监控\n")
print("-" * 60)

if not output_file.exists():
    print(f"错误: 输出文件不存在")
    exit(1)

# 记录已读取的行数
last_position = 0

try:
    while True:
        # 读取文件
        with open(output_file, 'r', encoding='utf-8', errors='ignore') as f:
            f.seek(last_position)
            new_lines = f.readlines()
            last_position = f.tell()

            # 显示新内容
            for line in new_lines:
                # 过滤关键信息
                if any(keyword in line for keyword in [
                    'Episode', '步骤', '完成', '训练', 'Epoch',
                    'acc=', 'loss=', 'Return:', 'INFO -'
                ]):
                    print(line.strip())

        # 等待1秒
        time.sleep(1)

except KeyboardInterrupt:
    print("\n\n监控已停止")
except Exception as e:
    print(f"\n错误: {e}")
