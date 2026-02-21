# 量化交易系统迁移指南

## 概述

本指南将帮助您将量化交易系统从当前环境迁移到新的服务器，确保系统能够正常运行。

**当前系统位置**: `C:\Users\55155\quant_trading_pdf\`
**目标**: 迁移到大型服务器

---

## 迁移前准备

### 1. 检查目标服务器环境

**操作系统要求**:
- ✅ Linux (推荐: Ubuntu 20.04+, CentOS 7+)
- ✅ Windows Server 2016+
- ✅ macOS 10.15+

**硬件要求**:
- CPU: 2核心以上
- 内存: 4GB以上 (推荐8GB)
- 磁盘: 20GB以上可用空间
- 网络: 稳定的互联网连接

**软件要求**:
- Python 3.8+ (推荐3.9或3.10)
- pip (Python包管理器)
- git (可选，用于版本控制)

---

## 迁移步骤

### 步骤1: 打包当前系统

#### 1.1 停止正在运行的服务

```bash
# 如果系统正在运行，先停止
# 任务ID: bbecbb4
# 使用Ctrl+C或TaskStop停止
```

#### 1.2 创建项目文件列表

**核心文件**:
```
quant_trading_pdf/
├── main.py                          # 主程序入口
├── config.py                        # 配置文件 ⚠️ 包含敏感信息
├── requirements.txt                 # Python依赖
├── data_get.py                      # 数据获取模块
├── strategy.py                      # 交易策略模块
├── backtest.py                      # 回测模块
├── optimize.py                      # 参数优化模块
├── live_trading.py                  # 实盘交易模块
├── risk_control.py                  # 风控模块
├── market_style.py                  # 市场风格识别
├── self_learning.py                 # 自学习优化
├── notifier.py                      # 通知系统基类
├── wechat_notifier.py              # 微信通知器
├── email_notifier.py               # 邮件通知器 (如果有)
├── test_wechat_notification.py     # 测试脚本
├── verify_sz300502.py              # 验证脚本
├── verify_300735.py                # 验证脚本
├── compare_verifications.py        # 对比分析脚本
├── data/                           # 数据目录
│   └── *.csv                       # 历史数据文件
├── logs/                           # 日志目录
│   └── *.log                       # 日志文件
├── reports/                        # 报告目录
│   └── *.html, *.png              # 回测报告和图表
└── docs/                           # 文档目录
    ├── *.md                        # 各种文档
    └── verification_comparison.png # 验证对比图表
```

#### 1.3 打包系统文件

**方法1: 使用压缩工具**

```bash
# Windows
cd C:\Users\55155
tar -czf quant_trading_system.tar.gz quant_trading_pdf/

# 或使用7-Zip
7z a quant_trading_system.7z quant_trading_pdf/
```

**方法2: 使用Git (推荐)**

```bash
cd C:\Users\55155\quant_trading_pdf

# 初始化Git仓库
git init

# 创建.gitignore文件
cat > .gitignore << EOF
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
env/
venv/
ENV/

