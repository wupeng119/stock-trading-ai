"""
构建最终版EXE程序
包含真实股票数据、新闻内容和情绪分析
"""

import subprocess
import sys
import os


def build_final_exe():
    """构建最终版EXE"""

    print("="*80)
    print("构建最终版量化交易系统 EXE...")
    print("="*80)
    print()

    if not os.path.exists('trading_system_gui_final.py'):
        print("[错误] trading_system_gui_final.py 文件不存在")
        return False

    cmd = [
        sys.executable,
        '-m', 'PyInstaller',
        '--name=量化交易系统完整版',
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
        '--hidden-import=akshare',
        '--hidden-import=pandas',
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

            exe_path = 'dist/量化交易系统完整版.exe'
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
                print("完整版功能:")
                print("  1. 市场概览 - 新闻情绪 + 仓位建议")
                print("  2. 股票行情 - 真实指数数据（akshare）")
                print("  3. 新闻中心 - 完整新闻内容 + 情绪标记")
                print("  4. 市场情绪 - 详细情绪分析和解读")
                print("  5. 交易建议 - 具体仓位和风险参数")
                print("  6. 更新日志 - 实时操作记录")
                print()
                print("数据来源:")
                print("  - 新闻数据: 自动爬取金融新闻网站")
                print("  - 股票数据: akshare实时行情接口")
                print("  - 情绪分析: 关键词匹配算法")
                print("="*80)
                print()
                print("可以运行 dist/量化交易系统完整版.exe 了！")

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
    success = build_final_exe()

    if not success:
        print()
        print("构建失败，请检查错误信息。")
