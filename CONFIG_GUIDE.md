# 配置文件使用指南

## 📋 配置文件说明

本项目提供了多个配置文件，用于不同的目的：

| 文件名 | 用途 | 是否包含敏感信息 | 是否提交到Git |
|--------|------|------------------|---------------|
| `config.py` | 实际使用的配置文件 | ✅ 是（通过环境变量） | ✅ 是 |
| `config.example.py` | 配置文件模板 | ❌ 否 | ✅ 是 |
| `.env` | 环境变量配置（敏感信息） | ✅ 是 | ❌ 否 |
| `.env.example` | 环境变量模板 | ❌ 否 | ✅ 是 |

---

## 🚀 快速开始

### 方式1: 使用默认配置（推荐）

直接使用项目自带的 `config.py`，敏感信息通过 `.env` 文件配置：

```bash
# 1. 配置环境变量
copy .env.example .env
notepad .env  # 编辑填写你的API密钥

# 2. 直接运行
python main.py --mode backtest
```

### 方式2: 自定义配置

如果需要修改策略参数等非敏感配置：

```bash
# 1. 复制配置模板
copy config.example.py my_config.py

# 2. 编辑配置文件
notepad my_config.py

# 3. 修改代码导入（不推荐，建议直接修改config.py）
# import my_config as config
```

---

## 📝 配置项详解

### 1. 交易标的配置

```python
# 单标的交易
SYMBOL = '510300'  # 股票/ETF代码
SYMBOL_NAME = '沪深300ETF'
MARKET = 'SH'  # SH=上海, SZ=深圳

# 多标的交易（可选）
MULTI_SYMBOL_ENABLED = False  # 是否启用
SYMBOLS = {
    '510300': {...},  # 配置多个标的
    '510050': {...},
}
```

**常用ETF代码**:
- `510300` - 沪深300ETF
- `510050` - 上证50ETF
- `159915` - 创业板ETF
- `510500` - 中证500ETF
- `512100` - 中证1000ETF

### 2. 回测参数配置

```python
INITIAL_CASH = 100000  # 初始资金（元）
COMMISSION_RATE = 0.0001  # 手续费率（万1）
SLIPPAGE_RATE = 0.001  # 滑点率（0.1%）

BACKTEST_START_DATE = '2019-01-01'  # 回测开始日期
BACKTEST_END_DATE = '2024-12-31'    # 回测结束日期
```

**建议**:
- 初始资金：根据实际情况设置（建议10万-100万）
- 手续费：咨询你的券商（一般万1-万3）
- 回测周期：至少3年以上，包含牛熊市

### 3. 策略参数配置

```python
# 均线策略
SHORT_MA_PERIOD = 10  # 短期均线（5-20日）
LONG_MA_PERIOD = 15   # 长期均线（10-60日）

# 止损止盈
STOP_LOSS_PCT = 0.03   # 止损3%
TAKE_PROFIT_PCT = 0.10 # 止盈10%

# 仓位管理
MAX_SINGLE_POSITION = 0.05  # 单次最大5%
MAX_TOTAL_POSITION = 0.70   # 总仓位70%
```

**参数调优建议**:

| 参数 | 保守 | 中性 | 激进 |
|------|------|------|------|
| 短期均线 | 10日 | 7日 | 5日 |
| 长期均线 | 30日 | 20日 | 15日 |
| 止损比例 | 5% | 3% | 2% |
| 止盈比例 | 15% | 10% | 8% |
| 单次仓位 | 3% | 5% | 10% |
| 总仓位 | 50% | 70% | 80% |

### 4. 风控参数配置

```python
# 单标的风控
SINGLE_LOSS_ALERT = 0.05   # 浮亏5%预警
SINGLE_LOSS_LIMIT = 0.10   # 浮亏10%强平

# 总账户风控
TOTAL_LOSS_ALERT = 0.10    # 总浮亏10%预警
TOTAL_LOSS_LIMIT = 0.15    # 总浮亏15%清仓
SUSPEND_DAYS = 30          # 清仓后暂停30天
```

**风控建议**:
- 严格执行止损，不要心存侥幸
- 单标的浮亏不超过10%
- 总账户浮亏不超过15%
- 触发清仓后暂停交易，反思策略

