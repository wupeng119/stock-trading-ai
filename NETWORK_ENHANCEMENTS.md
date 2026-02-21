# 网络增强功能说明

## 概述

为解决股票数据获取时的网络连接问题，系统已添加以下增强功能：

1. **重试机制** - 自动重试失败的请求
2. **防反爬配置** - 模拟真实浏览器行为
3. **速率限制** - 控制请求频率，避免触发限制
4. **自适应调整** - 根据失败率动态调整请求速率

---

## 新增文件

### 1. network_utils.py
网络请求工具模块，提供：
- 随机User-Agent池（模拟不同浏览器）
- 带重试机制的Session
- 请求装饰器 `@retry_on_failure`
- akshare防反爬补丁

### 2. rate_limiter.py
速率限制器模块，提供：
- 基本速率限制器 `RateLimiter`
- 自适应速率限制器 `AdaptiveRateLimiter`
- 速率限制装饰器 `@rate_limited`

### 3. test_network_enhancements.py
测试脚本，验证网络增强功能

---

## 主要特性

### 1. 重试机制

**指数退避策略**：
- 第1次失败：等待 2秒 + 随机抖动
- 第2次失败：等待 4秒 + 随机抖动
- 第3次失败：等待 8秒 + 随机抖动

**使用方法**：
```python
from network_utils import retry_on_failure

@retry_on_failure(max_retries=3, delay=1.0, backoff=2.0)
def fetch_data():
    # 你的网络请求代码
    pass
```

### 2. 防反爬配置

**User-Agent轮换**：
- 随机选择5种不同的浏览器User-Agent
- 每次请求使用不同的User-Agent

**请求头配置**：
- Accept
- Accept-Language
- Accept-Encoding
- Connection
- Cache-Control

**请求延迟**：
- 每次请求前：0.3-0.8秒随机延迟
- 请求成功后：0.2-0.5秒随机延迟

### 3. 速率限制

**基本速率限制器**：
```python
from rate_limiter import RateLimiter, rate_limited

# 每60秒最多10个请求
limiter = RateLimiter(max_requests=10, time_window=60)

@rate_limited(limiter)
def fetch_stock_data(symbol):
    # 你的代码
    pass
```

**自适应速率限制器**：
- 根据失败率自动调整请求速率
- 失败率 > 30%：降低速率至70%
- 失败率 < 10%：提高速率至120%
- 速率范围：2-20 请求/分钟

```python
from rate_limiter import adaptive_rate_limiter, rate_limited

@rate_limited(adaptive_rate_limiter)
def fetch_stock_data(symbol):
    # 你的代码
    pass
```

---

## 已修改的文件

### stock_selector.py

**修改内容**：
1. 导入网络增强模块
2. 应用akshare防反爬补丁
3. 为关键函数添加装饰器：
   - `get_stock_pool()` - 添加 `@retry_on_failure`
   - `fetch_stock_data()` - 添加 `@retry_on_failure` 和 `@rate_limited`
   - `get_fundamental_data()` - 添加 `@retry_on_failure`

**增强的重试逻辑**：
- 指数退避：2秒 → 4秒 → 8秒
- 随机抖动：避免请求过于规律
- 首次请求延迟：0.3-0.8秒
- 成功后延迟：0.2-0.5秒

---

## 使用示例

### 基本使用

系统已自动应用网络增强功能，无需修改现有代码：

```bash
# 直接运行，网络增强功能自动生效
python daily_stock_selector.py --mode both --capital 1200000
```

### 测试网络增强功能

```bash
# 运行测试脚本
python test_network_enhancements.py

# 测试内容：
# 1. 网络工具模块测试
# 2. 速率限制器测试
# 3. StockSelector集成测试（可选）
```

### 自定义配置

如需调整网络参数，编辑 `network_utils.py`：

```python
class NetworkConfig:
    # 重试配置
    MAX_RETRIES = 3
    BACKOFF_FACTOR = 1.0

    # 请求延迟配置（秒）
    MIN_DELAY = 0.5
    MAX_DELAY = 2.0

    # 超时配置（秒）
    CONNECT_TIMEOUT = 10
    READ_TIMEOUT = 30
```

调整速率限制，编辑 `rate_limiter.py`：

