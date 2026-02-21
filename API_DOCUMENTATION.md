# 量化交易系统 - API文档

## 📚 文档概述

本文档提供系统所有模块的API接口说明，包括函数签名、参数说明、返回值和使用示例。

---

## 目录

1. [数据获取模块](#数据获取模块)
2. [策略模块](#策略模块)
3. [风控模块](#风控模块)
4. [回测模块](#回测模块)
5. [性能优化模块](#性能优化模块)
6. [工具模块](#工具模块)

---

## 数据获取模块

### DataFetcher

数据获取器类，用于获取和处理市场数据。

#### 初始化

```python
DataFetcher(symbol='510300', start_date='2024-01-01', end_date='2024-12-31')
```

**参数**:
- `symbol` (str): 股票/ETF代码
- `start_date` (str): 开始日期，格式'YYYY-MM-DD'
- `end_date` (str): 结束日期，格式'YYYY-MM-DD'

**示例**:
```python
from data_get import DataFetcher

fetcher = DataFetcher(
    symbol='510300',
    start_date='2024-01-01',
    end_date='2024-12-31'
)
```

---

#### fetch_data()

获取市场数据。

```python
fetch_data(use_cache=True) -> pd.DataFrame
```

**参数**:
- `use_cache` (bool): 是否使用缓存，默认True

**返回**:
- `pd.DataFrame`: 包含OHLCV数据的DataFrame

**列名**:
- `open`: 开盘价
- `high`: 最高价
- `low`: 最低价
- `close`: 收盘价
- `volume`: 成交量

**示例**:
```python
# 获取数据
data = fetcher.fetch_data(use_cache=True)

print(data.head())
#             open   high    low  close    volume
# 2024-01-01  3.50   3.55   3.48   3.52  10000000
# 2024-01-02  3.52   3.58   3.50   3.56  12000000
```

---

#### clean_data()

清洗数据，处理缺失值和异常值。

```python
clean_data() -> pd.DataFrame
```

**返回**:
- `pd.DataFrame`: 清洗后的数据

**处理逻辑**:
1. 删除重复行
2. 填充缺失值（前向填充）
3. 删除异常值（超过3倍标准差）

**示例**:
```python
# 清洗数据
clean_data = fetcher.clean_data()
```

---

#### add_indicators()

添加技术指标。

```python
add_indicators() -> pd.DataFrame
```

**返回**:
- `pd.DataFrame`: 包含技术指标的数据

**添加的指标**:
- `ma_short`: 短期均线（默认10日）
- `ma_long`: 长期均线（默认20日）
- `volume_ma`: 成交量均线（默认5日）
- `rsi`: RSI指标（默认14日）
- `macd`: MACD指标
- `bollinger_upper`: 布林带上轨
- `bollinger_lower`: 布林带下轨

**示例**:
```python
# 添加技术指标
data_with_indicators = fetcher.add_indicators()

print(data_with_indicators.columns)
# Index(['open', 'high', 'low', 'close', 'volume',
#        'ma_short', 'ma_long', 'volume_ma', 'rsi', ...])
```

---

#### validate_data()

验证数据完整性。

```python
validate_data() -> Tuple[bool, str]
```

**返回**:
- `bool`: 是否通过验证
- `str`: 验证消息

**验证规则**:
1. 数据量 >= 60行
2. 无缺失值
3. 价格 > 0
4. 成交量 >= 0

**示例**:
```python
is_valid, message = fetcher.validate_data()

if is_valid:
    print("数据验证通过")
else:
    print(f"数据验证失败: {message}")
```

---

## 策略模块

### MACrossStrategy

均线交叉策略。

#### 参数

```python
MACrossStrategy(
    short_period=10,      # 短期均线周期
    long_period=20,       # 长期均线周期
    stop_loss=0.05,       # 止损比例
    take_profit=0.10,     # 止盈比例
    max_position=0.30     # 最大仓位
)
```

**交易逻辑**:
- **开仓**: 短期均线上穿长期均线（金叉）
- **平仓**: 短期均线下穿长期均线（死叉）或触及止损/止盈

**示例**:
```python
import backtrader as bt
from strategy import MACrossStrategy

cerebro = bt.Cerebro()
cerebro.addstrategy(
    MACrossStrategy,
    short_period=10,
    long_period=20,
    stop_loss=0.05
)
```

---

### RSIStrategy

RSI超买超卖策略。

#### 参数

```python
RSIStrategy(
    rsi_period=14,           # RSI周期
    rsi_oversold=30,         # 超卖阈值
    rsi_overbought=70,       # 超买阈值
    ma_filter_period=50,     # 趋势过滤均线
    stop_loss=0.05,          # 止损比例
    take_profit=0.10         # 止盈比例
)
```

**交易逻辑**:
- **开仓**: RSI < 30（超卖）且价格在50日均线上方
- **平仓**: RSI > 70（超买）或触及止损/止盈

**示例**:
```python
from strategy_advanced import RSIStrategy

cerebro.addstrategy(
    RSIStrategy,
    rsi_oversold=30,
    rsi_overbought=70
)
```

---

### MultiFactorStrategy

多因子综合策略。

#### 参数

```python
MultiFactorStrategy(
    ma_short=10,              # 短期均线
    ma_long=20,               # 长期均线
    rsi_period=14,            # RSI周期
    volume_threshold=1.5,     # 成交量阈值
    score_threshold=2,        # 买入得分阈值
    stop_loss=0.06,           # 止损比例
    take_profit=0.12          # 止盈比例
)
```

**评分系统**:
- 趋势因子: MA交叉 (+1/-1)
- 动量因子: RSI超卖/超买 (+1/-1)
- 成交量因子: 成交量放大 (+1/-1)
- **总分 >= 2**: 买入
- **总分 <= -2**: 卖出

**示例**:
```python
from strategy_advanced import MultiFactorStrategy

cerebro.addstrategy(
    MultiFactorStrategy,
    score_threshold=2
)
```

---

## 风控模块

### DynamicRiskAdjuster

动态风控参数调整器。

#### 初始化

```python
DynamicRiskAdjuster(lookback_period=20)
```

**参数**:
- `lookback_period` (int): 回看周期，默认20

---

#### calculate_volatility()

计算历史波动率。

```python
calculate_volatility(prices: pd.Series) -> float
```

**参数**:
- `prices` (pd.Series): 价格序列

**返回**:
- `float`: 年化波动率

**示例**:
```python
from risk_control_advanced import DynamicRiskAdjuster

adjuster = DynamicRiskAdjuster()
volatility = adjuster.calculate_volatility(prices)

print(f"波动率: {volatility:.2%}")
# 输出: 波动率: 24.55%
```

---

#### adjust_stop_loss()

动态调整止损比例。

```python
adjust_stop_loss(
    base_stop_loss: float,
    volatility: float,
    trend_strength: float
) -> float
```

**参数**:
- `base_stop_loss` (float): 基础止损比例
- `volatility` (float): 当前波动率
- `trend_strength` (float): 趋势强度 (0-1)

**返回**:
- `float`: 调整后的止损比例

**调整逻辑**:
- 波动率越高 → 止损越宽
- 趋势越强 → 止损稍宽

**示例**:
```python
adjusted_stop = adjuster.adjust_stop_loss(
    base_stop_loss=0.05,
    volatility=0.25,
    trend_strength=0.6
)

print(f"调整后止损: {adjusted_stop:.2%}")
# 输出: 调整后止损: 5.45%
```

---

### RiskMetricsCalculator

风险指标计算器。

#### 初始化

```python
RiskMetricsCalculator(confidence_level=0.95)
```

**参数**:
- `confidence_level` (float): 置信水平，默认0.95

---

#### calculate_var()

计算VaR (Value at Risk)。

```python
calculate_var(
    returns: pd.Series,
    method: str = 'historical'
) -> float
```

**参数**:
- `returns` (pd.Series): 收益率序列
- `method` (str): 计算方法，'historical'或'parametric'

**返回**:
- `float`: VaR值（负数表示损失）

**示例**:
```python
from risk_control_advanced import RiskMetricsCalculator

calculator = RiskMetricsCalculator(confidence_level=0.95)
var = calculator.calculate_var(returns)

print(f"VaR (95%): {var:.2%}")
# 输出: VaR (95%): -2.94%
# 含义: 95%的情况下，单日损失不超过2.94%
```

---

#### calculate_sharpe_ratio()

计算夏普比率。

```python
calculate_sharpe_ratio(
    returns: pd.Series,
    risk_free_rate: float = 0.03
) -> float
```

**参数**:
- `returns` (pd.Series): 收益率序列
- `risk_free_rate` (float): 无风险利率（年化），默认3%

**返回**:
- `float`: 夏普比率

**解读**:
- > 2: 优秀
- 1-2: 良好
- < 1: 需改进

**示例**:
```python
sharpe = calculator.calculate_sharpe_ratio(returns, risk_free_rate=0.03)

print(f"夏普比率: {sharpe:.2f}")
# 输出: 夏普比率: 1.66
```

---

### RiskBudgetManager

风险预算管理器。

#### 初始化

```python
RiskBudgetManager(total_risk_budget=0.10)
```

**参数**:
- `total_risk_budget` (float): 总风险预算（账户价值的百分比）

---

#### allocate_position_size()

基于风险预算分配仓位。

```python
allocate_position_size(
    account_value: float,
    symbol: str,
    volatility: float,
    stop_loss_pct: float,
    risk_allocation: float = 0.02
) -> float
```

**参数**:
- `account_value` (float): 账户价值
- `symbol` (str): 标的代码
- `volatility` (float): 波动率
- `stop_loss_pct` (float): 止损比例
- `risk_allocation` (float): 风险分配比例

**返回**:
- `float`: 建议仓位价值

**计算公式**:
```
风险预算 = 账户价值 × 风险分配比例
建议仓位 = 风险预算 / (波动率 + 止损比例)
```

**示例**:
```python
from risk_control_advanced import RiskBudgetManager

manager = RiskBudgetManager(total_risk_budget=0.10)

position_size = manager.allocate_position_size(
    account_value=100000,
    symbol='510300',
    volatility=0.20,
    stop_loss_pct=0.05,
    risk_allocation=0.02
)

print(f"建议仓位: {position_size:.2f}元 ({position_size/100000:.2%})")
# 输出: 建议仓位: 8000.00元 (8.00%)
```

---

### StressTester

压力测试器。

#### 初始化

```python
StressTester()
```

**预定义场景**:
- 2008金融危机: -40%
- 2015股灾: -45%
- 2020疫情: -30%
- 闪崩: -10%
- 温和调整: -15%

---

#### run_stress_test()

运行压力测试。

```python
run_stress_test(
    portfolio_value: float,
    positions: Dict[str, float],
    scenario_name: str
) -> Dict
```

**参数**:
- `portfolio_value` (float): 组合价值
- `positions` (Dict[str, float]): 持仓 {symbol: value}
- `scenario_name` (str): 场景名称

**返回**:
- `Dict`: 测试结果
  - `scenario`: 场景名称
  - `original_value`: 原始价值
  - `stressed_value`: 压力后价值
  - `loss_pct`: 损失百分比

**示例**:
```python
from risk_control_advanced import StressTester

tester = StressTester()

result = tester.run_stress_test(
    portfolio_value=100000,
    positions={'510300': 30000, '510050': 20000},
    scenario_name='2020疫情'
)

print(f"场景: {result['scenario']}")
print(f"原始价值: {result['original_value']:.2f}")
print(f"压力后价值: {result['stressed_value']:.2f}")
print(f"损失: {result['loss_pct']:.2%}")

# 输出:
# 场景: 2020疫情
# 原始价值: 100000.00
# 压力后价值: 85000.00
# 损失: 15.00%
```

---

## 性能优化模块

### DataCache

多层数据缓存系统。

#### 初始化

```python
DataCache(cache_dir=None, max_memory_items=100)
```

**参数**:
- `cache_dir` (str): 磁盘缓存目录
- `max_memory_items` (int): 内存缓存最大条目数

---

#### @cached装饰器

缓存函数结果。

```python
@cached(expire_seconds=3600, memory_only=False)
def expensive_function(arg1, arg2):
    # 耗时操作
    return result
```

**参数**:
- `expire_seconds` (int): 过期时间（秒）
- `memory_only` (bool): 是否只缓存到内存

**示例**:
```python
from performance_optimizer import cached

@cached(expire_seconds=3600)
def fetch_stock_data(symbol):
    # 从API获取数据（耗时）
    return api.get_data(symbol)

# 首次调用: 2.5秒
data1 = fetch_stock_data('510300')

# 再次调用: 0.001秒（从缓存）
data2 = fetch_stock_data('510300')
```

---

### ParallelProcessor

并行处理器。

#### 初始化

```python
ParallelProcessor(max_workers=4, use_processes=False)
```

**参数**:
- `max_workers` (int): 最大工作线程/进程数
- `use_processes` (bool): 是否使用多进程

**选择建议**:
- I/O密集型（网络请求、文件读写）: `use_processes=False` (多线程)
- CPU密集型（计算、数据处理）: `use_processes=True` (多进程)

---

#### map()

并行映射函数。

```python
map(
    func: Callable,
    items: List[Any],
    show_progress: bool = True
) -> List[Any]
```

**参数**:
- `func` (Callable): 要执行的函数
- `items` (List): 输入列表
- `show_progress` (bool): 是否显示进度

**返回**:
- `List`: 结果列表

**示例**:
```python
from performance_optimizer import ParallelProcessor

processor = ParallelProcessor(max_workers=4)

def analyze_stock(symbol):
    data = fetch_data(symbol)
    return calculate_score(data)

symbols = ['510300', '510050', '159915', '510500']
results = processor.map(analyze_stock, symbols)

# 串行: 10秒 (2.5秒 × 4)
# 并行: 2.5秒
# 加速: 4倍
```

---

### VectorizedCalculator

向量化计算工具。

#### calculate_indicators_vectorized()

向量化计算技术指标。

```python
calculate_indicators_vectorized(df: pd.DataFrame) -> pd.DataFrame
```

**参数**:
- `df` (pd.DataFrame): 包含OHLCV数据的DataFrame

**返回**:
- `pd.DataFrame`: 添加了技术指标的DataFrame

**添加的指标**:
- MA5, MA10, MA20, MA30, MA60
- EMA12, EMA26
- MACD, MACD_signal, MACD_hist
- RSI
- 布林带 (BB_upper, BB_middle, BB_lower)

**示例**:
```python
from performance_optimizer import VectorizedCalculator

calculator = VectorizedCalculator()
df_with_indicators = calculator.calculate_indicators_vectorized(df)

# 对比:
# 循环方式: 10000行需要 5-10秒
# 向量化: 10000行只需 0.01秒
# 加速: 500-1000倍
```

---

### MemoryOptimizer

内存优化工具。

#### optimize_dataframe()

优化DataFrame内存占用。

```python
optimize_dataframe(df: pd.DataFrame) -> pd.DataFrame
```

**参数**:
- `df` (pd.DataFrame): 原始DataFrame

**返回**:
- `pd.DataFrame`: 优化后的DataFrame

**优化策略**:
- int64 → int8/int16/int32 (根据值范围)
- float64 → float32 (精度足够时)
- object → category (重复值多时)

**示例**:
```python
from performance_optimizer import MemoryOptimizer

optimizer = MemoryOptimizer()
df_optimized = optimizer.optimize_dataframe(df)

# 原始内存: 150.00MB
# 优化后内存: 62.55MB
# 节省: 58.3%
```

---

## 工具模块

### 错误处理

#### @retry_on_exception装饰器

自动重试装饰器。

```python
from error_handler import retry_on_exception, RetryConfig

@retry_on_exception(
    config=RetryConfig(max_retries=3, initial_delay=1.0),
    exceptions=(ConnectionError, TimeoutError),
    fallback_value=None
)
def fetch_data_from_api(symbol):
    # 可能失败的网络请求
    return api.get(symbol)
```

**参数**:
- `config` (RetryConfig): 重试配置
- `exceptions` (tuple): 要重试的异常类型
- `fallback_value`: 失败时的降级返回值

**重试策略**:
- 指数退避: delay = initial_delay × (exponential_base ^ attempt)
- 添加抖动: 避免同时重试
- 最大延迟限制

---

#### safe_execute()

安全执行函数。

```python
from error_handler import safe_execute

success, result = safe_execute(
    risky_function,
    arg1, arg2,
    default_value=None
)

if success:
    print(f"成功: {result}")
else:
    print(f"失败，使用默认值: {result}")
```

---

### 日志管理

#### setup_rotating_logger()

设置轮转日志。

```python
from log_manager import setup_rotating_logger

logger = setup_rotating_logger(
    name='trading',
    log_file='trading.log',
    max_bytes=10 * 1024 * 1024,  # 10MB
    backup_count=5                # 保留5个备份
)

logger.info("交易日志")
```

**特性**:
- 自动轮转: 文件达到大小限制时自动轮转
- 自动压缩: 旧文件压缩为.gz格式
- 自动清理: 超过备份数量时删除最旧的

---

## 完整使用示例

### 示例1: 完整回测流程

```python
import backtrader as bt
from data_get import DataFetcher
from strategy import MACrossStrategy
from risk_control_advanced import DynamicRiskAdjuster

# 1. 获取数据
fetcher = DataFetcher(symbol='510300', start_date='2024-01-01', end_date='2024-12-31')
data = fetcher.fetch_data()
data = fetcher.add_indicators()

# 2. 动态调整风控参数
adjuster = DynamicRiskAdjuster()
volatility = adjuster.calculate_volatility(data['close'])
adjusted_stop = adjuster.adjust_stop_loss(0.05, volatility, 0.6)

# 3. 创建回测引擎
cerebro = bt.Cerebro()
cerebro.addstrategy(MACrossStrategy, stop_loss=adjusted_stop)

# 4. 添加数据
datafeed = bt.feeds.PandasData(dataname=data)
cerebro.adddata(datafeed)

# 5. 设置初始资金
cerebro.broker.setcash(100000.0)

# 6. 运行回测
cerebro.run()

# 7. 打印结果
final_value = cerebro.broker.getvalue()
print(f'最终资金: {final_value:.2f}')
```

---

### 示例2: 并行选股

```python
from performance_optimizer import ParallelProcessor, cached
from data_get import DataFetcher

@cached(expire_seconds=3600)
def analyze_stock(symbol):
    fetcher = DataFetcher(symbol=symbol)
    data = fetcher.fetch_data()
    # 计算评分
    score = calculate_score(data)
    return (symbol, score)

# 并行分析100只股票
processor = ParallelProcessor(max_workers=10)
symbols = ['510300', '510050', ...]  # 100只股票
results = processor.map(analyze_stock, symbols)

# 排序并选择前10名
top_stocks = sorted(results, key=lambda x: x[1], reverse=True)[:10]
```

---

### 示例3: 风险管理

```python
from risk_control_advanced import RiskBudgetManager, RiskMetricsCalculator, StressTester

# 1. 风险预算管理
manager = RiskBudgetManager(total_risk_budget=0.10)
position_size = manager.allocate_position_size(
    account_value=100000,
    symbol='510300',
    volatility=0.20,
    stop_loss_pct=0.05,
    risk_allocation=0.02
)

# 2. 风险指标计算
calculator = RiskMetricsCalculator()
var = calculator.calculate_var(returns)
sharpe = calculator.calculate_sharpe_ratio(returns)

# 3. 压力测试
tester = StressTester()
result = tester.run_stress_test(
    portfolio_value=100000,
    positions={'510300': 30000},
    scenario_name='2020疫情'
)

print(f"VaR: {var:.2%}")
print(f"夏普比率: {sharpe:.2f}")
print(f"压力测试损失: {result['loss_pct']:.2%}")
```

---

## 附录

### 常用配置参数

```python
# config.py 中的关键参数

# 交易标的
SYMBOL = '510300'

# 回测参数
INITIAL_CASH = 100000
COMMISSION_RATE = 0.0001
SLIPPAGE_RATE = 0.001

# 策略参数
SHORT_MA_PERIOD = 10
LONG_MA_PERIOD = 15
STOP_LOSS_PCT = 0.03
TAKE_PROFIT_PCT = 0.10

# 风控参数
MAX_SINGLE_POSITION = 0.05
MAX_TOTAL_POSITION = 0.70
TOTAL_LOSS_LIMIT = 0.15

# 日志配置
LOG_LEVEL = 'INFO'
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
```

---

## 版本信息

- **文档版本**: v1.0
- **系统版本**: v2.0
- **更新日期**: 2026-02-09
- **维护者**: Claude Code

---

## 相关文档

- [架构设计文档](ARCHITECTURE.md)
- [开发者指南](DEVELOPER_GUIDE.md)
- [用户手册](USER_MANUAL.md)
- [测试报告](P3_1_TEST_COVERAGE_REPORT.md)
