# 量化交易系统 - 架构设计文档

## 📐 系统架构

### 整体架构图

```
┌─────────────────────────────────────────────────────────────┐
│                      量化交易系统                              │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │  数据层      │  │  策略层      │  │  执行层      │      │
│  │ Data Layer   │  │Strategy Layer│  │Execution Layer│     │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
│         │                  │                  │              │
│         ▼                  ▼                  ▼              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │  风控层      │  │  回测层      │  │  监控层      │      │
│  │  Risk Layer  │  │Backtest Layer│  │Monitor Layer │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
│         │                  │                  │              │
│         └──────────────────┴──────────────────┘              │
│                           │                                   │
│                           ▼                                   │
│                  ┌──────────────┐                            │
│                  │  基础设施层   │                            │
│                  │Infrastructure │                            │
│                  └──────────────┘                            │
└─────────────────────────────────────────────────────────────┘
```

---

## 1. 数据层 (Data Layer)

### 职责
- 数据获取
- 数据清洗
- 数据存储
- 数据缓存

### 核心模块

#### 1.1 DataFetcher (data_get.py)
```python
class DataFetcher:
    """数据获取器"""
    - fetch_data()          # 获取市场数据
    - clean_data()          # 清洗数据
    - add_indicators()      # 添加技术指标
    - validate_data()       # 验证数据
```

**数据流**:
```
API/数据源 → DataFetcher → 数据清洗 → 技术指标 → 缓存 → 策略层
```

#### 1.2 DataCache (performance_optimizer.py)
```python
class DataCache:
    """多层缓存系统"""
    - 内存缓存 (LRU)
    - 磁盘缓存 (Pickle)
    - 缓存失效策略
```

**缓存层级**:
```
请求 → 内存缓存 → 磁盘缓存 → 数据源
       (最快)     (较快)     (最慢)
```

---

## 2. 策略层 (Strategy Layer)

### 职责
- 策略实现
- 信号生成
- 参数优化

### 核心模块

#### 2.1 基础策略 (strategy.py)
```python
# 5个基础策略
- MACrossStrategy          # 均线交叉
- BollingerBandsStrategy   # 布林带
- MACDStrategy             # MACD
- KDJStrategy              # KDJ
- TurtleStrategy           # 海龟
```

#### 2.2 高级策略 (strategy_advanced.py)
```python
# 3个高级策略
- RSIStrategy              # RSI超买超卖
- MeanReversionStrategy    # 均值回归
- MultiFactorStrategy      # 多因子
```

**策略架构**:
```
┌─────────────────────────────────────┐
│         BaseStrategy                 │
│  (Backtrader Strategy基类)           │
├─────────────────────────────────────┤
│  - __init__()    # 初始化指标        │
│  - next()        # 策略主逻辑        │
│  - notify_order()# 订单通知          │
│  - stop()        # 策略结束          │
└─────────────────────────────────────┘
           │
           ├─→ MACrossStrategy
           ├─→ RSIStrategy
           └─→ MultiFactorStrategy
```

---

## 3. 风控层 (Risk Layer)

### 职责
- 风险监控
- 仓位管理
- 止损止盈
- 风险评估

### 核心模块

#### 3.1 基础风控 (risk_control.py)
```python
class RiskController:
    """风控管理器"""
    - check_pre_trade()     # 事前风控
    - monitor_position()    # 事中监控
    - generate_report()     # 事后报告
```

#### 3.2 高级风控 (risk_control_advanced.py)
```python
# 4个高级风控组件
- DynamicRiskAdjuster      # 动态参数调整
- RiskMetricsCalculator    # 风险指标计算
- RiskBudgetManager        # 风险预算管理
- StressTester             # 压力测试
```

**风控流程**:
```
开仓前 → 事前风控检查 → 通过 → 执行交易
         │                      │
         │                      ▼
         │              持仓监控 → 触发条件 → 平仓
         │                      │
         └─ 不通过 → 拒绝交易   └─ 正常持有
```

