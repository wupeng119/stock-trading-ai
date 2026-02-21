# 实盘交易功能实现指南

## ⚠️ 当前状态

**实盘交易功能未完整实现**，仅支持模拟交易。如需真实交易，需要自行完成券商API对接。

---

## 📋 未实现功能清单

### 1. 券商API对接

**文件**: `live_trading.py`

| 行号 | 功能 | 状态 | 说明 |
|------|------|------|------|
| 98 | 通达信API连接 | ❌ TODO | 需要使用 pytdx 库实现 |
| 104 | 同花顺API连接 | ❌ TODO | 需要使用官方SDK实现 |
| 126 | 账户信息查询 | ❌ TODO | 获取资金、持仓等信息 |
| 141 | 持仓信息查询 | ❌ TODO | 获取当前持仓详情 |
| 228 | 真实下单 | ❌ TODO | 执行买入/卖出操作 |

### 2. 其他未实现功能

| 文件 | 行号 | 功能 | 说明 |
|------|------|------|------|
| `smart_trading_system.py` | 275 | OCR识别持仓 | 从券商软件截图识别持仓 |
| `src/realtime/prediction_service.py` | 120 | 实时数据源 | 接入实时行情数据 |

---

## 🚀 实现方案

### 方案1: 通达信API（推荐）

**优点**:
- 免费使用
- 有成熟的Python库（pytdx）
- 社区支持好

**实现步骤**:

#### 1. 安装依赖

```bash
pip install pytdx
```

#### 2. 修改 `live_trading.py`

在第98行附近，替换TODO为实际实现：

```python
def connect_broker(self):
    """连接券商API"""
    if self.mode == 'simulation':
        logger.info("模拟模式：无需连接券商API")
        return True

    broker_type = config.BROKER_API['type']

    if broker_type == 'tdx':
        logger.info("连接通达信API...")
        try:
            from pytdx.hq import TdxHq_API

            # 创建API实例
            self.broker_api = TdxHq_API()

            # 连接服务器
            host = config.BROKER_API['host']
            port = config.BROKER_API['port']

            if self.broker_api.connect(host, port):
                logger.info(f"通达信API连接成功: {host}:{port}")
                return True
            else:
                logger.error("通达信API连接失败")
                return False

        except Exception as e:
            logger.error(f"通达信API连接异常: {e}")
            return False

    # ... 其他券商实现
```

#### 3. 实现账户查询

在第126行附近：

```python
def get_account_info(self):
    """获取账户信息"""
    if self.mode == 'simulation':
        return self.account_info

    # 实盘模式：从券商API获取
    try:
        if self.broker_api:
            # 使用pytdx获取账户信息
            # 注意：pytdx主要用于行情，交易需要其他接口
            # 这里需要根据实际券商API调整

            # 示例代码（需要根据实际API调整）
            account_data = self.broker_api.get_account_info()

            return {
                'cash': account_data.get('available_cash', 0),
                'total_value': account_data.get('total_assets', 0),
                'positions': account_data.get('positions', {})
            }
    except Exception as e:
        logger.error(f"获取账户信息失败: {e}")

    return self.account_info
```

#### 4. 实现下单功能

在第228行附近：

```python
def place_order(self, symbol, action, quantity, price=None):
    """下单"""
    # ... 前面的代码保持不变 ...

    if self.mode == 'simulation':
        # 模拟成交逻辑（保持不变）
        pass
    else:
        # 实盘模式：调用券商API
        try:
            if self.broker_api:
                # 根据实际券商API调整
                if action == 'buy':
                    result = self.broker_api.buy(
                        symbol=symbol,
                        price=price,
                        quantity=quantity
                    )
                elif action == 'sell':
                    result = self.broker_api.sell(
                        symbol=symbol,
                        price=price,
                        quantity=quantity
                    )

                if result.get('success'):
                    order['status'] = 'filled'
                    order['filled_price'] = result.get('price')
                    logger.info(f"下单成功: {result}")
                else:
                    order['status'] = 'rejected'
                    logger.error(f"下单失败: {result.get('message')}")

        except Exception as e:
            logger.error(f"下单异常: {e}")
            order['status'] = 'error'

    # 记录交易日志
    self.trade_log.append(order)
    return order
```

---

### 方案2: 同花顺API

**优点**:
- 功能完整
- 官方支持

**缺点**:
- 需要申请权限
- 可能收费

**实现步骤**:

1. 申请同花顺API权限
2. 下载官方SDK
3. 参考官方文档实现接口
4. 在 `live_trading.py` 第104行实现连接逻辑

---

### 方案3: 其他券商

根据你使用的券商，查阅官方API文档：

- **华泰证券**: 华泰证券API
- **中信证券**: 中信证券API
- **国泰君安**: 国泰君安API
- **其他**: 查询券商官网

---

## 🧪 测试流程

