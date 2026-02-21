# EasyTrader 实盘交易配置指南

## 📋 概述

本指南帮助您配置 `live_trading.py` 的实盘交易功能，使用 easytrader 库对接券商API。

---

## 一、安装 easytrader

### 1.1 安装命令

```bash
pip install easytrader
```

### 1.2 验证安装

```python
python -c "import easytrader; print('easytrader安装成功')"
```

---

## 二、支持的券商

| 券商 | 代码 | 说明 |
|------|------|------|
| 同花顺 | ths | 推荐，支持最完善 |
| 通达信 | tdx | 支持良好 |
| 雪球 | xq | 需要雪球账号 |
| 华泰 | ht | 需要华泰账号 |

---

## 三、配置步骤

### 3.1 修改 config.py

在 `config.py` 中添加或修改以下配置：

```python
# 券商API配置
BROKER_API = {
    'type': 'ths',  # 券商类型：ths/tdx/xq/ht
    'config_file': 'ths.json'  # 配置文件路径
}
```

### 3.2 创建券商配置文件

#### 同花顺配置（ths.json）

```json
{
  "user": "你的同花顺账号",
  "password": "你的同花顺密码",
  "exe_path": "C:\\同花顺软件\\xiadan.exe",
  "comm_password": "通讯密码（如果有）",
  "account_type": "0"
}
```

**字段说明**：
- `user`: 同花顺账号
- `password`: 同花顺密码
- `exe_path`: 同花顺客户端路径（必须是下单程序）
- `comm_password`: 通讯密码（部分券商需要）
- `account_type`: 账户类型（0=普通账户）

#### 通达信配置（tdx.json）

```json
{
  "user": "你的通达信账号",
  "password": "你的通达信密码",
  "exe_path": "C:\\通达信软件\\TdxW.exe",
  "comm_password": "通讯密码（如果有）"
}
```

#### 雪球配置（xq.json）

```json
{
  "cookies": "你的雪球cookies",
  "portfolio_code": "你的组合代码",
  "portfolio_market": "cn"
}
```

---

## 四、使用方法

### 4.1 模拟模式测试

```python
from live_trading import LiveTradingEngine

# 创建模拟交易引擎
engine = LiveTradingEngine(mode='simulation')

# 连接券商（模拟模式会跳过）
engine.connect_broker()

# 测试下单
order = engine.place_order('600000', 'buy', 100, 10.0)
print(order)
```

### 4.2 实盘模式

```python
from live_trading import LiveTradingEngine

# 创建实盘交易引擎
engine = LiveTradingEngine(mode='live')

# 连接券商
if engine.connect_broker():
    # 获取账户信息
    account = engine.get_account_info()
    print(f"总资产: {account['total_value']:.2f}")

    # 获取持仓
    positions = engine.get_positions()
    print(f"持仓数量: {len(positions)}")

    # 下单（谨慎操作！）
    # order = engine.place_order('600000', 'buy', 100, 10.0)

    # 启动监控
    engine.monitor()
```

### 4.3 命令行启动

```bash
# 模拟模式
python live_trading.py

# 实盘模式（需要先配置）
# 修改 live_trading.py 中的测试代码，将 mode='simulation' 改为 mode='live'
```

---

## 五、API 使用说明

### 5.1 连接券商

```python
engine.connect_broker()
```

**功能**：
- 模拟模式：直接返回 True
- 实盘模式：使用 easytrader 连接券商

**返回**：
- `True`: 连接成功
- `False`: 连接失败

---

### 5.2 获取账户信息

```python
account = engine.get_account_info()
```

**返回字段**：
```python
{
    'cash': 12345.67,           # 可用资金
    'total_value': 123456.78,   # 总资产
    'market_value': 111111.11,  # 持仓市值
    'raw_data': {...}           # 原始数据
}
```

---

### 5.3 获取持仓信息

```python
positions = engine.get_positions()
```

**返回格式**：
```python
{
    '600000': {
        'quantity': 100,           # 持仓数量
        'cost': 1000.0,           # 总成本
        'cost_price': 10.0,       # 成本价
        'current_price': 11.0,    # 当前价
        'market_value': 1100.0,   # 市值
        'raw_data': {...}         # 原始数据
    }
}
```

---

### 5.4 下单

```python
order = engine.place_order(
    symbol='600000',    # 股票代码
    action='buy',       # 操作：buy/sell
    quantity=100,       # 数量
    price=10.0         # 价格（None=市价）
)
```

**返回字段**：
```python
{
    'order_id': '600000_buy_20260209120000',
    'symbol': '600000',
    'action': 'buy',
    'quantity': 100,
    'price': 10.0,
    'order_time': datetime(...),
    'status': 'submitted',           # pending/submitted/filled/rejected/error
    'broker_order_id': '123456',     # 券商订单号
    'filled_price': 10.0
}
```

