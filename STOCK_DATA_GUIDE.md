# 📊 实时股票数据获取指南

**更新时间**: 2026-02-09
**功能**: 获取实时股票行情数据

---

## ✅ 已安装的数据源

### 1. AKShare（A股数据）
- **优点**: 免费，无需API key，数据全面
- **支持**: A股实时行情、历史数据
- **限制**: 需要网络连接

### 2. yfinance（美股/港股）
- **优点**: 免费，全球市场
- **支持**: 美股、港股、加密货币
- **限制**: 可能需要代理

---

## 🚀 快速使用

### 方法1: 使用Python代码

```python
from src.realtime.stock_data_fetcher import RealTimeStockData

# 创建数据获取器（A股）
fetcher = RealTimeStockData(source='akshare')

# 获取实时数据
data = fetcher.get_stock_realtime('000001')  # 平安银行

if data:
    print(f"股票: {data['name']}")
    print(f"价格: ¥{data['close']:.2f}")
    print(f"涨跌幅: {data['change_pct']:.2f}%")
```

### 方法2: 运行测试脚本

```bash
cd C:\Users\55155\quant_trading_pdf
python src/realtime/stock_data_fetcher.py
```

---

## 📈 支持的股票代码

### A股（AKShare）
```python
'000001'  # 平安银行
'600000'  # 浦发银行
'000002'  # 万科A
'600519'  # 贵州茅台
'000858'  # 五粮液
```

### 美股（yfinance）
```python
'AAPL'    # 苹果
'TSLA'    # 特斯拉
'MSFT'    # 微软
'GOOGL'   # 谷歌
'AMZN'    # 亚马逊
```

### 港股（yfinance）
```python
'0700.HK'  # 腾讯
'9988.HK'  # 阿里巴巴
'3690.HK'  # 美团
```

---

## 🔧 集成到预测服务

### 修改预测服务使用真实数据

编辑 `src/realtime/prediction_service.py`，修改 `fetch_realtime_data` 方法：

```python
def fetch_realtime_data(self) -> Optional[pd.DataFrame]:
    """获取实时数据"""
    try:
        # 使用真实股票数据
        from src.realtime.stock_data_fetcher import RealTimeStockData

        fetcher = RealTimeStockData(source='akshare')
        data = fetcher.get_stock_realtime('000001')  # 平安银行

        if data:
            # 转换为DataFrame
            df = pd.DataFrame([data])
            return df
        else:
            # 如果获取失败，使用模拟数据
            return self._generate_mock_data()

    except Exception as e:
        logger.error(f"获取实时数据失败: {e}")
        return self._generate_mock_data()

def _generate_mock_data(self):
    """生成模拟数据（备用）"""
    current_time = datetime.now()
    data = {
        'date': current_time,
        'open': 3.5 + np.random.randn() * 0.1,
        'close': 3.5 + np.random.randn() * 0.1,
        'high': 3.6 + np.random.randn() * 0.1,
        'low': 3.4 + np.random.randn() * 0.1,
        'volume': 1000000 + np.random.randint(-100000, 100000),
        'amount': 3500000 + np.random.randint(-500000, 500000),
        'amplitude': np.random.rand() * 5
    }
    return pd.DataFrame([data])
```

---

## 📊 数据字段说明

### 返回的数据包含
```python
{
    'symbol': '000001',           # 股票代码
    'name': '平安银行',            # 股票名称
    'date': datetime.now(),       # 时间
    'open': 10.50,                # 开盘价
    'close': 10.80,               # 最新价/收盘价
    'high': 10.90,                # 最高价
    'low': 10.45,                 # 最低价
    'volume': 1000000,            # 成交量
    'amount': 10800000,           # 成交额
    'amplitude': 4.29,            # 振幅(%)
    'change_pct': 2.86,           # 涨跌幅(%)
    'source': 'akshare'           # 数据源
}
```

---

## ⚠️ 注意事项

### 网络问题
如果遇到连接错误：
1. 检查网络连接
2. 尝试使用代理
3. 切换数据源
4. 使用模拟数据作为备用

### 交易时间
- **A股**: 周一至周五 9:30-15:00
- **美股**: 周一至周五 21:30-04:00（北京时间）
- 非交易时间获取的是上一交易日收盘数据

### API限制
- AKShare: 无明确限制，但建议不要过于频繁
- yfinance: 建议每分钟不超过60次请求

---

## 🔄 更新频率建议

### 实时预测
```python
update_interval = 60   # 60秒（推荐）
update_interval = 300  # 5分钟（稳定）
update_interval = 1800 # 30分钟（保守）
```

### 历史数据
```python
# 每天更新一次即可
days = 60  # 获取60天历史数据
```

---

## 🐛 故障排查

### 问题1: 连接超时

**错误**: `Connection aborted`

**解决方法**:
```python
# 添加重试机制
import time

def get_stock_with_retry(symbol, max_retries=3):
    for i in range(max_retries):
        try:
            data = fetcher.get_stock_realtime(symbol)
            if data:
                return data
        except:
            if i < max_retries - 1:
                time.sleep(2)  # 等待2秒后重试
    return None
```

### 问题2: 找不到股票

**错误**: `未找到股票`

**解决方法**:
- 检查股票代码是否正确
- A股代码是6位数字（如'000001'）
- 美股代码是字母（如'AAPL'）

### 问题3: 数据为空

**原因**: 非交易时间

**解决方法**:
- 使用历史数据
- 或使用模拟数据

---

## 💡 最佳实践

### 1. 使用备用方案
```python
def fetch_data_with_fallback(symbol):
    # 尝试获取真实数据
    data = fetcher.get_stock_realtime(symbol)

    if data is None:
        # 失败则使用模拟数据
        data = generate_mock_data()

    return data
```

### 2. 缓存数据
```python
# 避免频繁请求
cache = {}
cache_time = 60  # 缓存60秒

def get_cached_data(symbol):
    now = time.time()
    if symbol in cache:
        data, timestamp = cache[symbol]
        if now - timestamp < cache_time:
            return data

    # 获取新数据
    data = fetcher.get_stock_realtime(symbol)
    cache[symbol] = (data, now)
    return data
```

### 3. 错误处理
```python
try:
    data = fetcher.get_stock_realtime(symbol)
except Exception as e:
    logger.error(f"获取数据失败: {e}")
    data = None
```

---

## 📝 示例代码

### 完整示例
```python
from src.realtime.stock_data_fetcher import RealTimeStockData
import time

# 创建获取器
fetcher = RealTimeStockData(source='akshare')

# 监控股票
symbol = '000001'  # 平安银行

print(f"开始监控: {symbol}")

while True:
    try:
        # 获取实时数据
        data = fetcher.get_stock_realtime(symbol)

        if data:
            print(f"\n{data['date'].strftime('%H:%M:%S')}")
            print(f"  {data['name']}: ¥{data['close']:.2f}")
            print(f"  涨跌幅: {data['change_pct']:.2f}%")

        # 等待60秒
        time.sleep(60)

    except KeyboardInterrupt:
        print("\n停止监控")
        break
    except Exception as e:
        print(f"错误: {e}")
        time.sleep(60)
```

---

## 🎯 下一步

### 1. 测试数据获取
```bash
python src/realtime/stock_data_fetcher.py
```

### 2. 集成到预测服务
- 修改 `prediction_service.py`
- 使用真实股票数据
- 添加错误处理

### 3. 启动实时预测
```bash
python start_wechat_push.py
```

---

**创建时间**: 2026-02-09
**状态**: ✅ 可用
**数据源**: AKShare + yfinance
**支持市场**: A股、美股、港股