### 1. 单元测试

创建测试文件 `test_live_trading_real.py`:

```python
import unittest
from live_trading import LiveTradingEngine

class TestLiveTradingReal(unittest.TestCase):

    def setUp(self):
        """初始化测试环境"""
        self.engine = LiveTradingEngine(mode='live')

    def test_connect_broker(self):
        """测试券商连接"""
        result = self.engine.connect_broker()
        self.assertTrue(result, "券商连接失败")

    def test_get_account_info(self):
        """测试账户查询"""
        account = self.engine.get_account_info()
        self.assertIsNotNone(account, "账户信息为空")
        self.assertIn('cash', account, "缺少现金字段")

    def test_place_order_buy(self):
        """测试买入下单"""
        # 使用小金额测试
        order = self.engine.place_order('510300', 'buy', 100, 4.5)
        self.assertEqual(order['status'], 'filled', "下单失败")

if __name__ == '__main__':
    unittest.main()
```

### 2. 集成测试

```bash
# 1. 测试连接
python -c "from live_trading import LiveTradingEngine; e = LiveTradingEngine('live'); print(e.connect_broker())"

# 2. 测试账户查询
python -c "from live_trading import LiveTradingEngine; e = LiveTradingEngine('live'); e.connect_broker(); print(e.get_account_info())"

# 3. 测试小额下单（谨慎！）
# python test_live_trading_real.py
```

### 3. 模拟环境测试

在实盘前，先在模拟环境测试至少1-2周：

```bash
python main.py --mode live --simulation
```

---

## ⚠️ 风险提示

### 实盘前必读

1. **充分测试**
   - 单元测试通过
   - 集成测试通过
   - 模拟交易至少2周
   - 验证所有功能正常

2. **小资金测试**
   - 首次使用最小金额（如1000元）
   - 观察1-2周
   - 确认无问题后逐步增加

3. **风险控制**
   - 设置严格的止损
   - 限制单次交易金额
   - 限制总仓位
   - 定期检查系统运行状态

4. **异常处理**
   - 网络断线怎么办？
   - API调用失败怎么办？
   - 数据异常怎么办？
   - 确保有应急预案

5. **法律合规**
   - 确认券商API使用合法
   - 遵守交易规则
   - 不要使用高频交易（可能违规）

---

## 📚 参考资源

### Python库

- **pytdx**: https://github.com/rainx/pytdx
  - 通达信行情接口
  - 免费使用
  - 社区活跃

- **easytrader**: https://github.com/shidenggui/easytrader
  - 多券商支持
  - 简单易用
  - 需要配合券商客户端

- **vnpy**: https://github.com/vnpy/vnpy
  - 专业量化交易平台
  - 功能完整
  - 学习曲线较陡

### 文档

- 通达信API文档: http://www.tdx.com.cn/
- 同花顺API文档: https://www.10jqka.com.cn/
- Python量化交易教程: https://www.joinquant.com/

---

## 🆘 常见问题

### Q1: pytdx只能获取行情，不能交易？

**A**: 是的，pytdx主要用于获取行情数据。真实交易需要：
- 使用券商官方API
- 或使用 easytrader 配合券商客户端
- 或使用专业平台如 vnpy

### Q2: 如何获取券商API权限？

**A**:
1. 联系你的券商客户经理
2. 申请API交易权限
3. 可能需要满足资金要求
4. 可能需要签署协议

### Q3: 实盘交易有哪些风险？

**A**:
- 软件bug导致错误交易
- 网络问题导致交易失败
- 策略失效导致亏损
- API限制导致无法交易
- **建议充分测试后谨慎使用**

### Q4: 可以使用模拟盘测试吗？

**A**: 可以，推荐流程：
1. 先用本系统的模拟模式测试
2. 再用券商提供的模拟盘测试
3. 最后小资金实盘测试

---

## ✅ 实现检查清单

完成实盘功能后，请检查：

- [ ] 券商API连接成功
- [ ] 账户信息查询正常
- [ ] 持仓信息查询正常
- [ ] 买入下单功能正常
- [ ] 卖出下单功能正常
- [ ] 订单状态查询正常
- [ ] 异常处理完善
- [ ] 日志记录完整
- [ ] 单元测试通过
- [ ] 集成测试通过
- [ ] 模拟交易测试通过（至少2周）
- [ ] 小资金实盘测试通过
- [ ] 风险控制措施到位
- [ ] 应急预案准备好

---

## 📞 技术支持

如有问题，建议：

1. 查阅券商官方API文档
2. 参考 pytdx/easytrader 等开源项目
3. 在相关社区提问（如知乎、GitHub）
4. 咨询专业的量化交易开发者

---

**最后更新**: 2026-02-09
**维护者**: 量化交易系统开发团队

**免责声明**: 本指南仅供参考，实盘交易风险自负。
