# TensorFlow 安装指南

**检查日期**: 2026-02-11
**当前环境**: Python 3.14.3
**问题**: TensorFlow不支持Python 3.14

---

## 🔍 问题诊断

### 当前环境
```
Python版本: 3.14.3
pip版本: 26.0.1
操作系统: Windows
```

### 检查结果
```bash
$ python -m pip install tensorflow
ERROR: Could not find a version that satisfies the requirement tensorflow
ERROR: No matching distribution found for tensorflow
```

### 根本原因
**TensorFlow目前不支持Python 3.14** ❌

根据搜索结果，TensorFlow对Python版本有严格要求，通常支持Python 3.8-3.11，最新版本可能支持到3.12，但**不支持3.14**。

---

## 💡 解决方案

### 方案1: 使用虚拟环境安装兼容的Python版本 (推荐) ⭐

#### 步骤1: 安装Python 3.11

```bash
# 下载Python 3.11
# 访问: https://www.python.org/downloads/
# 选择: Python 3.11.x (最新稳定版)
```

#### 步骤2: 创建虚拟环境

```bash
# 使用Python 3.11创建虚拟环境
py -3.11 -m venv venv_tf

# 激活虚拟环境 (Windows)
venv_tf\Scripts\activate

# 激活虚拟环境 (Linux/Mac)
source venv_tf/bin/activate
```

#### 步骤3: 安装TensorFlow

```bash
# 升级pip
python -m pip install --upgrade pip

# 安装TensorFlow (CPU版本)
pip install tensorflow

# 或安装GPU版本 (需要CUDA)
pip install tensorflow[and-cuda]
```

#### 步骤4: 验证安装

```bash
python -c "import tensorflow as tf; print(f'TensorFlow version: {tf.__version__}')"
```

---

### 方案2: 使用Conda环境 (推荐) ⭐⭐

```bash
# 创建conda环境 (Python 3.11)
conda create -n tf_env python=3.11

# 激活环境
conda activate tf_env

# 安装TensorFlow
conda install tensorflow

# 或使用pip
pip install tensorflow
```

---

### 方案3: 使用Docker容器

```bash
# 拉取TensorFlow官方镜像
docker pull tensorflow/tensorflow:latest

# 运行容器
docker run -it --rm tensorflow/tensorflow:latest python

# 在容器中测试
>>> import tensorflow as tf
>>> print(tf.__version__)
```

---

### 方案4: 降级Python (不推荐)

如果必须在系统级别使用TensorFlow，可以考虑降级Python：

```bash
# 卸载Python 3.14
# 安装Python 3.11

# 重新安装依赖
pip install tensorflow
```

⚠️ **警告**: 降级可能影响其他依赖Python 3.14的项目

---

## 📋 TensorFlow版本兼容性

| TensorFlow版本 | Python版本支持 | 发布日期 |
|---------------|---------------|----------|
| TensorFlow 2.16 | 3.9-3.12 | 2024 |
| TensorFlow 2.15 | 3.9-3.11 | 2023 |
| TensorFlow 2.14 | 3.9-3.11 | 2023 |
| TensorFlow 2.13 | 3.8-3.11 | 2023 |
| TensorFlow 2.12 | 3.8-3.11 | 2023 |

**最新支持**: Python 3.12 (TensorFlow 2.16+)
**不支持**: Python 3.13, 3.14

---

## 🎯 推荐方案

### 对于量化交易项目

**推荐使用方案1或方案2** - 创建独立的虚拟环境

#### 优点
- ✅ 不影响现有Python 3.14环境
- ✅ 可以同时维护多个Python版本
- ✅ 项目隔离，依赖管理清晰
- ✅ 易于切换和测试

#### 实施步骤

```bash
# 1. 下载并安装Python 3.11
# https://www.python.org/downloads/release/python-3119/

# 2. 创建项目专用虚拟环境
cd C:\Users\55155\quant_trading_pdf
py -3.11 -m venv venv_ml

# 3. 激活虚拟环境
venv_ml\Scripts\activate

# 4. 安装所有ML依赖
pip install tensorflow
pip install torch torchvision torchaudio
pip install scikit-learn pandas numpy
pip install xgboost lightgbm

# 5. 验证安装
python test_models_1_5.py
```

---

## 🔧 快速安装脚本

创建 `install_tensorflow.bat`:

