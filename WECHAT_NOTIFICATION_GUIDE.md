# 微信通知系统使用文档

## 功能概述

微信通知系统可以实时推送交易信号和风险预警到您的微信，让您随时随地掌握账户动态。

**支持的通知类型**:
- ✅ 交易信号通知（买入/卖出）
- ✅ 风险预警通知（浮亏/回撤）
- ✅ 严重风险通知（触发清仓/暂停交易）
- ✅ 系统状态通知

---

## 快速开始

### 1. 获取Server酱SendKey

1. 访问 [Server酱官网](https://sct.ftqq.com/)
2. 使用微信扫码登录
3. 绑定微信号
4. 复制您的SendKey（格式：SCT开头的字符串）

### 2. 配置SendKey

打开 `config.py` 文件，找到通知配置部分：

```python
# 通知系统配置
ENABLE_NOTIFICATIONS = True                    # 启用通知系统
NOTIFICATION_CHANNELS = ['wechat']             # 通知渠道

# 微信通知配置（Server酱）
WECHAT_SENDKEY = 'SCT313639TAqCViEgiZgkhJxDPhzuHsSZm'  # 填入您的SendKey

# 通知级别配置
NOTIFY_ON_TRADE = True           # 交易时通知
NOTIFY_ON_RISK_WARNING = True    # 风险预警通知
NOTIFY_ON_RISK_CRITICAL = True   # 严重风险通知
```

### 3. 测试通知功能

运行测试脚本验证配置是否正确：

```bash
python test_wechat_notification.py
```

如果配置正确，您将在微信收到4条测试消息：
1. 系统测试通知
2. 交易信号通知
3. 风险预警通知
4. 严重风险通知

---

## 通知场景

### 场景1: 交易信号通知

**触发条件**: 策略产生买入或卖出信号时

**通知内容**:
```
⚠️ 交易信号 - 买入510300

级别: WARNING
时间: 2026-02-08 14:30:00

详情:
标的代码: 510300 (沪深300ETF)
交易方向: 买入
交易价格: 4.523元
交易数量: 1000股
交易金额: 4,523元

策略: 海龟交易策略
信号: 突破20日最高价
```

**配置控制**:
```python
NOTIFY_ON_TRADE = True  # 设置为False可关闭交易通知
```

### 场景2: 风险预警通知

**触发条件**:
- 单标的浮亏超过5%
- 总账户回撤超过8%
- 仓位超过70%

**通知内容**:
```
⚠️ 风险预警

级别: WARNING
时间: 2026-02-08 15:00:00

详情:
单标的浮亏预警: -7.14%

时间: 2026-02-08 15:00:00
级别: WARNING

请及时关注账户风险状况！
```

**配置控制**:
```python
NOTIFY_ON_RISK_WARNING = True  # 设置为False可关闭风险预警
```

### 场景3: 严重风险通知

**触发条件**:
- 单标的浮亏达到10%（触发止损）
- 总账户回撤达到10%（触发清仓）

**通知内容**:
```
🚨 严重风险 - 触发清仓

级别: CRITICAL
时间: 2026-02-08 16:00:00

详情:
总账户回撤达到限制: -10.00%, 触发清仓

时间: 2026-02-08 16:00:00
级别: CRITICAL

请及时关注账户风险状况！
```

**配置控制**:
```python
NOTIFY_ON_RISK_CRITICAL = True  # 设置为False可关闭严重风险通知
```

---

## 实盘使用

### 启动实盘监控（带通知）

```bash
# 实盘模拟模式（推荐先用此模式测试）
python main.py --mode live --simulation

# 真实实盘模式
python main.py --mode live
```

系统运行时，会自动在以下情况发送微信通知：
1. 产生买入/卖出信号时
2. 触发风险预警时
3. 触发严重风险时

### 通知频率控制

为避免通知过于频繁，系统已内置以下控制：
- 同一风险预警在1小时内只通知一次
- 交易信号每次都通知（不重复）
- 严重风险每次都通知（重要）

---

## 高级配置

### 自定义通知级别

在 `config.py` 中可以细粒度控制通知：

```python
# 只接收交易信号和严重风险通知
NOTIFY_ON_TRADE = True
NOTIFY_ON_RISK_WARNING = False  # 关闭普通风险预警
NOTIFY_ON_RISK_CRITICAL = True

# 只接收风险通知，不接收交易信号
NOTIFY_ON_TRADE = False
NOTIFY_ON_RISK_WARNING = True
NOTIFY_ON_RISK_CRITICAL = True

# 关闭所有通知
ENABLE_NOTIFICATIONS = False
```

### 添加邮件通知（可选）

如果需要同时接收邮件通知，可以配置：

```python
NOTIFICATION_CHANNELS = ['wechat', 'email']  # 同时启用微信和邮件

# 邮件通知配置
EMAIL_SMTP_SERVER = 'smtp.qq.com'
EMAIL_SMTP_PORT = 465
EMAIL_SENDER = 'your_email@qq.com'
EMAIL_PASSWORD = 'your_auth_code'  # QQ邮箱授权码
EMAIL_RECEIVER = 'your_email@qq.com'
```

---

## 常见问题

### Q1: 没有收到微信通知？

**检查清单**:
1. ✅ WECHAT_SENDKEY是否正确配置
2. ✅ ENABLE_NOTIFICATIONS是否为True
3. ✅ 'wechat'是否在NOTIFICATION_CHANNELS中
4. ✅ 网络连接是否正常
5. ✅ Server酱服务是否可用（访问 https://sct.ftqq.com/ 查看状态）

**测试方法**:
```bash
python test_wechat_notification.py
```

### Q2: 通知太频繁怎么办？

**解决方案**:
1. 关闭普通风险预警，只保留严重风险通知：
   ```python
   NOTIFY_ON_RISK_WARNING = False
   NOTIFY_ON_RISK_CRITICAL = True
   ```

2. 只接收交易信号：
   ```python
   NOTIFY_ON_TRADE = True
   NOTIFY_ON_RISK_WARNING = False
   NOTIFY_ON_RISK_CRITICAL = False
   ```

### Q3: Server酱免费版有限制吗？

**限制说明**:
- 免费版每天最多发送5条消息
- 如需更多，可升级到付费版（每月5元，每天1000条）
- 详情查看：https://sct.ftqq.com/

### Q4: 可以发送到多个微信号吗？

**解决方案**:
- Server酱免费版只能绑定1个微信号
- 如需发送到多个微信号，可以：
  1. 使用企业微信群机器人（需要修改wechat_notifier.py）
  2. 使用邮件通知作为补充

### Q5: 通知消息可以自定义吗？

**自定义方法**:
修改 `live_trading.py` 中的 `_send_trade_notification` 方法：

```python
def _send_trade_notification(self, action, symbol, quantity, price, amount):
    """自定义交易通知内容"""
    message = f"""
**您的自定义内容**
标的: {symbol}
操作: {action}
价格: {price}
数量: {quantity}
金额: {amount}
"""
    self.notification_manager.send(
        title=f'交易信号 - {action}{symbol}',
        message=message,
        level='WARNING'
    )
```

---

## 测试结果

### 测试环境
- 系统: Windows 10
- Python: 3.8+
- Server酱: 免费版

### 测试结果
```
============================================================
微信通知系统测试
============================================================

【配置检查】
通知系统启用: True
通知渠道: ['wechat']
SendKey配置: 已配置

【初始化通知管理器】
[OK] 微信通知器已启用

【测试1: 信息通知】
发送结果: [OK] 成功

【测试2: 交易信号通知】
发送结果: [OK] 成功

【测试3: 风险预警通知】
发送结果: [OK] 成功

【测试4: 严重风险通知】
发送结果: [OK] 成功

============================================================
测试完成
============================================================

[OK] 所有测试通过！
请检查您的微信，应该收到4条测试消息。
```

---

## 技术架构

### 系统组件

```
notifier.py                 # 通知系统基类
├── Notifier               # 抽象基类
├── NotificationManager    # 通知管理器
└── NotificationLevel      # 通知级别常量

wechat_notifier.py         # 微信通知实现
└── WeChatNotifier         # Server酱实现

live_trading.py            # 实盘交易模块
└── _send_trade_notification()  # 交易通知

risk_control.py            # 风控模块
└── _send_risk_notification()   # 风险通知
```

### 通知流程

```
交易信号/风险事件
    ↓
NotificationManager.send()
    ↓
WeChatNotifier.send()
    ↓
Server酱API
    ↓
微信推送
```

---

## 下一步

微信通知系统已完成并测试通过！您可以：

1. **立即使用**: 运行实盘监控，开始接收微信通知
   ```bash
   python main.py --mode live --simulation
   ```

2. **继续完善**: 实施其他功能
   - Web可视化界面
   - 多标的支持
   - 邮件通知系统

3. **优化配置**: 根据实际使用情况调整通知级别和频率

---

**文档版本**: 1.0
**更新时间**: 2026-02-08
**状态**: ✅ 已完成并测试通过