# 数据和日志
data/*.csv
logs/*.log
*.db

# 临时文件
*.tmp
*.bak
.DS_Store

# 敏感信息 (需要单独处理)
config_local.py
.env
EOF

# 添加所有文件
git add .

# 提交
git commit -m "Initial commit: Quantitative Trading System"

# 推送到远程仓库 (可选)
# git remote add origin <your-repo-url>
# git push -u origin main
```

---

### 步骤2: 传输到目标服务器

#### 2.1 选择传输方式

**方法1: SCP (Linux/Mac)**

```bash
# 从本地传输到服务器
scp quant_trading_system.tar.gz user@server_ip:/home/user/

# 或传输整个目录
scp -r C:\Users\55155\quant_trading_pdf user@server_ip:/home/user/
```

**方法2: SFTP**

```bash
sftp user@server_ip
put quant_trading_system.tar.gz
exit
```

**方法3: Git Clone (如果使用Git)**

```bash
# 在目标服务器上
ssh user@server_ip
git clone <your-repo-url>
cd quant_trading_pdf
```

**方法4: 云存储 (适合大文件)**

```bash
# 上传到云存储 (阿里云OSS, 腾讯云COS, AWS S3等)
# 然后在服务器上下载
```

#### 2.2 解压文件

```bash
# 在目标服务器上
ssh user@server_ip
cd /home/user
tar -xzf quant_trading_system.tar.gz
cd quant_trading_pdf
```

---

### 步骤3: 配置目标服务器环境

#### 3.1 安装Python

**Ubuntu/Debian**:
```bash
sudo apt update
sudo apt install python3.9 python3.9-venv python3-pip -y
```

**CentOS/RHEL**:
```bash
sudo yum install python39 python39-pip -y
```

**验证安装**:
```bash
python3 --version
pip3 --version
```

#### 3.2 创建虚拟环境 (推荐)

```bash
cd /home/user/quant_trading_pdf

# 创建虚拟环境
python3 -m venv venv

# 激活虚拟环境
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate     # Windows
```

#### 3.3 安装依赖包

```bash
# 确保在虚拟环境中
pip install --upgrade pip

# 安装所有依赖
pip install -r requirements.txt

# 如果requirements.txt不存在，手动安装
pip install backtrader pandas numpy matplotlib akshare requests tushare
```

**验证安装**:
```bash
python -c "import backtrader; print('Backtrader:', backtrader.__version__)"
python -c "import pandas; print('Pandas:', pandas.__version__)"
python -c "import numpy; print('Numpy:', numpy.__version__)"
```

---

### 步骤4: 配置系统参数

#### 4.1 修改config.py

**重要配置项**:

```python
# ==================== 路径配置 ====================
# 根据服务器环境修改路径
DATA_DIR = '/home/user/quant_trading_pdf/data'
LOG_DIR = '/home/user/quant_trading_pdf/logs'
REPORT_DIR = '/home/user/quant_trading_pdf/reports'

# ==================== 通知配置 ====================
# 确保微信通知配置正确
WECHAT_SENDKEY = 'SCT313639TAqCViEgiZgkhJxDPhzuHsSZm'  # 您的SendKey

# ==================== 数据源配置 ====================
# 如果使用Tushare，需要配置token
TUSHARE_TOKEN = 'your_tushare_token'  # 如果使用

# ==================== 券商API配置 ====================
# 如果使用真实交易，需要配置券商API
BROKER_API = {
    'host': 'your_broker_host',
    'port': 'your_broker_port',
    'account': 'your_account',
    'password': 'your_password'
}
```

#### 4.2 创建必要的目录

```bash
cd /home/user/quant_trading_pdf

# 创建目录
mkdir -p data logs reports

# 设置权限
chmod 755 data logs reports
```

#### 4.3 配置环境变量 (可选)

```bash
# 编辑 ~/.bashrc 或 ~/.bash_profile
nano ~/.bashrc

# 添加以下内容
export QUANT_TRADING_HOME=/home/user/quant_trading_pdf
export PYTHONPATH=$QUANT_TRADING_HOME:$PYTHONPATH

# 保存并生效
source ~/.bashrc
```

---

### 步骤5: 测试系统

#### 5.1 测试基础功能

```bash
cd /home/user/quant_trading_pdf

# 激活虚拟环境
source venv/bin/activate

# 测试导入
python -c "import main; print('Main module OK')"
python -c "import config; print('Config OK')"
python -c "import strategy; print('Strategy OK')"
```

#### 5.2 测试微信通知

```bash
python test_wechat_notification.py
```

**预期结果**: 收到4条微信测试消息

#### 5.3 测试回测功能

```bash
python main.py --mode backtest --symbol 510300 --strategy turtle --start-date 2025-01-01 --end-date 2025-12-31
```

**预期结果**: 生成回测报告

#### 5.4 测试实盘监控 (模拟模式)

```bash
python main.py --mode live --simulation --symbol 510300 --strategy turtle
```

**预期结果**: 系统启动，微信通知系统初始化成功

---

### 步骤6: 配置后台运行

#### 6.1 使用nohup (简单方式)

```bash
# 后台运行
nohup python main.py --mode live --simulation --symbol 510300 --strategy turtle > live_trading.log 2>&1 &

# 查看进程
ps aux | grep python

# 查看日志
tail -f live_trading.log

# 停止进程
kill <PID>
```

#### 6.2 使用systemd (推荐)

创建服务文件:

```bash
sudo nano /etc/systemd/system/quant-trading.service
```

内容:

```ini
[Unit]
Description=Quantitative Trading System
After=network.target

[Service]
Type=simple
User=your_username
WorkingDirectory=/home/user/quant_trading_pdf
Environment="PATH=/home/user/quant_trading_pdf/venv/bin"
ExecStart=/home/user/quant_trading_pdf/venv/bin/python main.py --mode live --simulation --symbol 510300 --strategy turtle
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

启动服务:

```bash
# 重新加载systemd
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
```

#### 6.3 使用screen (灵活方式)

```bash
# 安装screen
sudo apt install screen -y

# 创建新会话
screen -S quant_trading

# 在screen中运行
cd /home/user/quant_trading_pdf
source venv/bin/activate
python main.py --mode live --simulation --symbol 510300 --strategy turtle

# 分离会话: Ctrl+A, 然后按D

# 重新连接
screen -r quant_trading

# 查看所有会话
screen -ls

# 终止会话
screen -X -S quant_trading quit
```

---

### 步骤7: 配置监控和告警

#### 7.1 配置日志轮转

```bash
sudo nano /etc/logrotate.d/quant-trading
```

内容:

```
/home/user/quant_trading_pdf/logs/*.log {
    daily
    rotate 30
    compress
    delaycompress
    notifempty
    create 0644 your_username your_username
    sharedscripts
    postrotate
        systemctl reload quant-trading > /dev/null 2>&1 || true
    endscript
}
```

#### 7.2 配置系统监控

创建监控脚本:

```bash
nano /home/user/quant_trading_pdf/monitor.sh
```

内容:

```bash
#!/bin/bash

# 检查进程是否运行
if ! pgrep -f "main.py" > /dev/null; then
    echo "$(date): Quant Trading System is not running!" >> /home/user/quant_trading_pdf/logs/monitor.log
    # 重启服务
    systemctl restart quant-trading
fi

# 检查磁盘空间
DISK_USAGE=$(df -h /home/user/quant_trading_pdf | awk 'NR==2 {print $5}' | sed 's/%//')
if [ $DISK_USAGE -gt 80 ]; then
    echo "$(date): Disk usage is above 80%!" >> /home/user/quant_trading_pdf/logs/monitor.log
fi

# 检查内存使用
MEM_USAGE=$(free | awk 'NR==2 {printf "%.0f", $3/$2*100}')
if [ $MEM_USAGE -gt 80 ]; then
    echo "$(date): Memory usage is above 80%!" >> /home/user/quant_trading_pdf/logs/monitor.log
fi
```

设置定时任务:

```bash
chmod +x /home/user/quant_trading_pdf/monitor.sh

# 编辑crontab
crontab -e

# 添加: 每5分钟检查一次
*/5 * * * * /home/user/quant_trading_pdf/monitor.sh
```

---

## 迁移检查清单

### 文件迁移
- [ ] 所有Python源代码文件
- [ ] config.py配置文件
- [ ] requirements.txt依赖文件
- [ ] 历史数据文件 (data/)
- [ ] 文档文件 (docs/)
- [ ] 测试脚本

### 环境配置
- [ ] Python 3.8+已安装
- [ ] 虚拟环境已创建
- [ ] 所有依赖包已安装
- [ ] 目录权限正确

### 系统配置
- [ ] config.py路径已更新
- [ ] 微信通知SendKey已配置
- [ ] 数据源API已配置 (如需要)
- [ ] 券商API已配置 (如需要)

### 功能测试
- [ ] 基础模块导入测试通过
- [ ] 微信通知测试通过
- [ ] 回测功能测试通过
- [ ] 实盘监控测试通过

### 后台运行
- [ ] 后台运行方式已选择
- [ ] 服务已启动
- [ ] 日志正常输出
- [ ] 监控脚本已配置

---

## 常见问题

### Q1: 依赖包安装失败？

**解决方案**:
```bash
# 更新pip
pip install --upgrade pip

