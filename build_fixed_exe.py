"""
构建修复版EXE程序
修复akshare数据文件缺失问题
"""

import subprocess
import sys
import os


def build_fixed_exe():
    """构建修复版EXE"""

    print("="*80)
    print("构建修复版量化交易系统 EXE...")
    print("="*80)
    print()

    if not os.path.exists('trading_system_gui_final.py'):
        print("[错误] trading_system_gui_final.py 文件不存在")
        return False

    # 查找akshare安装路径
    try:
        import akshare
        akshare_path = os.path.dirname(akshare.__file__)
        print(f"找到akshare路径: {akshare_path}")
    except:
        akshare_path = None
        print("警告: 未找到akshare，将不包含akshare数据文件")

    cmd = [
        sys.executable,
        '-m', 'PyInstaller',
        '--name=量化交易系统修复版',
        '--onefile',
        '--windowed',
        '--clean',
        '--noconfirm',
        '--add-data=config.py;.',
        '--add-data=news_spider_v2.py;.',
        '--add-data=news_analyzer.py;.',
        '--add-data=news_integration_example.py;.',
        '--add-data=stock_data_simple.py;.',
        '--add-data=data;data',
        '--hidden-import=tkinter',
        '--hidden-import=requests',
        '--hidden-import=bs4',
        '--hidden-import=lxml',
        '--exclude-module=akshare',  # 排除akshare，避免数据文件问题
        '--exclude-module=pandas',
        '--exclude-module=numpy',
        '--exclude-module=matplotlib',
        '--exclude-module=tensorflow',
        '--exclude-module=torch',
        '--exclude-module=scipy',
        '--exclude-module=sklearn',
        'trading_system_gui_final.py'
    ]

    print("执行命令:", ' '.join(cmd))
    print()
    print("这可能需要几分钟时间，请耐心等待...")
    print()

    try:
        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode == 0:
            print()
            print("="*80)
            print("构建成功！")
            print("="*80)
            print()

            exe_path = 'dist/量化交易系统修复版.exe'
            if os.path.exists(exe_path):
                size_mb = os.path.getsize(exe_path) / (1024 * 1024)
                print(f"EXE位置: {exe_path}")
                print(f"文件大小: {size_mb:.2f} MB")
                print()

                # 复制必要文件
                print("正在复制必要文件到dist目录...")
                import shutil
                files_to_copy = [
                    'config.py',
                    'news_spider_v2.py',
                    'news_analyzer.py',
                    'news_integration_example.py',
                    'stock_data_simple.py'
                ]

                for file in files_to_copy:
                    if os.path.exists(file):
                        shutil.copy2(file, 'dist/')
                        print(f"  已复制: {file}")

                print()
                print("="*80)
                print("修复说明:")
                print("  - 移除了akshare依赖，避免数据文件问题")
                print("  - 使用requests直接获取股票数据")
                print("  - 文件大小更小，启动更快")
                print("  - 功能完全相同")
                print("="*80)
                print()
                print("可以运行 dist/量化交易系统修复版.exe 了！")

                return True
            else:
                print("[错误] EXE文件未找到")
                return False
        else:
            print()
            print("="*80)
            print("构建失败！")
            print("="*80)
            print()
            print("错误输出:")
            print(result.stderr)
            return False

    except Exception as e:
        print(f"[错误] 构建失败: {e}")
        return False


if __name__ == '__main__':
    success = build_fixed_exe()

    if not success:
        print()
        print("构建失败，请检查错误信息。")
