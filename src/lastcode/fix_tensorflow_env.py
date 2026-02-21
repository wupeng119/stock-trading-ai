"""
TensorFlow 安装和环境修复脚本
解决 Python 3.14 不兼容 TensorFlow 的问题
"""

import sys
import subprocess
import platform
from pathlib import Path

def check_python_version():
    """检查Python版本"""
    version = sys.version_info
    print(f"当前 Python 版本: {version.major}.{version.minor}.{version.micro}")

    if version.major == 3 and 9 <= version.minor <= 12:
        print("[OK] Python 版本兼容 TensorFlow")
        return True
    else:
        print("[X] Python 版本不兼容 TensorFlow")
        print(f"  TensorFlow 需要 Python 3.9-3.12")
        print(f"  当前版本: Python {version.major}.{version.minor}")
        return False

def install_tensorflow():
    """安装TensorFlow"""
    print("\n正在安装 TensorFlow...")
    try:
        subprocess.check_call([
            sys.executable, "-m", "pip", "install",
            "tensorflow", "--user", "--upgrade"
        ])
        print("[OK] TensorFlow 安装成功")
        return True
    except subprocess.CalledProcessError as e:
        print(f"[X] TensorFlow 安装失败: {e}")
        return False

def install_pytorch():
    """安装PyTorch"""
    print("\n正在安装 PyTorch...")
    try:
        subprocess.check_call([
            sys.executable, "-m", "pip", "install",
            "torch", "--user", "--upgrade"
        ])
        print("[OK] PyTorch 安装成功")
        return True
    except subprocess.CalledProcessError as e:
        print(f"[X] PyTorch 安装失败: {e}")
        return False

def create_conda_env_script():
    """创建Conda环境安装脚本"""
    script_content = """@echo off
REM 创建兼容TensorFlow的Python 3.11环境

echo ========================================
echo 创建 TensorFlow 兼容环境
echo ========================================

REM 检查conda是否安装
where conda >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo 错误: 未检测到 Conda
    echo 请先安装 Anaconda 或 Miniconda
    echo 下载地址: https://www.anaconda.com/download
    pause
    exit /b 1
)

echo.
echo 创建 Python 3.11 环境...
conda create -n quant_tf python=3.11 -y

echo.
echo 激活环境...
call conda activate quant_tf

echo.
echo 安装 TensorFlow...
pip install tensorflow

echo.
echo 安装其他依赖...
pip install torch pandas numpy scikit-learn akshare tushare matplotlib

echo.
echo ========================================
echo 环境创建完成!
echo ========================================
echo.
echo 使用方法:
echo   1. 激活环境: conda activate quant_tf
echo   2. 运行脚本: python your_script.py
echo   3. 退出环境: conda deactivate
echo.
pause
"""

    script_path = Path("create_tensorflow_env.bat")
    with open(script_path, 'w', encoding='utf-8') as f:
        f.write(script_content)

    print(f"\n[OK] 已创建环境安装脚本: {script_path.absolute()}")
    return script_path

def main():
    print("=" * 60)
    print("TensorFlow 环境检查和修复")
    print("=" * 60)

    # 检查Python版本
    print("\n[步骤 1] 检查 Python 版本")
    print("-" * 60)
    is_compatible = check_python_version()

    # 检查已安装的框架
    print("\n[步骤 2] 检查已安装的深度学习框架")
    print("-" * 60)

    has_tensorflow = False
    has_pytorch = False

    try:
        import tensorflow as tf
        print(f"[OK] TensorFlow 已安装: {tf.__version__}")
        has_tensorflow = True
    except ImportError:
        print("[X] TensorFlow 未安装")

    try:
        import torch
        print(f"[OK] PyTorch 已安装: {torch.__version__}")
        has_pytorch = True
    except ImportError:
        print("[X] PyTorch 未安装")

    # 提供解决方案
    print("\n[步骤 3] 解决方案")
    print("-" * 60)

    if has_tensorflow and has_pytorch:
        print("\n[OK] 所有框架都已安装，无需操作")
        return 0

    if is_compatible and not has_tensorflow:
        print("\n方案 1: 直接安装 TensorFlow (推荐)")
        print("  命令: pip install tensorflow --user")

        response = input("\n是否现在安装 TensorFlow? (y/n): ").strip().lower()
        if response == 'y':
            install_tensorflow()

    if not has_pytorch:
        print("\n方案 2: 安装 PyTorch (兼容所有Python版本)")
        print("  命令: pip install torch --user")

        response = input("\n是否现在安装 PyTorch? (y/n): ").strip().lower()
        if response == 'y':
            install_pytorch()

    if not is_compatible:
        print("\n方案 3: 创建兼容的 Conda 环境 (推荐)")
        print("  当前 Python 版本不兼容 TensorFlow")
        print("  建议创建 Python 3.11 的 Conda 环境")

        response = input("\n是否创建环境安装脚本? (y/n): ").strip().lower()
        if response == 'y':
            script_path = create_conda_env_script()
            print(f"\n请运行: {script_path}")

    # 最终建议
    print("\n" + "=" * 60)
    print("最终建议")
    print("=" * 60)

    if not is_compatible:
        print("\n由于 Python 版本不兼容，建议:")
        print("  1. 使用 PyTorch (已自动适配)")
        print("  2. 或创建 Python 3.11 的 Conda 环境")
        print("\n代码已自动适配，可以直接使用 PyTorch 运行")
    elif not has_tensorflow and not has_pytorch:
        print("\n请至少安装一个深度学习框架:")
        print("  pip install torch --user")
    else:
        print("\n[OK] 环境配置正常，可以开始使用")

    return 0

if __name__ == '__main__':
    sys.exit(main())
