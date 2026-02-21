# 目标主机软件安装清单

## 必须安装的软件

### 1. Python 3.8+ (必需)

**推荐版本**: Python 3.9 或 3.10

**Ubuntu/Debian 安装**:
```bash
sudo apt update
sudo apt install python3.9 python3.9-venv python3-pip -y
```

**CentOS/RHEL 安装**:
```bash
sudo yum install python39 python39-pip -y
```

**验证安装**:
```bash
python3 --version
# 应显示: Python 3.9.x 或更高版本
```

---

### 2. pip (Python包管理器) (必需)

通常随Python一起安装，如果没有：

```bash
# Ubuntu/Debian
sudo apt install python3-pip -y

# CentOS/RHEL
sudo yum install python3-pip -y
```

**验证安装**:
```bash
pip3 --version
# 应显示: pip 21.x 或更高版本
```

---

### 3. tar (解压工具) (必需)

通常系统已预装，如果没有：

```bash
# Ubuntu/Debian
sudo apt install tar -y

# CentOS/RHEL
sudo yum install tar -y
```

**验证安装**:
```bash
tar --version
```

---

## 可选但推荐的软件

### 4. Git (可选，用于版本控制)

```bash
# Ubuntu/Debian
sudo apt install git -y

# CentOS/RHEL
sudo yum install git -y
```

**验证安装**:
```bash
git --version
```

---

### 5. screen 或 tmux (可选，用于后台运行)

**screen**:
```bash
# Ubuntu/Debian
sudo apt install screen -y

# CentOS/RHEL
sudo yum install screen -y
```

**tmux**:
```bash
# Ubuntu/Debian
sudo apt install tmux -y

# CentOS/RHEL
sudo yum install tmux -y
```

---

### 6. systemd (可选，用于服务管理)

现代Linux系统通常已预装systemd，无需额外安装。

**验证**:
```bash
systemctl --version
```

---

## Python依赖包 (自动安装)

以下Python包会通过 `deploy.sh` 自动安装，**无需手动安装**：

- backtrader (回测框架)
- pandas (数据处理)
- numpy (数值计算)
- matplotlib (图表绘制)
- akshare (数据获取)
- requests (HTTP请求)
- tushare (可选，数据源)

---

## 完整安装脚本

### 方案1: Ubuntu/Debian 一键安装

```bash
#!/bin/bash
# 更新系统
sudo apt update

# 安装所有必需软件
sudo apt install -y \
    python3.9 \
    python3.9-venv \
    python3-pip \
    tar \
    git \
    screen

# 验证安装
echo "=== 验证安装 ==="
python3 --version
pip3 --version
tar --version
git --version
screen --version

echo "=== 安装完成 ==="
```

**使用方法**:
```bash
# 保存为 install_requirements.sh
chmod +x install_requirements.sh
./install_requirements.sh
```

---

### 方案2: CentOS/RHEL 一键安装

```bash
#!/bin/bash
# 更新系统
sudo yum update -y

# 安装所有必需软件
sudo yum install -y \
    python39 \
    python39-pip \
    tar \
    git \
    screen

# 验证安装
echo "=== 验证安装 ==="
python3 --version
pip3 --version
tar --version
git --version
screen --version

echo "=== 安装完成 ==="
```

---

## 最小化安装 (仅必需软件)

如果只想安装最基本的软件：

```bash
# Ubuntu/Debian
sudo apt update
sudo apt install python3.9 python3.9-venv python3-pip tar -y

# CentOS/RHEL
sudo yum update -y
sudo yum install python39 python39-pip tar -y
```

---

## 安装验证清单

安装完成后，运行以下命令验证：

```bash
# 1. 检查Python
python3 --version
# 预期: Python 3.8.x 或更高

# 2. 检查pip
pip3 --version
# 预期: pip 20.x 或更高

# 3. 检查tar
tar --version
# 预期: tar (GNU tar) 1.x 或更高

# 4. 检查Git (可选)
git --version
# 预期: git version 2.x

# 5. 检查screen (可选)
screen --version
# 预期: Screen version 4.x
```

---

## 系统要求总结

### 操作系统
- ✅ Ubuntu 20.04+ (推荐)
- ✅ Ubuntu 22.04 LTS (最推荐)
- ✅ Debian 10+
- ✅ CentOS 7+
- ✅ CentOS 8 / Rocky Linux 8
- ✅ 其他主流Linux发行版

### 硬件要求
- **CPU**: 2核心以上
- **内存**: 4GB以上 (推荐8GB)
- **磁盘**: 20GB以上可用空间
- **网络**: 稳定的互联网连接

### 软件要求
- **必需**: Python 3.8+, pip, tar
- **推荐**: Git, screen/tmux, systemd

---

## 安装后的下一步

1. **解压系统包**:
   ```bash
   tar -xzf quant_trading_system_20260208_162203.tar.gz
   cd quant_trading_pdf
   ```

2. **运行部署脚本**:
   ```bash
   chmod +x deploy.sh
   ./deploy.sh
   ```

3. **部署脚本会自动**:
   - 创建Python虚拟环境
   - 安装所有Python依赖包
   - 创建必要目录
   - 生成启动脚本

---

## 常见问题

### Q1: 如何选择Python版本？

**推荐**: Python 3.9 或 3.10
- Python 3.8: 最低要求，可用
- Python 3.9: 推荐，稳定
- Python 3.10: 推荐，性能更好
- Python 3.11+: 可用，但部分包可能不兼容

### Q2: 需要root权限吗？

**安装系统软件**: 需要sudo权限
**运行交易系统**: 不需要root权限

### Q3: 可以在Windows服务器上运行吗？

**可以**，但推荐Linux：
- Windows Server 2016+
- 需要安装Python for Windows
- 部分脚本需要修改

### Q4: 需要安装数据库吗？

**不需要**，系统使用CSV文件存储数据。

如需要，可选安装：
- MySQL (可选)
- PostgreSQL (可选)
- Redis (可选，用于缓存)

### Q5: 需要安装Web服务器吗？

**不需要**，系统是命令行程序。

如需Web界面，可选安装：
- Nginx (可选)
- Apache (可选)

---

## 快速安装命令

### Ubuntu 22.04 (推荐)
```bash
sudo apt update && sudo apt install -y python3.9 python3.9-venv python3-pip tar git screen
```

### CentOS 8 / Rocky Linux 8
```bash
sudo yum update -y && sudo yum install -y python39 python39-pip tar git screen
```

### 最小化安装 (仅必需)
```bash
# Ubuntu
sudo apt update && sudo apt install -y python3.9 python3.9-venv python3-pip tar

# CentOS
sudo yum update -y && sudo yum install -y python39 python39-pip tar
```

---

## 总结

### 必须安装 (3个)
1. ✅ Python 3.8+ (推荐3.9或3.10)
2. ✅ pip (Python包管理器)
3. ✅ tar (解压工具)

### 推荐安装 (3个)
4. ⭕ Git (版本控制)
5. ⭕ screen 或 tmux (后台运行)
6. ⭕ systemd (服务管理，通常已预装)

### 自动安装 (无需手动)
- 所有Python依赖包会通过 `deploy.sh` 自动安装

---

**安装这些软件后，您就可以部署量化交易系统了！**

使用一键安装脚本或手动安装，然后运行 `./deploy.sh` 即可完成部署。