---

## 4. 回测层 (Backtest Layer)

### 职责
- 历史回测
- 性能评估
- 参数优化

### 核心模块

#### 4.1 回测引擎 (backtest.py)
```python
class BacktestEngine:
    """回测引擎"""
    - setup()               # 初始化
    - run()                 # 运行回测
    - analyze()             # 分析结果
    - plot()                # 绘制图表
```

**回测流程**:
```
1. 加载历史数据
2. 初始化策略
3. 逐日模拟交易
4. 记录交易结果
5. 计算性能指标
6. 生成报告
```

---

## 5. 执行层 (Execution Layer)

### 职责
- 订单管理
- 交易执行
- 滑点模拟
- 手续费计算

### 核心模块

#### 5.1 订单管理
```python
# Backtrader内置
- Order              # 订单对象
- Broker             # 经纪商模拟
- Commission         # 手续费模型
```

**订单生命周期**:
```
创建 → 提交 → 接受 → 执行 → 完成
       │      │      │      │
       └──────┴──────┴──────┴─→ 取消/拒绝
```

---

## 6. 监控层 (Monitor Layer)

### 职责
- 性能监控
- 日志记录
- 通知推送
- 报告生成

### 核心模块

#### 6.1 日志系统 (log_manager.py)
```python
class LogManager:
    """日志管理器"""
    - 按大小轮转
    - 按时间轮转
    - 自动压缩
    - 自动清理
```

#### 6.2 通知系统
```python
# 多渠道通知
- WeChatNotifier     # 微信通知
- EmailNotifier      # 邮件通知
- NotificationManager# 通知管理器
```

---

## 7. 基础设施层 (Infrastructure)

### 7.1 配置管理

```python
# config.py - 全局配置
- 交易参数
- 策略参数
- 风控参数
- 系统参数

# config_loader.py - 环境变量加载
- 敏感信息管理
- 配置验证
```

### 7.2 错误处理

```python
# error_handler.py
- RetryDecorator     # 重试装饰器
- CircuitBreaker     # 熔断器
- ErrorHandler       # 错误处理器
```

### 7.3 性能优化

```python
# performance_optimizer.py
- DataCache          # 数据缓存
- ParallelProcessor  # 并行处理
- VectorizedCalculator # 向量化计算
- MemoryOptimizer    # 内存优化
```

---

## 数据流图

### 完整数据流

```
┌─────────────┐
│  数据源API  │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│ DataFetcher │ ←─── 缓存命中
│  数据获取   │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  数据清洗   │
│  技术指标   │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  策略分析   │ ←─── 策略参数
│  信号生成   │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  风控检查   │ ←─── 风控规则
│  仓位管理   │
└──────┬──────┘
       │
       ├─ 通过 ─→ ┌─────────────┐
       │          │  订单执行   │
       │          └──────┬──────┘
       │                 │
       └─ 拒绝 ─→ 记录日志
                         │
                         ▼
                  ┌─────────────┐
                  │  持仓监控   │
                  │  风险管理   │
                  └──────┬──────┘
                         │
                         ▼
                  ┌─────────────┐
                  │  报告生成   │
                  │  通知推送   │
                  └─────────────┘
```

---

## 模块依赖关系

```
config.py (配置中心)
    │
    ├─→ data_get.py (数据获取)
    │       │
    │       └─→ performance_optimizer.py (性能优化)
    │
    ├─→ strategy.py (基础策略)
    │       │
    │       └─→ strategy_advanced.py (高级策略)
    │
    ├─→ risk_control.py (基础风控)
    │       │
    │       └─→ risk_control_advanced.py (高级风控)
    │
    ├─→ backtest.py (回测引擎)
    │
    ├─→ log_manager.py (日志管理)
    │
    └─→ error_handler.py (错误处理)
```

---

## 设计模式

### 1. 策略模式 (Strategy Pattern)
```python
# 策略接口统一，可灵活切换
cerebro.addstrategy(MACrossStrategy)  # 策略A
cerebro.addstrategy(RSIStrategy)      # 策略B
```

