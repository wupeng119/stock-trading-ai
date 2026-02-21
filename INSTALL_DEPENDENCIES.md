# 📦 依赖库安装指南

## ⚠️ 检测到缺少依赖

您的系统缺少以下依赖库：
- ❌ pandas
- ❌ numpy
- ❌ matplotlib
- ❌ backtrader
- ❌ akshare
- ❌ scikit-learn

**不用担心！按照以下步骤即可快速安装。**

---

## 🚀 快速安装（推荐）

### 方法1: 一键安装（最简单）

打开命令提示符（Win + R，输入 cmd），然后运行：

```cmd
cd C:\Users\55155\quant_trading_pdf
pip install -r requirements.txt
```

**预计时间**: 3-5分钟

---

### 方法2: 使用国内镜像（更快）

如果上面的方法很慢，使用清华大学镜像：

```cmd
cd C:\Users\55155\quant_trading_pdf
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

**预计时间**: 1-2分钟

---

## 📋 详细安装步骤

### 步骤1: 打开命令提示符

1. 按 `Win + R` 键
2. 输入 `cmd`
3. 按回车

### 步骤2: 进入项目目录

```cmd
cd C:\Users\55155\quant_trading_pdf
```

### 步骤3: 检查Python和pip

```cmd
python --version
pip --version
```

如果显示版本号，说明Python和pip已安装。

### 步骤4: 升级pip（推荐）

```cmd
python -m pip install --upgrade pip
```

### 步骤5: 安装依赖

**选项A: 标准安装**
```cmd
pip install -r requirements.txt
```

**选项B: 使用国内镜像（推荐）**
```cmd
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### 步骤6: 验证安装

```cmd
python test_system.py
```

如果看到 "✓ 系统测试通过"，说明安装成功！

---

## 🔧 逐个安装（备选方案）

如果批量安装失败，可以逐个安装：

```cmd
pip install pandas
pip install numpy
pip install matplotlib
pip install backtrader
pip install akshare
pip install scikit-learn
pip install scipy
pip install openpyxl
pip install tqdm
pip install seaborn
```

或使用国内镜像：

```cmd
pip install pandas -i https://pypi.tuna.tsinghua.edu.cn/simple
pip install numpy -i https://pypi.tuna.tsinghua.edu.cn/simple
pip install matplotlib -i https://pypi.tuna.tsinghua.edu.cn/simple
pip install backtrader -i https://pypi.tuna.tsinghua.edu.cn/simple
pip install akshare -i https://pypi.tuna.tsinghua.edu.cn/simple
pip install scikit-learn -i https://pypi.tuna.tsinghua.edu.cn/simple
pip install scipy -i https://pypi.tuna.tsinghua.edu.cn/simple
pip install openpyxl -i https://pypi.tuna.tsinghua.edu.cn/simple
pip install tqdm -i https://pypi.tuna.tsinghua.edu.cn/simple
pip install seaborn -i https://pypi.tuna.tsinghua.edu.cn/simple
```

---

## ❓ 常见问题

### Q1: 提示"pip不是内部或外部命令"

**解决方法**:
```cmd
python -m pip install -r requirements.txt
```

### Q2: 提示"权限不足"或"Access Denied"

**解决方法**:
1. 以管理员身份运行命令提示符
2. 或使用 `--user` 参数：
```cmd
pip install -r requirements.txt --user
```

### Q3: 安装很慢或超时

**解决方法**: 使用国内镜像
```cmd
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### Q4: TA-Lib安装失败

**解决方法**:
- TA-Lib不是必需的，可以跳过
- 系统会自动使用pandas替代
- 不影响任何功能

如果想安装TA-Lib：
1. 访问: https://www.lfd.uci.edu/~gohlke/pythonlibs/#ta-lib
2. 下载对应Python版本的whl文件
3. 运行: `pip install TA_Lib-xxx.whl`

### Q5: 某个库安装失败

**解决方法**: 跳过该库，继续安装其他库
```cmd
# 例如，如果scipy安装失败
pip install pandas numpy matplotlib backtrader akshare scikit-learn openpyxl tqdm seaborn
```

---

## ✅ 验证安装

安装完成后，运行以下命令验证：

```cmd
python -c "import pandas; print('pandas:', pandas.__version__)"
python -c "import numpy; print('numpy:', numpy.__version__)"
python -c "import matplotlib; print('matplotlib:', matplotlib.__version__)"
python -c "import backtrader; print('backtrader: OK')"
python -c "import akshare; print('akshare:', akshare.__version__)"
python -c "import sklearn; print('scikit-learn:', sklearn.__version__)"
```

如果都没有报错，说明安装成功！

---

## 🎯 安装成功后

### 运行系统测试

```cmd
python test_system.py
```

### 开始回测

```cmd
python main.py --mode backtest
```

### 或使用启动脚本

```cmd
run_guide.bat
```

---

## 📊 预期安装时间

| 方法 | 预计时间 |
|------|---------|
| 标准安装 | 3-5分钟 |
| 国内镜像 | 1-2分钟 |
| 逐个安装 | 5-10分钟 |

---

## 💡 安装技巧

### 1. 使用虚拟环境（可选）

```cmd
# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 使用完后退出
deactivate
```

### 2. 查看已安装的库

```cmd
pip list
```

### 3. 更新所有库

```cmd
pip install --upgrade -r requirements.txt
```

### 4. 卸载库

```cmd
pip uninstall 库名
```

---

## 🆘 仍然遇到问题？

### 方案1: 使用Anaconda

1. 下载Anaconda: https://www.anaconda.com/download
2. 安装后打开Anaconda Prompt
3. 运行安装命令

### 方案2: 检查Python版本

```cmd
python --version
```

确保Python版本 >= 3.8

### 方案3: 重新安装Python

1. 卸载当前Python
2. 访问: https://www.python.org/downloads/
3. 下载最新版本
4. 安装时勾选 "Add Python to PATH"

---

## 📞 获取帮助

如果以上方法都不行，请：

1. 查看错误信息
2. 复制完整的错误消息
3. 查看 TROUBLESHOOTING.md

---

**祝您安装顺利！** 🎉

安装完成后，就可以开始使用量化交易系统了！
