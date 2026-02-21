# 量化交易系统 - 拷贝安装指南

## 📦 系统包信息

**文件名**: `quant_trading_system_20260208_162203.tar.gz`
**文件大小**: 1000KB (约1MB)
**创建时间**: 2026-02-08 16:22:03
**位置**: `C:\Users\55155\quant_trading_system_20260208_162203.tar.gz`

---

## 🚀 快速安装步骤

### 步骤1: 拷贝文件到目标主机

**方法A: U盘拷贝**
```
1. 将 quant_trading_system_20260208_162203.tar.gz 复制到U盘
2. 插入目标主机
3. 复制到目标主机的 /home/user/ 目录
```

**方法B: 网络传输**
```bash
# 使用SCP (如果两台机器在同一网络)
scp C:\Users\55155\quant_trading_system_20260208_162203.tar.gz user@target_host:/home/user/

# 或使用SFTP、FTP等工具
```

**方法C: 云盘中转**
```
1. 上传到百度网盘/阿里云盘等
2. 在目标主机下载
3. 解压使用
```

---

### 步骤2: 在目标主机上解压

```bash
# 登录目标主机
ssh user@target_host

# 进入存放目录
cd /home/user

# 解压文件
tar -xzf quant_trading_system_20260208_162203.tar.gz

# 进入系统目录
cd quant_trading_pdf

# 查看文件
ls -la
```

**预期输出**:
```
total 256
drwxr-xr-x  5 user user  4096 Feb  8 16:22 .
drwxr-xr-x  3 user user  4096 Feb  8 16:22 ..
-rw-r--r--  1 user user 12345 Feb  8 16:22 main.py
-rw-r--r--  1 user user  8901 Feb  8 16:22 config.py
-rw-r--r--  1 user user  1234 Feb  8 16:22 requirements.txt
-rwxr-xr-x  1 user user  5678 Feb  8 16:22 deploy.sh
drwxr-xr-x  2 user user  4096 Feb  8 16:22 data
drwxr-xr-x  2 user user  4096 Feb  8 16:22 logs
drwxr-xr-x  2 user user  4096 Feb  8 16:22 reports
... (更多文件)
```

---

### 步骤3: 运行自动部署脚本

```bash
# 确保在 quant_trading_pdf 目录中
cd /home/user/quant_trading_pdf

# 给部署脚本执行权限
chmod +x deploy.sh

# 运行部署脚本
./deploy.sh
```

**部署脚本会自动**:
- ✅ 检查Python环境
- ✅ 创建虚拟环境
- ✅ 安装所有依赖
- ✅ 创建必要目录
- ✅ 生成启动脚本
- ✅ 创建systemd服务文件

**预期输出**:
```
==========================================
量化交易系统 - 快速部署脚本
==========================================

[INFO] 步骤1: 检查Python环境...
[OK] Python已安装: 3.9.x

[INFO] 步骤2: 创建项目目录...
[OK] 目录已创建

[INFO] 步骤3: 创建Python虚拟环境...
[OK] 虚拟环境已创建

[INFO] 步骤4: 安装Python依赖包...
[OK] 依赖包已安装

[INFO] 步骤5: 创建必要目录...
[OK] 目录结构已创建

[INFO] 步骤6: 检查配置文件...
[OK] config.py已存在
[OK] WECHAT_SENDKEY已配置

[INFO] 步骤7: 测试模块导入...
[OK] backtrader导入成功
[OK] pandas导入成功
[OK] numpy导入成功
[OK] main模块导入成功

[INFO] 步骤8: 创建systemd服务文件...
[OK] 服务文件已创建

[INFO] 步骤9: 创建启动脚本...
[OK] 启动脚本已创建: start.sh

==========================================
[OK] 部署完成！
==========================================
```

---

### 步骤4: 测试系统

#### 4.1 测试微信通知
```bash
cd /home/user/quant_trading_pdf
source venv/bin/activate
python test_wechat_notification.py
```

**预期结果**: 微信收到4条测试消息

#### 4.2 测试回测功能
```bash
python main.py --mode backtest --symbol 510300 --strategy turtle --start-date 2025-01-01 --end-date 2025-12-31
```