### 2. 装饰器模式 (Decorator Pattern)
```python
# 功能增强
@cached(expire_seconds=3600)
@retry_on_exception(max_retries=3)
def fetch_data(symbol):
    return api.get(symbol)
```

### 3. 工厂模式 (Factory Pattern)
```python
# 策略工厂
def get_strategy(name):
    strategies = {
        'ma_cross': MACrossStrategy,
        'rsi': RSIStrategy,
    }
    return strategies[name]
```

### 4. 单例模式 (Singleton Pattern)
```python
# 全局缓存实例
_global_cache = None

def get_cache():
    global _global_cache
    if _global_cache is None:
        _global_cache = DataCache()
    return _global_cache
```

### 5. 观察者模式 (Observer Pattern)
```python
# 通知系统
class NotificationManager:
    def __init__(self):
        self.notifiers = []

    def add_notifier(self, notifier):
        self.notifiers.append(notifier)

    def notify_all(self, message):
        for notifier in self.notifiers:
            notifier.send(message)
```

---

## 性能优化策略

### 1. 缓存策略
```
L1: 内存缓存 (最快，容量小)
L2: 磁盘缓存 (较快，容量大)
L3: 数据源   (最慢，实时数据)
```

### 2. 并行处理
```python
# 多标的并行分析
processor = ParallelProcessor(max_workers=4)
results = processor.map(analyze_stock, symbols)
```

### 3. 向量化计算
```python
# NumPy/Pandas向量化
df['MA5'] = df['close'].rolling(window=5).mean()  # 快
# vs
for i in range(len(df)):  # 慢
    df.loc[i, 'MA5'] = df['close'][i-5:i].mean()
```

### 4. 内存优化
```python
# 数据类型降级
df['int_col'] = df['int_col'].astype('int8')      # int64 → int8
df['float_col'] = df['float_col'].astype('float32')  # float64 → float32
```

---

## 扩展性设计

### 1. 新增策略
```python
# 继承BaseStrategy
class MyStrategy(bt.Strategy):
    def __init__(self):
        # 初始化指标
        pass

    def next(self):
        # 策略逻辑
        pass
```

### 2. 新增数据源
```python
# 实现DataFetcher接口
class CustomDataFetcher(DataFetcher):
    def _fetch_from_source(self):
        # 自定义数据获取逻辑
        pass
```

### 3. 新增风控规则
```python
# 扩展RiskController
class CustomRiskController(RiskController):
    def check_custom_rule(self):
        # 自定义风控规则
        pass
```

---

## 安全性设计

### 1. 敏感信息管理
```python
# 环境变量存储
WECHAT_SENDKEY = os.getenv('WECHAT_SENDKEY')
TUSHARE_TOKEN = os.getenv('TUSHARE_TOKEN')
```

### 2. 错误处理
```python
# 多层错误处理
try:
    result = risky_operation()
except SpecificError as e:
    logger.error(f"Error: {e}")
    return fallback_value
```

### 3. 数据验证
```python
# 输入验证
def validate_symbol(symbol):
    if not symbol or len(symbol) != 6:
        raise ValueError("Invalid symbol")
```

---

## 可维护性设计

### 1. 模块化
- 每个模块职责单一
- 模块间低耦合
- 接口清晰明确

### 2. 文档化
- 代码注释
- API文档
- 架构文档

### 3. 测试覆盖
- 单元测试 85个
- 覆盖率 85%+
- 持续集成就绪

---

## 总结

本系统采用**分层架构**设计，各层职责清晰，模块间低耦合高内聚。通过合理运用设计模式和性能优化策略，实现了高性能、高可靠性、易扩展的量化交易系统。

**核心优势**:
- ✅ 模块化设计，易于扩展
- ✅ 多层缓存，性能优异
- ✅ 完善的风控体系
- ✅ 全面的测试覆盖
- ✅ 详细的文档支持