### 5. 通知系统配置

```python
ENABLE_NOTIFICATIONS = True
NOTIFICATION_CHANNELS = ['wechat']  # 或 ['wechat', 'email']

# 微信通知（推荐）
WECHAT_SENDKEY = get_config('WECHAT_SENDKEY', '')

# 邮件通知（可选）
EMAIL_SENDER = get_config('EMAIL_SENDER', '')
EMAIL_PASSWORD = get_config('EMAIL_PASSWORD', '')
```

**配置步骤**:

1. **微信通知**（推荐）:
   ```bash
   # 1. 访问 https://sct.ftqq.com/
   # 2. 微信扫码登录
   # 3. 获取 SendKey
   # 4. 在 .env 文件中配置
   WECHAT_SENDKEY=SCT...
   ```

2. **邮件通知**（可选）:
   ```bash
   # 1. 开启QQ邮箱SMTP服务
   # 2. 获取授权码
   # 3. 在 .env 文件中配置
   EMAIL_SENDER=your@qq.com
   EMAIL_PASSWORD=your_auth_code
   EMAIL_RECEIVER=receiver@qq.com
   ```

### 6. 机器学习配置

```python
# 参数优化
OPTIMIZE_PARAMS = {
    'short_ma': [3, 5, 7, 10],
    'long_ma': [15, 20, 25, 30],
    'stop_loss': [0.03, 0.05, 0.07],
    'take_profit': [0.10, 0.15, 0.20]
}

OPTIMIZE_OBJECTIVE = 'sharpe'  # sharpe, return, drawdown

# 学习频率
DAILY_OPTIMIZE = True      # 每日微调
MONTHLY_RETRAIN = True     # 每月重训
```

**优化建议**:
- 首次使用：运行参数优化找到最优参数
- 定期优化：每月重新优化一次
- 避免过拟合：不要过度优化历史数据

### 7. 数据源配置

```python
DATA_SOURCE = 'akshare'  # akshare（免费）或 tushare（需token）

# Tushare配置（可选）
TUSHARE_TOKEN = get_config('TUSHARE_TOKEN', '')

# 数据缓存
USE_CACHE = True
CACHE_EXPIRE_DAYS = 1
```

**数据源对比**:

| 数据源 | 优点 | 缺点 | 推荐度 |
|--------|------|------|--------|
| akshare | 免费、无需注册 | 稳定性一般 | ⭐⭐⭐⭐ |
| tushare | 数据全面、稳定 | 需要积分 | ⭐⭐⭐⭐⭐ |

---

## 🔧 配置验证

### 验证配置文件

```bash
# 验证配置参数
python config.py

# 或使用配置加载器
python config_loader.py
```

**输出示例**:
```
✓ 配置参数验证通过
交易标的: 沪深300ETF (510300)
初始资金: 100,000元
回测周期: 2019-01-01 至 2024-12-31
策略参数: MA(10,15), 止损3%, 止盈10%
```

### 常见配置错误

| 错误 | 原因 | 解决方法 |
|------|------|----------|
| 短期均线 >= 长期均线 | 参数设置错误 | 确保短期 < 长期 |
| 止损 >= 止盈 | 参数设置错误 | 确保止损 < 止盈 |
| 单次仓位 > 总仓位 | 参数设置错误 | 确保单次 <= 总仓位 |
| 日期格式错误 | 格式不正确 | 使用 YYYY-MM-DD 格式 |
| 环境变量未配置 | .env文件缺失 | 从 .env.example 复制 |

---

## 📊 配置示例

### 示例1: 保守型配置

```python
# 适合风险厌恶型投资者
INITIAL_CASH = 100000
SHORT_MA_PERIOD = 10
LONG_MA_PERIOD = 30
STOP_LOSS_PCT = 0.05      # 止损5%
TAKE_PROFIT_PCT = 0.15    # 止盈15%
MAX_SINGLE_POSITION = 0.03  # 单次3%
MAX_TOTAL_POSITION = 0.50   # 总仓位50%
```

### 示例2: 中性型配置（默认）

