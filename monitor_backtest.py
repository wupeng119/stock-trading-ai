"""
大规模回测进度监控
实时查看回测进度和结果
"""

import sys
from pathlib import Path
import time
import os

# 监控输出文件
output_file = Path("C:/Users/55155/AppData/Local/Temp/claude/C--Users-55155/tasks/bc1344e.output")

print("=" * 70)
print("大规模回测进度监控")
print("=" * 70)
print(f"监控文件: {output_file}")
print("按 Ctrl+C 停止监控")
print("=" * 70)
print()

if not output_file.exists():
    print(f"[错误] 输出文件不存在: {output_file}")
    sys.exit(1)

# 记录已读取的行数
last_position = 0

try:
    while True:
        # 读取新内容
        with open(output_file, 'r', encoding='utf-8', errors='ignore') as f:
            f.seek(last_position)
            new_content = f.read()
            last_position = f.tell()

            if new_content:
                print(new_content, end='')

        # 等待1秒
        time.sleep(1)

except KeyboardInterrupt:
    print("\n\n监控已停止")
except Exception as e:
    print(f"\n[错误] {e}")