# 使用国内镜像
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 单独安装失败的包
pip install <package_name> --no-cache-dir
```

### Q2: 权限问题？

**解决方案**:
```bash
# 修改文件所有者
sudo chown -R your_username:your_username /home/user/quant_trading_pdf

# 修改权限
chmod -R 755 /home/user/quant_trading_pdf
```

### Q3: 端口被占用？

**解决方案**:
```bash
# 查看端口占用
netstat -tulpn | grep <port>

# 杀死占用进程
kill -9 <PID>
```

### Q4: 微信通知不工作？

**解决方案**:
1. 检查WECHAT_SENDKEY是否正确
2. 检查网络连接
3. 运行测试脚本: `python test_wechat_notification.py`
4. 查看日志: `tail -f logs/trading.log`

### Q5: 数据获取失败？

**解决方案**:
1. 检查网络连接
2. 检查数据源API配置
3. 检查API限流
4. 使用备用数据源

---

## 性能优化建议

### 1. 使用更快的数据源
- 本地数据库 (MySQL, PostgreSQL)
- Redis缓存
- 本地CSV文件

### 2. 优化Python性能
```bash
# 使用PyPy (可选)
pypy3 -m pip install -r requirements.txt
pypy3 main.py --mode live --simulation
```

### 3. 配置资源限制
```bash
# 限制内存使用
ulimit -v 4000000  # 4GB

# 限制CPU使用
nice -n 10 python main.py --mode live --simulation
```

---

## 安全建议

### 1. 保护敏感信息

```bash
# 使用环境变量
export WECHAT_SENDKEY='your_sendkey'
export TUSHARE_TOKEN='your_token'

# 在config.py中读取
import os
WECHAT_SENDKEY = os.getenv('WECHAT_SENDKEY')
```

### 2. 配置防火墙

```bash
# 只允许必要的端口
sudo ufw allow 22/tcp  # SSH
sudo ufw enable
```

### 3. 定期备份

```bash
# 创建备份脚本
nano /home/user/backup.sh

#!/bin/bash
tar -czf /backup/quant_trading_$(date +%Y%m%d).tar.gz /home/user/quant_trading_pdf

# 设置定时备份
crontab -e
0 2 * * * /home/user/backup.sh
```

---

## 总结

完成以上步骤后，您的量化交易系统应该已经成功迁移到新服务器并正常运行。

**关键点**:
1. ✅ 完整迁移所有文件
2. ✅ 正确配置Python环境
3. ✅ 更新配置文件路径
4. ✅ 测试所有功能
5. ✅ 配置后台运行
6. ✅ 设置监控告警

**下一步**:
- 观察系统运行1-2周
- 根据实际情况优化参数
- 定期检查日志和性能

---

**文档版本**: 1.0
**更新时间**: 2026-02-08
**适用系统**: 量化交易系统 v1.0
