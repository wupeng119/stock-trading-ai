"""
快速环境验证脚本
验证深度学习框架配置是否正确
"""

import sys
from pathlib import Path

print("=" * 60)
print("环境验证")
print("=" * 60)

# 1. Python 版本
print(f"\n1. Python 版本: {sys.version}")
print(f"   版本号: {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")

# 2. 深度学习框架
print("\n2. 深度学习框架:")

try:
    import tensorflow as tf
    print(f"   [OK] TensorFlow: {tf.__version__}")
    tf_available = True
except ImportError:
    print("   [X] TensorFlow: 未安装")
    tf_available = False

try:
    import torch
    print(f"   [OK] PyTorch: {torch.__version__}")
    print(f"        设备: {torch.device('cuda' if torch.cuda.is_available() else 'cpu')}")
    torch_available = True
except ImportError:
    print("   [X] PyTorch: 未安装")
    torch_available = False

# 3. 其他依赖
print("\n3. 其他依赖:")

deps = {
    'numpy': 'NumPy',
    'pandas': 'Pandas',
    'sklearn': 'Scikit-learn',
    'akshare': 'AkShare',
    'matplotlib': 'Matplotlib'
}

for module, name in deps.items():
    try:
        mod = __import__(module)
        version = getattr(mod, '__version__', '未知')
        print(f"   [OK] {name}: {version}")
    except ImportError:
        print(f"   [X] {name}: 未安装")

# 4. 项目文件
print("\n4. 项目文件:")

files = [
    'dl_framework_adapter.py',
    'advanced_optimizer.py',
    'deep_model.py',
    'config.py',
    'utils.py'
]

for file in files:
    if Path(file).exists():
        print(f"   [OK] {file}")
    else:
        print(f"   [X] {file} (缺失)")

# 5. 测试框架适配器
print("\n5. 测试框架适配器:")

try:
    from dl_framework_adapter import get_framework_info, get_device
    info = get_framework_info()
    print(f"   TensorFlow 可用: {info['tensorflow_available']}")
    print(f"   PyTorch 可用: {info['pytorch_available']}")
    print(f"   首选框架: {info['preferred_framework']}")
    print(f"   计算设备: {get_device()}")
except Exception as e:
    print(f"   [X] 框架适配器错误: {e}")

# 6. 总结
print("\n" + "=" * 60)
print("总结")
print("=" * 60)

if tf_available and torch_available:
    print("\n[OK] 环境配置完美，所有框架都可用")
    status = "excellent"
elif torch_available:
    print("\n[OK] 环境配置良好，PyTorch 可用")
    print("     TensorFlow 未安装，但不影响使用")
    status = "good"
elif tf_available:
    print("\n[OK] 环境配置良好，TensorFlow 可用")
    print("     PyTorch 未安装，但不影响使用")
    status = "good"
else:
    print("\n[X] 环境配置不完整，缺少深度学习框架")
    print("     请安装 PyTorch 或 TensorFlow")
    status = "bad"

print("\n建议:")
if status == "excellent":
    print("  - 可以运行所有功能")
    print("  - 执行: python test_full_optimization.py")
elif status == "good":
    print("  - 可以运行大部分功能")
    print("  - 执行: python test_full_optimization.py")
    if not tf_available:
        print("  - 可选: 安装 TensorFlow (需要 Python 3.9-3.12)")
elif status == "bad":
    print("  - 请先安装深度学习框架:")
    print("    pip install torch")
    print("  - 或参考: TENSORFLOW_SETUP_GUIDE.md")

print("\n" + "=" * 60)
