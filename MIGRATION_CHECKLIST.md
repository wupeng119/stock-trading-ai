# 系统迁移快速清单

## 📦 迁移准备 (在当前机器上)

### 1. 打包系统文件
```bash
cd C:\Users\55155
tar -czf quant_trading_system.tar.gz quant_trading_pdf/
```

**或使用Git (推荐)**:
```bash
cd C:\Users\55155\quant_trading_pdf
git init
git add .
git commit -m "Initial commit"
```

### 2. 需要迁移的文件
- ✅ 所有.py文件 (约15个)
- ✅ config.py (⚠️ 包含敏感信息)
- ✅ requirements.txt
- ✅ 文档文件 (*.md)
- ✅ 数据文件 (data/*.csv) - 可选
- ✅ 部署脚本 (deploy.sh)

---

## 🚀 在目标服务器上部署

### 方法1: 使用自动部署脚本 (推荐)

```bash
# 1. 上传文件到服务器
scp quant_trading_system.tar.gz user@server:/home/user/

# 2. 登录服务器
ssh user@server

# 3. 解压
cd /home/user
tar -xzf quant_trading_system.tar.gz
cd quant_trading_pdf

# 4. 运行部署脚本
chmod +x deploy.sh
./deploy.sh

# 5. 测试系统
./venv/bin/python test_wechat_notification.py

# 6. 启动系统
./start.sh
```

### 方法2: 手动部署

```bash
# 1. 安装Python
sudo apt update
sudo apt install python3.9 python3.9-venv python3-pip -y

# 2. 创建虚拟环境
cd /home/user/quant_trading_pdf
python3 -m venv venv
source venv/bin/activate

# 3. 安装依赖
pip install -r requirements.txt

# 4. 创建目录
mkdir -p data logs reports

# 5. 测试
python test_wechat_notification.py

# 6. 启动
python main.py --mode live --simulation --symbol 510300 --strategy turtle
```

---

## ⚙️ 配置后台运行

### 使用systemd (推荐)

```bash
# 1. 创建服务文件
sudo nano /etc/systemd/system/quant-trading.service

# 2. 粘贴以下内容 (修改路径)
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

# 3. 启动服务
sudo systemctl daemon-reload
sudo systemctl start quant-trading
sudo systemctl enable quant-trading

# 4. 查看状态
sudo systemctl status quant-trading

# 5. 查看日志
sudo journalctl -u quant-trading -f
```

### 使用nohup (简单)

```bash
nohup python main.py --mode live --simulation --symbol 510300 --strategy turtle > live_trading.log 2>&1 &
```

### 使用screen (灵活)

```bash
screen -S quant_trading
python main.py --mode live --simulation --symbol 510300 --strategy turtle
# 按 Ctrl+A, 然后按 D 分离会话
```

---

## ✅ 验证清单

### 环境检查
- [ ] Python 3.8+ 已安装
- [ ] 虚拟环境已创建
- [ ] 所有依赖包已安装
- [ ] 目录权限正确

### 配置检查
- [ ] config.py 路径已更新
- [ ] WECHAT_SENDKEY 已配置
- [ ] 数据源API已配置 (如需要)

### 功能测试
- [ ] 微信通知测试通过
- [ ] 回测功能正常
- [ ] 实盘监控启动成功

### 运行检查
- [ ] 系统在后台运行
- [ ] 日志正常输出
- [ ] 微信通知正常接收

---

## 🔧 常用命令

### 查看系统状态
```bash
# systemd方式
sudo systemctl status quant-trading

# 进程方式
ps aux | grep python | grep main.py

# screen方式
screen -ls
```

### 查看日志
```bash
# 系统日志
tail -f logs/trading.log

# systemd日志
sudo journalctl -u quant-trading -f

# nohup日志
tail -f live_trading.log
```

### 停止系统
```bash
# systemd方式
sudo systemctl stop quant-trading

# 进程方式
pkill -f "main.py --mode live"

# screen方式
screen -X -S quant_trading quit
```

### 重启系统
```bash
# systemd方式
sudo systemctl restart quant-trading

# 手动方式
./stop.sh && ./start.sh
```

---

## 📱 测试微信通知

```bash
cd /home/user/quant_trading_pdf
source venv/bin/activate
python test_wechat_notification.py
```

**预期结果**: 收到4条微信测试消息

---

## 🚨 故障排查

### 问题1: 依赖安装失败
```bash
pip install --upgrade pip
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### 问题2: 权限错误
```bash
sudo chown -R $USER:$USER /home/user/quant_trading_pdf
chmod -R 755 /home/user/quant_trading_pdf
```

### 问题3: 微信通知不工作
```bash
# 检查配置
grep WECHAT_SENDKEY config.py

# 测试网络
ping sctapi.ftqq.com

# 查看日志
tail -f logs/trading.log | grep -i wechat
```

### 问题4: 系统无法启动
```bash
# 检查Python版本
python3 --version

# 检查依赖
pip list | grep backtrader

# 查看详细错误
python main.py --mode live --simulation --symbol 510300 --strategy turtle
```

---

## 📊 性能监控

### 创建监控脚本
```bash
# 已包含在deploy.sh中
./monitor.sh

# 设置定时任务
crontab -e
# 添加: */5 * * * * /home/user/quant_trading_pdf/monitor.sh
```

### 查看资源使用
```bash
# CPU和内存
top -p $(pgrep -f main.py)

# 磁盘空间
df -h /home/user/quant_trading_pdf

# 网络连接
netstat -tulpn | grep python
```

---

## 🔐 安全建议

### 1. 保护敏感信息
```bash
# 使用环境变量
export WECHAT_SENDKEY='your_sendkey'

# 限制config.py权限
chmod 600 config.py
```

### 2. 配置防火墙
```bash
sudo ufw allow 22/tcp
sudo ufw enable
```

### 3. 定期备份
```bash
# 创建备份
tar -czf backup_$(date +%Y%m%d).tar.gz /home/user/quant_trading_pdf

# 自动备份 (crontab)
0 2 * * * tar -czf /backup/quant_$(date +\%Y\%m\%d).tar.gz /home/user/quant_trading_pdf
```

---

## 📞 获取帮助

### 查看文档
- `MIGRATION_GUIDE.md` - 完整迁移指南
- `WECHAT_NOTIFICATION_GUIDE.md` - 微信通知使用指南
- `LIVE_MONITORING_STATUS.md` - 实盘监控状态

### 查看日志
```bash
# 系统日志
tail -f logs/trading.log

# 错误日志
grep -i error logs/trading.log

# 通知日志
grep -i notification logs/trading.log
```

---

**迁移完成后，系统应该能够正常运行！**

如有问题，请查看详细文档或检查日志文件。