**预期结果**: 生成回测报告

---

### 步骤5: 启动系统

#### 方法A: 前台运行（测试用）
```bash
cd /home/user/quant_trading_pdf
./start.sh
```

**按 Ctrl+C 停止**

#### 方法B: 后台运行（推荐）
```bash
cd /home/user/quant_trading_pdf
nohup ./start.sh > live_trading.log 2>&1 &

# 查看日志
tail -f live_trading.log

# 查看进程
ps aux | grep python | grep main.py

# 停止进程
./stop.sh
```

#### 方法C: systemd服务（最推荐）
```bash
# 安装服务
sudo cp /tmp/quant-trading.service /etc/systemd/system/
sudo systemctl daemon-reload

# 启动服务
sudo systemctl start quant-trading

# 设置开机自启
sudo systemctl enable quant-trading

# 查看状态
sudo systemctl status quant-trading

# 查看日志
sudo journalctl -u quant-trading -f

# 停止服务
sudo systemctl stop quant-trading

# 重启服务
sudo systemctl restart quant-trading
```

---

## 📋 系统包内容清单

### 核心程序文件
```
✅ main.py                          # 主程序入口
✅ config.py                        # 配置文件
✅ requirements.txt                 # Python依赖列表
✅ data_get.py                      # 数据获取模块
✅ strategy.py                      # 交易策略模块
✅ backtest.py                      # 回测模块
✅ optimize.py                      # 参数优化模块
✅ live_trading.py                  # 实盘交易模块
✅ risk_control.py                  # 风控模块
✅ market_style.py                  # 市场风格识别
✅ self_learning.py                 # 自学习优化
✅ notifier.py                      # 通知系统基类
✅ wechat_notifier.py              # 微信通知器
```

### 部署和测试文件
```
✅ deploy.sh                        # 自动部署脚本
✅ test_wechat_notification.py     # 微信通知测试
✅ verify_sz300502.py              # 股票验证脚本
✅ verify_300735.py                # 股票验证脚本
✅ compare_verifications.py        # 对比分析脚本
```

### 文档文件
```
✅ MIGRATION_GUIDE.md              # 迁移指南
✅ MIGRATION_CHECKLIST.md          # 迁移清单
✅ DUAL_SYSTEM_GUIDE.md            # 双系统运行指南
✅ WECHAT_NOTIFICATION_GUIDE.md    # 微信通知指南
✅ WECHAT_NOTIFICATION_SUMMARY.md  # 通知系统总结
✅ LIVE_MONITORING_STATUS.md       # 实盘监控状态
✅ DYNAMIC_STOPLOSS_SUMMARY.md     # 动态止损总结
✅ EXECUTIVE_SUMMARY.md            # 执行摘要
✅ FILE_INVENTORY.md               # 文件清单
✅ COPY_INSTALL_GUIDE.md           # 本文档
```

### 数据和报告目录
```
📁 data/                           # 数据目录
📁 logs/                           # 日志目录
📁 reports/                        # 报告目录
📁 docs/                           # 文档目录
```

---

## ⚙️ 系统要求

### 目标主机要求

**操作系统**:
- Ubuntu 20.04+ (推荐)
- CentOS 7+
- Debian 10+
- 其他Linux发行版

**硬件要求**:
- CPU: 2核心以上
- 内存: 4GB以上 (推荐8GB)
- 磁盘: 20GB以上可用空间
- 网络: 稳定的互联网连接

**软件要求**:
- Python 3.8+ (推荐3.9或3.10)
- pip (Python包管理器)
- tar (解压工具，通常已安装)

---

## 🔧 配置说明

### 必须配置的项目

打开 `config.py` 文件，确认以下配置：

```python
# 1. 微信通知配置 (必须)
WECHAT_SENDKEY = 'SCT313639TAqCViEgiZgkhJxDPhzuHsSZm'  # 您的SendKey

# 2. 路径配置 (根据目标主机调整)
DATA_DIR = '/home/user/quant_trading_pdf/data'
LOG_DIR = '/home/user/quant_trading_pdf/logs'
REPORT_DIR = '/home/user/quant_trading_pdf/reports'

# 3. 通知配置 (可选)
ENABLE_NOTIFICATIONS = True
NOTIFY_ON_TRADE = True
NOTIFY_ON_RISK_WARNING = True
NOTIFY_ON_RISK_CRITICAL = True
```

