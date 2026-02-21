"""
超大规模回测实时监控
显示进度、预计完成时间和初步结果
"""

import time
from pathlib import Path

output_file = Path("C:/Users/55155/AppData/Local/Temp/claude/C--Users-55155/tasks/b9cf8c4.output")

print("=" * 70)
print("超大规模回测实时监控")
print("=" * 70)
print(f"监控文件: {output_file}")
print("=" * 70)
print()

last_position = 0
last_lines = []

try:
    while True:
        if output_file.exists():
            with open(output_file, 'r', encoding='utf-8', errors='ignore') as f:
                f.seek(last_position)
                new_content = f.read()
                last_position = f.tell()

                if new_content:
                    # 只显示关键信息
                    for line in new_content.split('\n'):
                        if any(keyword in line for keyword in [
                            '超大规模回测', '股票数量', '策略数量', '总测试数',
                            '进度:', 'Top', '最佳表现', '统计总结',
                            '成功:', '总耗时:', '回测完成'
                        ]):
                            print(line)

        time.sleep(2)

except KeyboardInterrupt:
    print("\n\n监控已停止")
