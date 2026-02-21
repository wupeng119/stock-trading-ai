"""
监控后台任务进度
"""

import time
import os

output_file = r"C:\Users\55155\AppData\Local\Temp\claude\C--Users-55155\tasks\be2d1a2.output"

print("Monitoring task progress...")
print("Press Ctrl+C to stop monitoring")
print("=" * 60)

last_size = 0
while True:
    try:
        if os.path.exists(output_file):
            current_size = os.path.getsize(output_file)
            if current_size > last_size:
                # 读取新内容
                with open(output_file, 'r', encoding='utf-8', errors='ignore') as f:
                    f.seek(last_size)
                    new_content = f.read()
                    if new_content:
                        print(new_content, end='')
                last_size = current_size

        time.sleep(2)
    except KeyboardInterrupt:
        print("\n\nMonitoring stopped.")
        break
    except Exception as e:
        print(f"Error: {e}")
        time.sleep(2)
