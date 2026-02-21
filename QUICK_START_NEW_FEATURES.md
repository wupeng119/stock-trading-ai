# 新功能快速使用指南

## 🎯 5大新功能一览

### 1️⃣ 新增交易策略

**可用策略**:
- `ma_cross` - 均线交叉策略（原有）
- `bollinger` - 布林带策略（原有）
- `macd` - MACD策略（新增）✨
- `kdj` - KDJ策略（新增）✨
- `turtle` - 海龟策略（新增）✨

**使用方法**:
```bash
# MACD策略回测
python main.py --mode backtest --strategy macd

# KDJ策略回测
python main.py --mode backtest --strategy kdj

# 海龟策略回测
python main.py --mode backtest --strategy turtle
```

---

### 2️⃣ 动态止损止盈

**功能**: 基于ATR波动率自动调整止损止盈位置

**配置** (`config.py`):
```python
USE_DYNAMIC_STOP_LOSS = True    # 启用动态止损
ATR_PERIOD = 14                 # ATR周期
ATR_STOP_MULTIPLIER = 2.0       # 止损倍数（2倍ATR）
ATR_PROFIT_MULTIPLIER = 4.0     # 止盈倍数（4倍ATR）
USE_TRAILING_STOP = True        # 启用移动止损
```

**特点**:
- ✅ 自动适应市场波动
- ✅ 移动止损保护利润
- ✅ 安全限制（3%-10%）

---

### 3️⃣ 微信/邮件通知

**支持渠道**:
- 微信通知（Server酱）
- 邮件通知（SMTP）

**配置步骤**:

1. 编辑 `config.py`:
```python
# 启用通知
ENABLE_NOTIFICATIONS = True
NOTIFICATION_CHANNELS = ['wechat', 'email']

# 微信配置（获取SendKey: https://sct.ftqq.com/）
WECHAT_SENDKEY = 'your_sendkey_here'

# 邮件配置
EMAIL_SMTP_SERVER = 'smtp.qq.com'
EMAIL_SMTP_PORT = 465
EMAIL_SENDER = 'your_email@qq.com'
EMAIL_PASSWORD = 'your_auth_code'  # QQ邮箱授权码
EMAIL_RECEIVER = 'receiver@example.com'
```

2. 测试通知:
```bash
# 测试微信通知
python wechat_notifier.py

# 测试邮件通知
python email_notifier.py
```

**通知场景**:
- 交易信号触发
- 订单成交确认
- 风险预警
- 每日报告

---

### 4️⃣ Web可视化界面

**启动方法**:
```bash
# 方法1: 通过main.py
python main.py --mode web

# 方法2: 直接运行
streamlit run web_dashboard.py

# 指定端口
python main.py --mode web --port 8080
```

**访问地址**: http://localhost:8501

**功能页面**:
1. **实时监控** - 账户概览、K线图、持仓、交易记录
2. **回测分析** - 参数设置、净值曲线、回撤分析
3. **参数优化** - 网格搜索、遗传算法、热力图
4. **系统配置** - 通知设置、风控参数

**依赖安装**:
```bash
pip install streamlit plotly
```

---

### 5️⃣ 多标的支持

**支持标的**:
- 510300 - 沪深300ETF
- 510050 - 上证50ETF
- 159915 - 创业板ETF
- 510500 - 中证500ETF

**使用方法**:
```bash
# 单标的回测（向后兼容）
python main.py --mode backtest --symbol 510300

# 多标的回测
python main.py --mode backtest --symbols 510300 510050 159915

# 多标的实盘监控
python main.py --mode live --simulation --symbols 510300 510050
```

**配置** (`config.py`):
```python
MULTI_SYMBOL_ENABLED = True
MULTI_SYMBOL_MAX_TOTAL_POSITION = 0.80  # 总仓位80%
```

---

## 🚀 完整工作流示例

### 示例1: 测试新策略
```bash
# 1. 回测MACD策略
python main.py --mode backtest --strategy macd

# 2. 优化参数
python main.py --mode optimize --strategy macd --method genetic

# 3. 实盘模拟
python main.py --mode live --simulation --strategy macd
```

### 示例2: 启用通知系统
```bash
# 1. 配置config.py中的通知参数

# 2. 测试通知
python wechat_notifier.py

# 3. 启动实盘监控（自动发送通知）
python main.py --mode live --simulation
```

### 示例3: 使用Web界面
```bash
# 1. 安装依赖
pip install streamlit plotly

# 2. 启动Web界面
python main.py --mode web

# 3. 浏览器访问 http://localhost:8501
```

### 示例4: 多标的交易
```bash
# 1. 启用多标的配置（config.py）
MULTI_SYMBOL_ENABLED = True

# 2. 回测多个标的
python main.py --mode backtest --symbols 510300 510050 159915

# 3. 实盘监控多个标的
python main.py --mode live --simulation --symbols 510300 510050
```

---

## 📋 命令行参数速查

```bash
python main.py [选项]

模式选择:
  --mode {backtest,optimize,live,web,all}
                        运行模式

标的选择:
  --symbol SYMBOL       单个交易标的
  --symbols SYMBOL1 SYMBOL2 ...
                        多个交易标的

策略选择:
  --strategy {ma_cross,bollinger,macd,kdj,turtle}
                        交易策略

日期范围:
  --start-date YYYY-MM-DD
                        回测开始日期
  --end-date YYYY-MM-DD
                        回测结束日期

优化参数:
  --optimize-method {grid,genetic}
                        优化方法
  --objective {sharpe,return,drawdown}
                        优化目标

实盘参数:
  --simulation          模拟交易模式

Web参数:
  --port PORT           Web服务端口（默认8501）
```

---

## ⚠️ 常见问题

### Q1: 通知发送失败？
**A**: 检查以下几点：
- SendKey或邮箱配置是否正确
- 网络连接是否正常
- QQ邮箱需要使用授权码（非登录密码）

### Q2: Web界面无法访问？
**A**:
```bash
# 确认streamlit已安装
pip install streamlit

# 检查端口是否被占用
python main.py --mode web --port 8080
```

### Q3: 动态止损不生效？
**A**: 检查 `config.py`:
```python
USE_DYNAMIC_STOP_LOSS = True  # 确保为True
```

### Q4: 多标的数据获取慢？
**A**: 正常现象，系统已使用并行获取优化，请耐心等待。

---

## 📚 更多文档

- **完整报告**: `FEATURE_EXPANSION_REPORT.md`
- **项目说明**: `README.md`
- **快速开始**: `QUICKSTART.md`
- **故障排除**: `TROUBLESHOOTING.md`

---

## 🎉 开始使用

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 测试新策略
python main.py --mode backtest --strategy macd

# 3. 启动Web界面
python main.py --mode web

# 4. 配置通知（可选）
# 编辑 config.py 中的通知参数

# 5. 开始交易！
python main.py --mode live --simulation
```

**祝交易顺利！** 📈💰
