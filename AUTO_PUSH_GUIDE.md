# 自动选股推送配置指南

## 📋 概述

系统已配置完成，支持每天自动执行选股分析并推送到微信。提供两种自动化方案：

- **方案A**: Windows计划任务（推荐，系统级）
- **方案B**: Python后台服务（灵活，进程级）

---

## 🎯 方案A: Windows计划任务（推荐）

### 优点
- ✅ 系统级服务，开机自动运行
- ✅ 不需要保持终端窗口打开
- ✅ Windows原生支持，稳定可靠
- ✅ 可通过任务管理器查看和管理

### 设置步骤

#### 1. 运行设置脚本

**方法1: 双击运行**
```
右键点击 setup_daily_task.bat → 以管理员身份运行
```

**方法2: 命令行运行**
```bash
cd C:\Users\55155\quant_trading_pdf
setup_daily_task.bat
```

#### 2. 验证任务创建

打开"任务计划程序"：
```
Win + R → 输入 taskschd.msc → 回车
```

在任务列表中找到 `QuantTradingDailySelector`，查看：
- 触发器: 每天 15:30
- 操作: 运行 Python 脚本
- 状态: 已启用

#### 3. 测试任务

**立即运行一次测试**:
```bash
schtasks /Run /TN "QuantTradingDailySelector"
```

检查微信是否收到推送消息。

### 管理命令

```bash
# 查看任务详情
schtasks /Query /TN "QuantTradingDailySelector" /V /FO LIST

# 立即运行任务
schtasks /Run /TN "QuantTradingDailySelector"

# 禁用任务
schtasks /Change /TN "QuantTradingDailySelector" /DISABLE

# 启用任务
schtasks /Change /TN "QuantTradingDailySelector" /ENABLE

# 删除任务
schtasks /Delete /TN "QuantTradingDailySelector" /F
```

---

## 🔧 方案B: Python后台服务

### 优点
- ✅ 跨平台支持（Windows/Linux/Mac）
- ✅ 灵活控制，支持手动触发
- ✅ 实时日志输出
- ✅ 易于调试和修改

### 使用方法

#### 1. 启动服务

```bash
cd C:\Users\55155\quant_trading_pdf
python daily_service.py start
```

服务将在后台运行，每天15:30自动执行选股。

#### 2. 查看状态

```bash
python daily_service.py status
```

输出示例：
```
✓ 服务正在运行 (PID: 12345)
下次执行时间: 2026-02-09 15:30:00
```

#### 3. 立即执行一次

```bash
python daily_service.py run
```

不等待定时，立即执行选股分析和推送。

#### 4. 停止服务

```bash
python daily_service.py stop
```

或直接按 `Ctrl + C` 停止。

### 后台运行（Windows）

如果想让服务在后台运行（不显示窗口）：

**方法1: 使用 pythonw**
```bash
pythonw daily_service.py start
```

**方法2: 创建快捷方式**
1. 右键桌面 → 新建 → 快捷方式
2. 位置: `pythonw.exe "C:\Users\55155\quant_trading_pdf\daily_service.py" start`
3. 名称: `启动选股服务`

---

## 📊 执行时间说明

### 默认时间: 每天 15:30

**为什么选择15:30？**
- A股交易时间: 9:30-11:30, 13:00-15:00
- 15:00收盘后，数据需要时间更新
- 15:30执行可确保获取完整的当日数据

### 修改执行时间

**方案A (Windows任务)**:
1. 打开任务计划程序
2. 找到 `QuantTradingDailySelector`
3. 右键 → 属性 → 触发器 → 编辑
4. 修改时间，保存

**方案B (Python服务)**:
编辑 `daily_service.py` 第95行：
```python
schedule.every().day.at("15:30").do(self.run_selection)
# 改为你想要的时间，例如:
schedule.every().day.at("16:00").do(self.run_selection)
```

---

## 📝 日志和报告

### 日志文件

**位置**: `C:\Users\55155\quant_trading_pdf\logs\`

- `daily_service.log` - 服务运行日志
- `stock_selector.log` - 选股分析日志

### 选股报告

**位置**: `C:\Users\55155\quant_trading_pdf\reports\`

- `stock_selection_YYYYMMDD.md` - 每日选股报告

### 查看最新日志

```bash
# Windows PowerShell
Get-Content logs\daily_service.log -Tail 50

# 或使用记事本打开
notepad logs\daily_service.log
```

---

## 🔔 通知配置

### 当前配置

- **微信通知**: ✅ 已启用
- **SendKey**: SCT313639TAqCViEgiZgkhJxDPhzuHsSZm
- **邮件通知**: ❌ 未启用

### 通知内容

每次推送包含：
1. 分析股票总数
2. 符合条件的股票数量
3. Top 3 推荐股票
4. 每只股票的：
   - 综合得分
   - 当前价格
   - 买入信号（均线金叉、MACD金叉等）
5. 详细报告链接

### 修改通知设置

编辑 `config.py`:

```python
# 启用/禁用通知
ENABLE_NOTIFICATIONS = True

# 通知渠道
NOTIFICATION_CHANNELS = ['wechat']  # 或 ['wechat', 'email']

# 微信SendKey
WECHAT_SENDKEY = 'SCT313639TAqCViEgiZgkhJxDPhzuHsSZm'
```

---

## ⚠️ 常见问题

### Q1: 任务没有执行？

**检查清单**:
1. 确认任务已创建: `schtasks /Query /TN "QuantTradingDailySelector"`
2. 检查任务状态是否为"已启用"
3. 查看日志文件是否有错误信息
4. 手动运行测试: `schtasks /Run /TN "QuantTradingDailySelector"`

### Q2: 没有收到微信推送？

**排查步骤**:
1. 检查 SendKey 是否正确配置
2. 访问 https://sct.ftqq.com/ 查看推送记录
3. 检查是否关注了"方糖"公众号
4. 查看日志文件中的错误信息

### Q3: 数据获取失败？

**可能原因**:
1. 网络连接问题
2. Tushare API限流（每分钟200次）
3. Token配置错误

**解决方法**:
- 检查网络连接
- 等待几分钟后重试
- 验证 Tushare Token: `config.TUSHARE_TOKEN`

### Q4: Python服务意外停止？

**排查方法**:
1. 查看日志: `logs/daily_service.log`
2. 检查进程: `python daily_service.py status`
3. 重新启动: `python daily_service.py start`

---

## 🚀 快速开始

### 推荐流程

1. **首次设置**（选择一种方案）:

   **方案A**:
   ```bash
   # 以管理员身份运行
   setup_daily_task.bat
   ```

   **方案B**:
   ```bash
   python daily_service.py start
   ```

2. **立即测试**:
   ```bash
   # 方案A
   schtasks /Run /TN "QuantTradingDailySelector"

   # 方案B
   python daily_service.py run
   ```

3. **检查结果**:
   - 查看微信是否收到推送
   - 检查 `reports/` 目录是否生成报告
   - 查看 `logs/` 目录的日志文件

4. **日常使用**:
   - 系统会自动在每天15:30执行
   - 无需手动操作
   - 定期查看报告和日志即可

---

## 📞 技术支持

如遇问题，请检查：
1. 日志文件: `logs/daily_service.log`
2. 配置文件: `config.py`
3. 网络连接和API配额

---

## ✅ 配置完成检查清单

- [x] Tushare Token 已配置
- [x] 微信 SendKey 已配置
- [x] 通知系统测试成功
- [ ] 自动任务已设置（选择方案A或B）
- [ ] 首次测试执行成功
- [ ] 收到微信推送通知

**当前状态**: 通知系统已配置完成，请选择并设置自动执行方案。
