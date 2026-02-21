# TensorFlow 环境配置指南

## 问题说明

当前 Python 版本是 **3.14.3**，但 TensorFlow 只支持 **Python 3.9-3.12**。

## 解决方案

### 方案1: 使用 PyTorch (推荐 - 已自动配置)

✓ **PyTorch 已安装并可用**

代码已自动适配，可以直接使用 PyTorch 运行所有深度学习功能。无需额外操作。

```bash
# 直接运行即可
python test_full_optimization.py
```

### 方案2: 安装 TensorFlow (需要兼容的 Python 版本)

#### 选项 A: 使用 Conda 创建 Python 3.11 环境

1. 安装 Anaconda 或 Miniconda
   - 下载地址: https://www.anaconda.com/download

2. 创建新环境:
```bash
conda create -n quant_tf python=3.11 -y
conda activate quant_tf
```

3. 安装依赖:
```bash
pip install tensorflow torch pandas numpy scikit-learn akshare tushare matplotlib
```

4. 使用环境:
```bash
# 激活环境
conda activate quant_tf

# 运行脚本
python test_full_optimization.py

# 退出环境
conda deactivate
```

#### 选项 B: 使用 Python 虚拟环境

如果你有 Python 3.9-3.12 的安装:

```bash
# 使用 Python 3.11 创建虚拟环境
py -3.11 -m venv venv_tf

# 激活虚拟环境
venv_tf\Scripts\activate

# 安装依赖
pip install tensorflow torch pandas numpy scikit-learn

# 运行脚本
python test_full_optimization.py
```

## 当前状态

- ✓ PyTorch 2.10.0+cpu 已安装
- ✗ TensorFlow 未安装 (Python 版本不兼容)
- ✓ 代码已自动适配，可使用 PyTorch

## 自动适配说明

项目已添加以下文件实现自动适配:

1. **dl_framework_adapter.py** - 深度学习框架适配器
   - 自动检测可用框架
   - 提供统一接口

2. **fix_tensorflow_env.py** - 环境检查和修复脚本
   - 检查 Python 版本
   - 检测已安装框架
   - 提供安装建议

3. **deep_learning_models.py** (已修改)
   - 优先尝试 TensorFlow
   - 自动回退到 PyTorch
   - 不再显示错误提示

## 快速开始

### 使用 PyTorch (当前配置)

```bash
cd C:\Users\55155\quant_trading_pdf\src\lastcode

# 检查环境
python dl_framework_adapter.py

# 运行完整测试
python test_full_optimization.py
```

### 使用 TensorFlow (需要创建新环境)

```bash
# 1. 创建 Conda 环境
conda create -n quant_tf python=3.11 -y
conda activate quant_tf

# 2. 安装依赖
pip install tensorflow torch pandas numpy scikit-learn akshare tushare matplotlib

# 3. 运行测试
cd C:\Users\55155\quant_trading_pdf\src\lastcode
python test_full_optimization.py
```

## 常见问题

### Q: 为什么不能直接安装 TensorFlow?
A: TensorFlow 不支持 Python 3.14，需要 Python 3.9-3.12。

### Q: PyTorch 和 TensorFlow 有什么区别?
A: 两者功能相似，PyTorch 更灵活，TensorFlow 更成熟。本项目已适配两者。

### Q: 我应该使用哪个?
A:
- 如果不想创建新环境: 使用 PyTorch (已安装)
- 如果需要 TensorFlow 特定功能: 创建 Python 3.11 环境

### Q: 代码会自动选择框架吗?
A: 是的，代码会自动检测并使用可用的框架。

## 验证安装

运行以下命令检查环境:

```bash
python dl_framework_adapter.py
```

输出示例:
```
============================================================
深度学习框架检测
============================================================

TensorFlow 可用: False
PyTorch 可用: True
首选框架: pytorch
计算设备: cpu

============================================================
建议:
============================================================

✓ PyTorch 已安装，可以正常使用
✗ TensorFlow 未安装
```

## 总结

**推荐方案**: 直接使用 PyTorch，无需额外配置。

如果确实需要 TensorFlow，请创建 Python 3.11 的 Conda 环境。