---

## 六、常见问题

### Q1: easytrader 安装失败？

**A**: 尝试以下方法：

```bash
# 方法1：使用国内镜像
pip install easytrader -i https://pypi.tuna.tsinghua.edu.cn/simple

# 方法2：升级pip后重试
python -m pip install --upgrade pip
pip install easytrader

# 方法3：从源码安装
git clone https://github.com/shidenggui/easytrader.git
cd easytrader
pip install -e .
```

---

### Q2: 券商连接失败？

**A**: 检查以下项：

1. **配置文件路径**：确保 `ths.json` 或 `tdx.json` 存在
2. **客户端路径**：确保 `exe_path` 指向正确的客户端程序
3. **账号密码**：确认账号密码正确
4. **客户端版本**：确保使用最新版本的券商客户端
5. **防火墙**：检查防火墙是否阻止了连接

---

### Q3: 下单失败？

**A**: 可能的原因：

1. **资金不足**：检查账户可用资金
2. **持仓不足**：卖出时检查持仓数量
3. **交易时间**：确保在交易时间内（9:30-11:30, 13:00-15:00）
4. **涨跌停**：价格超出涨跌停限制
5. **股票停牌**：股票处于停牌状态

---

### Q4: 如何查看详细日志？

**A**: 修改 `config.py` 中的日志级别：

```python
LOG_LEVEL = 'DEBUG'  # 显示详细日志
```

---

### Q5: 支持哪些订单类型？

**A**: 当前支持：

- ✅ 限价单（指定价格）
- ✅ 市价单（price=None）
- ❌ 条件单（暂不支持）
- ❌ 止损单（暂不支持）

---

## 七、安全建议

### ⚠️ 重要提示

1. **配置文件安全**：
   - 不要将配置文件提交到 Git
   - 使用 `.gitignore` 忽略 `*.json` 文件
   - 定期更改密码

2. **小额测试**：
   - 首次使用时，使用小额资金测试
   - 确认系统稳定后再增加资金

3. **风险控制**：
   - 严格执行止损策略
   - 设置单笔交易上限
   - 不要过度依赖自动化

4. **监控告警**：
   - 启用微信/邮件通知
   - 定期检查交易日志
   - 异常情况及时人工介入

---

## 八、故障排查

### 8.1 启用调试模式

```python
import logging
logging.basicConfig(level=logging.DEBUG)

from live_trading import LiveTradingEngine
engine = LiveTradingEngine(mode='live')
engine.connect_broker()
```

### 8.2 测试 easytrader

```python
import easytrader

# 测试连接
user = easytrader.use('ths')
user.prepare('ths.json')

# 测试获取账户
print(user.balance)

# 测试获取持仓
print(user.position)
```

### 8.3 查看日志文件

```bash
# 查看最新日志
tail -f logs/quant_trading.log

# Windows
type logs\quant_trading.log
```

---

## 九、进阶配置

### 9.1 多账户支持

```python
# 配置多个账户
BROKER_ACCOUNTS = {
    'account1': {
        'type': 'ths',
        'config_file': 'ths_account1.json'
    },
    'account2': {
        'type': 'tdx',
        'config_file': 'tdx_account2.json'
    }
}

# 使用指定账户
engine = LiveTradingEngine(mode='live', account='account1')
```

### 9.2 自定义交易策略

```python
class MyStrategy:
    def __init__(self, engine):
        self.engine = engine

    def run(self):
        # 获取账户信息
        account = self.engine.get_account_info()

        # 获取持仓
        positions = self.engine.get_positions()

        # 执行交易逻辑
        if account['cash'] > 10000:
            self.engine.place_order('600000', 'buy', 100, 10.0)

# 使用策略
engine = LiveTradingEngine(mode='live')
engine.connect_broker()

strategy = MyStrategy(engine)
strategy.run()
```

---

## 十、参考资源

- **easytrader 官方文档**: https://github.com/shidenggui/easytrader
- **easytrader 问题反馈**: https://github.com/shidenggui/easytrader/issues
- **量化交易社区**: https://www.joinquant.com/
- **本项目文档**: README.md

---

## 十一、更新日志

### v1.0 (2026-02-09)
- ✅ 集成 easytrader 库
- ✅ 支持同花顺、通达信
- ✅ 实现账户查询、持仓查询、下单功能
- ✅ 添加错误处理和日志记录
- ✅ 支持交易通知（微信/邮件）

---

**配置完成后，请务必先在模拟模式下充分测试！**

**实盘交易有风险，投资需谨慎！**
