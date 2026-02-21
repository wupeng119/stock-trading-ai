"""
构建Tushare专业版EXE程序
"""

import subprocess
import sys
import os


def build_tushare_exe():
    """构建Tushare专业版EXE"""

    print("="*80)
    print("构建Tushare专业版量化交易系统 EXE...")
    print("="*80)
    print()

    if not os.path.exists('trading_system_gui_tushare.py'):
        print("[错误] trading_system_gui_tushare.py 文件不存在")
        return False

    cmd = [
        sys.executable,
        '-m', 'PyInstaller',
        '--name=量化交易系统Tushare版',
        '--onefile',
        '--windowed',
        '--clean',
        '--noconfirm',
        '--add-data=config.py;.',
        '--add-data=news_spider_v2.py;.',
        '--add-data=news_analyzer.py;.',
        '--add-data=news_integration_example.py;.',
        '--add-data=stock_data_tushare.py;.',
        '--add-data=data;data',
        '--hidden-import=tkinter',
        '--hidden-import=requests',
        '--hidden-import=bs4',
        '--hidden-import=lxml',
        '--hidden-import=tushare',
        '--hidden-import=pandas',
        '--exclude-module=akshare',
        '--exclude-module=matplotlib',
        '--exclude-module=tensorflow',
        '--exclude-module=torch',
        '--exclude-module=scipy',
        '--exclude-module=sklearn',
        'trading_system_gui_tushare.py'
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

            exe_path = 'dist/量化交易系统Tushare版.exe'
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
                    'stock_data_tushare.py'
                ]

                for file in files_to_copy:
                    if os.path.exists(file):
                        shutil.copy2(file, 'dist/')
                        print(f"  已复制: {file}")

                print()
                print("="*80)
                print("Tushare专业版特点:")
                print("  1. 使用Tushare Pro API获取专业金融数据")
                print("  2. 数据质量更高、更准确")
                print("  3. 支持在界面中设置token")
                print("  4. 未设置token时使用示例数据")
                print()
                print("使用方法:")
                print("  1. 运行程序")
                print("  2. 点击'设置Token'按钮")
                print("  3. 输入您的Tushare token")
                print("  4. 保存后重启程序即可使用真实数据")
                print()
                print("获取token: https://tushare.pro/register")
                print("="*80)
                print()
                print("可以运行 dist/量化交易系统Tushare版.exe 了！")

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
    success = build_tushare_exe()

    if not success:
        print()
        print("构建失败，请检查错误信息。")