```python
# 适合一般投资者
INITIAL_CASH = 100000
SHORT_MA_PERIOD = 10
LONG_MA_PERIOD = 15
STOP_LOSS_PCT = 0.03      # 止损3%
TAKE_PROFIT_PCT = 0.10    # 止盈10%
MAX_SINGLE_POSITION = 0.05  # 单次5%
MAX_TOTAL_POSITION = 0.70   # 总仓位70%
```

### 示例3: 激进型配置

```python
# 适合风险偏好型投资者
INITIAL_CASH = 100000
SHORT_MA_PERIOD = 5
LONG_MA_PERIOD = 15
STOP_LOSS_PCT = 0.02      # 止损2%
TAKE_PROFIT_PCT = 0.08    # 止盈8%
MAX_SINGLE_POSITION = 0.10  # 单次10%
MAX_TOTAL_POSITION = 0.80   # 总仓位80%
```

---

## 🔒 安全配置

### 敏感信息保护

**✅ 正确做法**:
```python
# config.py
WECHAT_SENDKEY = get_config('WECHAT_SENDKEY', '')  # 从环境变量读取
```

```bash
# .env
WECHAT_SENDKEY=SCT313639TAqCViEgiZgkhJxDPhzuHsSZm
```

**❌ 错误做法**:
```python
# config.py
WECHAT_SENDKEY = 'SCT313639TAqCViEgiZgkhJxDPhzuHsSZm'  # 硬编码，不安全！
```

### 配置文件权限

```bash
# Linux/Mac: 限制配置文件权限
chmod 600 .env
chmod 644 config.py

# Windows: 通过文件属性设置权限
```

---

## 🧪 配置测试

### 测试配置加载

```python
# test_config.py
import config

def test_config():
    """测试配置加载"""
    assert config.SYMBOL == '510300'
    assert config.SHORT_MA_PERIOD < config.LONG_MA_PERIOD
    assert config.STOP_LOSS_PCT < config.TAKE_PROFIT_PCT
    assert config.MAX_SINGLE_POSITION <= config.MAX_TOTAL_POSITION
    print("✓ 配置测试通过")

if __name__ == '__main__':
    test_config()
```

### 测试环境变量

```bash
# 测试环境变量是否正确加载
python -c "import config; print('WECHAT_SENDKEY:', 'OK' if config.WECHAT_SENDKEY else 'NOT SET')"
```

---

## ❓ 常见问题

### Q1: 如何修改配置？

**A**:
- **非敏感配置**（策略参数等）：直接修改 `config.py`
- **敏感配置**（API密钥等）：修改 `.env` 文件

### Q2: 配置修改后不生效？

**A**:
1. 重启Python进程
2. 检查是否修改了正确的文件
3. 检查环境变量是否正确加载

### Q3: 如何恢复默认配置？

**A**:
```bash
# 从模板恢复
copy config.example.py config.py
```

### Q4: 多个配置文件如何管理？

**A**:
```bash
# 创建多个配置文件
config_conservative.py  # 保守型
config_moderate.py      # 中性型
config_aggressive.py    # 激进型

# 使用时指定配置
python main.py --config config_conservative.py
```

### Q5: 如何在不同环境使用不同配置？

**A**:
```bash
# 开发环境
.env.development

# 生产环境
.env.production

# 使用时指定
export ENV=production
python main.py
```

---

## 📚 相关文档

- **config.example.py** - 配置文件模板
- **.env.example** - 环境变量模板
- **SECURITY_CONFIG_GUIDE.md** - 安全配置指南
- **README.md** - 项目主文档

---

## ✅ 配置检查清单

在运行系统前，请确认：

- [ ] 已复制 `.env.example` 为 `.env`
- [ ] 已在 `.env` 中配置 WECHAT_SENDKEY
- [ ] 已验证配置参数（运行 `python config.py`）
- [ ] 短期均线 < 长期均线
- [ ] 止损比例 < 止盈比例
- [ ] 单次仓位 <= 总仓位
- [ ] 回测日期格式正确
- [ ] .env 文件已加入 .gitignore
- [ ] 配置文件无硬编码密钥

---

**最后更新**: 2026-02-09
**维护者**: 量化交易系统开发团队