```batch
@echo off
echo ========================================
echo TensorFlow Installation Script
echo ========================================
echo.

echo Step 1: Check Python 3.11
py -3.11 --version
if errorlevel 1 (
    echo ERROR: Python 3.11 not found!
    echo Please install Python 3.11 from https://www.python.org/downloads/
    pause
    exit /b 1
)

echo.
echo Step 2: Create virtual environment
py -3.11 -m venv venv_ml

echo.
echo Step 3: Activate environment
call venv_ml\Scripts\activate

echo.
echo Step 4: Upgrade pip
python -m pip install --upgrade pip

echo.
echo Step 5: Install TensorFlow
pip install tensorflow

echo.
echo Step 6: Install other ML libraries
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu
pip install scikit-learn pandas numpy matplotlib
pip install xgboost lightgbm

echo.
echo Step 7: Verify installation
python -c "import tensorflow as tf; print(f'TensorFlow: {tf.__version__}')"
python -c "import torch; print(f'PyTorch: {torch.__version__}')"

echo.
echo ========================================
echo Installation Complete!
echo ========================================
echo.
echo To activate the environment in the future:
echo   venv_ml\Scripts\activate
echo.
pause
```

---

## 📦 替代方案: 使用PyTorch (已安装)

如果暂时不想安装TensorFlow，可以使用已安装的PyTorch：

### 当前可用
- ✅ **PyTorch 2.10.0+cpu** - 已安装
- ✅ **AttentionPredictor** - 使用PyTorch
- ✅ **LSTMTransformer** - 使用PyTorch
- ✅ **GraphNeuralNetwork** - 使用PyTorch
- ✅ **DeepRLTrader** - 使用PyTorch

### 需要TensorFlow
- ❌ **DeepLearningModels** - 专门使用TensorFlow/Keras

### 建议
可以先使用PyTorch模型进行开发和测试，等需要时再安装TensorFlow。

---

## 🚀 快速开始 (无需TensorFlow)

```python
# 使用PyTorch模型
from attention_predictor import AttentionPredictor
from src.models.lstm_transformer import LSTMTransformerModel

# 这些模型已经可用，无需TensorFlow
predictor = AttentionPredictor(input_dim=31)
model = LSTMTransformerModel(input_dim=31, d_model=128, num_heads=8, num_layers=4)
```

---

## 📚 参考资源

### 官方文档
- [TensorFlow Installation Guide](https://www.tensorflow.org/install)
- [TensorFlow Version Compatibility](https://www.tensorflow.org/install/source#tested_build_configurations)
- [Python Virtual Environments](https://docs.python.org/3/tutorial/venv.html)

### 相关链接
- [TensorFlow Python 3.14 Compatibility Issue](https://eitca.org/artificial-intelligence/eitc-ai-gcml-google-cloud-machine-learning/further-steps-in-machine-learning/working-with-jupyter/how-do-you-install-tensorflow-easily-it-does-not-support-python-3-14/)
- [TensorFlow GitHub Issues](https://github.com/tensorflow/tensorflow/issues)

---

## ❓ 常见问题

### Q1: 为什么TensorFlow不支持Python 3.14?
**A**: TensorFlow需要时间来适配新的Python版本。通常新Python版本发布后，需要几个月到一年的时间才能得到支持。

### Q2: 我必须降级Python吗?
**A**: 不需要。使用虚拟环境可以同时维护多个Python版本。

### Q3: 虚拟环境会影响性能吗?
**A**: 不会。虚拟环境只是隔离依赖，不影响运行性能。

### Q4: 可以用PyTorch替代TensorFlow吗?
**A**: 可以。项目中大部分模型已经使用PyTorch，只有DeepLearningModels需要TensorFlow。

### Q5: 安装需要多长时间?
**A**:
- 下载Python 3.11: 5-10分钟
- 创建虚拟环境: 1分钟
- 安装TensorFlow: 5-10分钟
- 总计: 约15-20分钟

---

## ✅ 下一步行动

### 立即行动
1. ⬜ 下载并安装Python 3.11
2. ⬜ 创建虚拟环境
3. ⬜ 安装TensorFlow
4. ⬜ 运行测试验证

### 可选行动
1. ⬜ 安装XGBoost和LightGBM
2. ⬜ 配置GPU支持 (如果有NVIDIA显卡)
3. ⬜ 设置IDE使用虚拟环境

---

**文档生成时间**: 2026-02-11 04:15
**状态**: 待安装
**优先级**: 中等 (4个模型已可用，1个需要TensorFlow)

---

*本指南由Claude Code生成*
*智能量化交易系统 v3.2.1*
