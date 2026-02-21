"""
简化版EXE打包脚本
只打包核心功能，减小文件大小
"""

import subprocess
import sys
import os


def build_simple_exe():
    """构建简化版EXE"""

    print("="*80)
    print("Building Simplified Trading System EXE...")
    print("="*80)
    print()

    # 检查文件
    if not os.path.exists('trading_system_gui_simple.py'):
        print("[ERROR] trading_system_gui_simple.py not found")
        return False

    # 构建命令
    cmd = [
        sys.executable,
        '-m', 'PyInstaller',
        '--name=TradingSystem',
        '--onefile',
        '--windowed',
        '--clean',
        '--noconfirm',
        '--add-data=config.py;.',
        '--add-data=news_spider_v2.py;.',
        '--add-data=news_analyzer.py;.',
        '--add-data=news_integration_example.py;.',
        '--add-data=data;data',
        '--hidden-import=tkinter',
        '--hidden-import=requests',
        '--hidden-import=bs4',
        '--hidden-import=lxml',
        '--exclude-module=matplotlib',
        '--exclude-module=numpy',
        '--exclude-module=pandas',
        '--exclude-module=tensorflow',
        '--exclude-module=torch',
        '--exclude-module=scipy',
        '--exclude-module=sklearn',
        'trading_system_gui_simple.py'
    ]

    print("Command:", ' '.join(cmd))
    print()
    print("This may take several minutes...")
    print()

    try:
        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode == 0:
            print()
            print("="*80)
            print("Build Successful!")
            print("="*80)
            print()

            exe_path = 'dist/TradingSystem.exe'
            if os.path.exists(exe_path):
                size_mb = os.path.getsize(exe_path) / (1024 * 1024)
                print(f"EXE Location: {exe_path}")
                print(f"File Size: {size_mb:.2f} MB")
                print()
                print("Usage:")
                print("  1. Double-click dist/TradingSystem.exe to run")
                print("  2. Or copy the dist folder to another computer")
                return True
            else:
                print("[ERROR] EXE file not found")
                return False
        else:
            print()
            print("="*80)
            print("Build Failed!")
            print("="*80)
            print()
            print("Error Output:")
            print(result.stderr)
            return False

    except Exception as e:
        print(f"[ERROR] Build failed: {e}")
        return False


if __name__ == '__main__':
    success = build_simple_exe()

    if success:
        print()
        print("="*80)
        print("All Done!")
        print("="*80)
        print()
        print("Generated Files:")
        print("  - dist/TradingSystem.exe (Executable)")
        print("  - build/ (Build files, can be deleted)")
        print("  - TradingSystem.spec (Config file)")
        print()
        print("You can distribute the dist folder to users.")
    else:
        print()
        print("Build failed. Please check the error messages above.")