---

## ✅ 验证清单

### 部署验证
- [ ] 文件已成功拷贝到目标主机
- [ ] 文件已成功解压
- [ ] deploy.sh已成功执行
- [ ] 虚拟环境已创建
- [ ] 依赖包已安装

### 功能验证
- [ ] 微信通知测试通过
- [ ] 回测功能正常
- [ ] 实盘监控启动成功
- [ ] 日志正常输出

### 运行验证
- [ ] 系统在后台运行
- [ ] systemd服务正常 (如使用)
- [ ] 微信通知正常接收
- [ ] 无错误日志

---

## 🚨 常见问题

### Q1: Python版本不符合要求？

**解决方案**:
```bash
# Ubuntu/Debian
sudo apt update
sudo apt install python3.9 python3.9-venv python3-pip -y

# CentOS/RHEL
sudo yum install python39 python39-pip -y
```

### Q2: 依赖安装失败？

**解决方案**:
```bash
# 使用国内镜像
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 或单独安装
pip install backtrader pandas numpy matplotlib akshare requests
```

### Q3: 权限错误？

**解决方案**:
```bash
# 修改所有者
sudo chown -R $USER:$USER /home/user/quant_trading_pdf

# 修改权限
chmod -R 755 /home/user/quant_trading_pdf
chmod +x deploy.sh start.sh stop.sh monitor.sh
```

### Q4: 微信通知不工作？

**解决方案**:
1. 检查 `config.py` 中的 `WECHAT_SENDKEY`
2. 运行测试: `python test_wechat_notification.py`
3. 检查网络: `ping sctapi.ftqq.com`
4. 查看日志: `tail -f logs/trading.log`

### Q5: 系统无法启动？

**解决方案**:
```bash
# 检查Python版本
python3 --version

# 检查依赖
pip list | grep backtrader

# 查看详细错误
python main.py --mode live --simulation --symbol 510300 --strategy turtle

# 查看日志
tail -f logs/trading.log
```

---

## 📞 获取帮助

### 查看文档
- `MIGRATION_GUIDE.md` - 完整迁移指南
- `MIGRATION_CHECKLIST.md` - 快速操作清单
- `WECHAT_NOTIFICATION_GUIDE.md` - 微信通知使用指南

### 查看日志
```bash
# 系统日志
tail -f logs/trading.log

# systemd日志
sudo journalctl -u quant-trading -f

# 后台运行日志
tail -f live_trading.log
```

### 常用命令
```bash
# 查看系统状态
sudo systemctl status quant-trading

# 查看进程
ps aux | grep python | grep main.py

# 查看资源使用
top -p $(pgrep -f main.py)

# 重启系统
sudo systemctl restart quant-trading
```

---

## 🎯 下一步

安装完成后：

1. **测试验证** - 确保所有功能正常
2. **配置监控** - 设置定时监控脚本
3. **配置备份** - 设置定期备份
4. **观察运行** - 观察1-2周，调整参数
5. **切换真实** - 如需要，切换到真实交易模式

---

## 📊 系统架构

```
目标主机
├── /home/user/quant_trading_pdf/
│   ├── venv/                      # Python虚拟环境
│   ├── main.py                    # 主程序
│   ├── config.py                  # 配置文件
│   ├── *.py                       # 其他Python模块
│   ├── data/                      # 数据目录
│   ├── logs/                      # 日志目录
│   ├── reports/                   # 报告目录
│   ├── start.sh                   # 启动脚本
│   ├── stop.sh                    # 停止脚本
│   └── monitor.sh                 # 监控脚本
└── /etc/systemd/system/
    └── quant-trading.service      # systemd服务文件
```

---

**安装包已准备就绪！**

文件位置: `C:\Users\55155\quant_trading_system_20260208_162203.tar.gz`
文件大小: 1000KB (约1MB)

您现在可以将此文件拷贝到目标主机并按照本指南进行安装。

**祝您部署顺利！** 🚀
