"""
构建增强版EXE程序
包含新闻内容和股票信息显示
"""

import subprocess
import sys
import os


def build_enhanced_exe():
    """构建增强版EXE"""

    print("="*80)
    print("构建增强版量化交易系统 EXE...")
    print("="*80)
    print()

    if not os.path.exists('trading_system_gui_enhanced.py'):
        print("[错误] trading_system_gui_enhanced.py 文件不存在")
        return False

    cmd = [
        sys.executable,
        '-m', 'PyInstaller',
        '--name=量化交易系统增强版',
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
        'trading_system_gui_enhanced.py'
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

            exe_path = 'dist/量化交易系统增强版.exe'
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
                    'news_integration_example.py'
                ]

                for file in files_to_copy:
                    if os.path.exists(file):
                        shutil.copy2(file, 'dist/')
                        print(f"  已复制: {file}")

                print()
                print("="*80)
                print("增强版功能:")
                print("  1. 市场概览 - 一目了然的市场状态")
                print("  2. 新闻中心 - 显示完整新闻内容和情绪分析")
                print("  3. 市场情绪 - 详细的情绪解读")
                print("  4. 交易建议 - 具体的操作建议")
                print("  5. 股票信息 - 主要指数和板块信息")
                print("  6. 更新日志 - 实时操作记录")
                print("="*80)
                print()
                print("可以运行 dist/量化交易系统增强版.exe 了！")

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
    success = build_enhanced_exe()

    if not success:
        print()
        print("构建失败，请检查错误信息。")