```python
# 全局速率限制器
# 默认：每分钟最多10个请求
global_rate_limiter = RateLimiter(max_requests=10, time_window=60)

# 自适应速率限制器
adaptive_rate_limiter = AdaptiveRateLimiter(
    initial_rate=10,    # 初始速率
    time_window=60,     # 时间窗口
    min_rate=2,         # 最小速率
    max_rate=20         # 最大速率
)
```

---

## 效果对比

### 增强前
- 连接频繁失败
- 无重试机制
- 请求过快触发限制
- 固定User-Agent易被识别

### 增强后
- 自动重试失败请求（最多3次）
- 指数退避策略
- 智能速率控制
- 随机User-Agent轮换
- 请求延迟和抖动
- 自适应调整速率

---

## 故障排查

### 问题1：仍然出现连接失败

**可能原因**：
1. 网络本身不稳定
2. 数据源服务器限制
3. 防火墙/代理设置

**解决方案**：
1. 增加重试次数：
   ```python
   @retry_on_failure(max_retries=5, delay=2.0, backoff=2.0)
   ```

2. 降低请求速率：
   ```python
   limiter = RateLimiter(max_requests=5, time_window=60)
   ```

3. 增加延迟时间：
   ```python
   NetworkConfig.MIN_DELAY = 1.0
   NetworkConfig.MAX_DELAY = 3.0
   ```

### 问题2：请求太慢

**解决方案**：
1. 提高速率限制：
   ```python
   limiter = RateLimiter(max_requests=20, time_window=60)
   ```

2. 减少延迟：
   ```python
   NetworkConfig.MIN_DELAY = 0.2
   NetworkConfig.MAX_DELAY = 0.5
   ```

### 问题3：特定股票总是失败

**可能原因**：
- 股票代码不存在
- 数据源没有该股票数据
- 股票已退市

**解决方案**：
- 检查股票代码是否正确
- 查看日志文件确认错误信息
- 从股票池中排除该股票

---

## 日志说明

网络增强功能会输出详细日志：

```
2026-02-08 19:24:39 - network_utils - INFO - akshare防反爬补丁已应用
2026-02-08 19:24:40 - rate_limiter - INFO - 达到速率限制，等待 5.00 秒...
2026-02-08 19:24:45 - stock_selector - WARNING - 获取sh600000数据失败 (尝试 1/3): Connection error
2026-02-08 19:24:47 - stock_selector - INFO - 重试前等待 2.35 秒...
2026-02-08 19:24:50 - stock_selector - INFO - 获取sh600000数据成功
```

---

## 性能影响

**预期影响**：
- 单个请求时间：增加 0.5-2秒（延迟和重试）
- 批量请求时间：受速率限制影响，可能增加 20-50%
- 成功率：显著提高（从 <50% 提升至 >90%）

**权衡**：
- 牺牲部分速度换取稳定性
- 避免被封禁，长期更可靠
- 自适应机制会逐步优化速率

---

## 最佳实践

1. **首次运行**：使用较低速率（5-10 req/min）
2. **稳定后**：可适当提高速率（15-20 req/min）
3. **高峰时段**：降低速率，避免竞争
4. **非交易时段**：可提高速率
5. **监控日志**：关注失败率，及时调整

---

## 技术细节

### 装饰器执行顺序

```python
@retry_on_failure(max_retries=3, delay=1.0, backoff=2.0)
@rate_limited(adaptive_rate_limiter)
def fetch_stock_data(symbol):
    pass
```

执行顺序（从内到外）：
1. `rate_limited` - 先检查速率限制
2. `retry_on_failure` - 如果失败则重试
3. 函数本身 - 执行实际请求

### 线程安全

- `RateLimiter` 使用 `threading.Lock` 保证线程安全
- 可在多线程环境中使用
- 全局限制器在所有线程间共享

---

## 更新日志

**2026-02-08**
- 创建 network_utils.py
- 创建 rate_limiter.py
- 修改 stock_selector.py
- 添加测试脚本
- 编写使用文档

---

## 联系支持

如遇问题，请查看：
1. 日志文件：`logs/trading_*.log`
2. 测试脚本：`python test_network_enhancements.py`
3. 本文档的故障排查部分
