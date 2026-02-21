# 量化交易系统 - 开发者指南

## 👨‍💻 开发者指南

本文档面向希望扩展或修改系统的开发者，提供代码规范、开发流程和最佳实践。

---

## 目录

1. [开发环境设置](#开发环境设置)
2. [代码规范](#代码规范)
3. [添加新策略](#添加新策略)
4. [添加新指标](#添加新指标)
5. [测试指南](#测试指南)
6. [调试技巧](#调试技巧)
7. [性能优化](#性能优化)
8. [贡献指南](#贡献指南)

---

## 开发环境设置

### 1. 克隆项目

```bash
git clone <repository_url>
cd quant_trading_pdf
```

### 2. 创建虚拟环境

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

### 3. 安装依赖

```bash
pip install -r requirements.txt
```

### 4. 配置环境变量

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑.env文件，填入真实的API密钥
# WECHAT_SENDKEY=your_sendkey_here
# TUSHARE_TOKEN=your_token_here
```

### 5. 运行测试

```bash
# 运行所有测试
python test_framework.py

# 运行单个测试
python test_strategy.py
```

---

## 代码规范

### Python代码风格

遵循 **PEP 8** 规范：

#### 1. 命名规范

```python
# 类名：大驼峰
class MACrossStrategy:
    pass

# 函数名：小写+下划线
def calculate_indicators():
    pass

# 常量：全大写+下划线
MAX_POSITION = 0.30

# 变量：小写+下划线
stop_loss_pct = 0.05
```

#### 2. 文档字符串

```python
def calculate_sharpe_ratio(returns, risk_free_rate=0.03):
    """
    计算夏普比率

    参数:
        returns (pd.Series): 收益率序列
        risk_free_rate (float): 无风险利率，默认3%

    返回:
        float: 夏普比率

    示例:
        >>> returns = pd.Series([0.01, 0.02, -0.01])
        >>> sharpe = calculate_sharpe_ratio(returns)
        >>> print(f"夏普比率: {sharpe:.2f}")
    """
    pass
```

#### 3. 类型注解

```python
from typing import Dict, List, Tuple, Optional

def process_data(
    data: pd.DataFrame,
    params: Dict[str, float]
) -> Tuple[bool, str]:
    """处理数据"""
    pass
```

#### 4. 导入顺序

```python
# 1. 标准库
import os
import sys
from datetime import datetime

# 2. 第三方库
import pandas as pd
import numpy as np
import backtrader as bt

# 3. 本地模块
import config
from data_get import DataFetcher
```

---

## 添加新策略

### 步骤1: 创建策略类

在 `strategy.py` 或 `strategy_advanced.py` 中添加：

```python
class MyNewStrategy(bt.Strategy):
    """
    我的新策略

    策略说明:
    - 开仓条件: XXX
    - 平仓条件: YYY
    - 适用场景: ZZZ
    """

    # 定义策略参数
    params = (
        ('param1', 10),           # 参数1说明
        ('param2', 0.05),         # 参数2说明
        ('stop_loss', 0.05),      # 止损比例
        ('take_profit', 0.10),    # 止盈比例
        ('printlog', True),       # 是否打印日志
    )

    def __init__(self):
        """初始化策略"""
        # 保存数据引用
        self.dataclose = self.datas[0].close
        self.volume = self.datas[0].volume

        # 计算技术指标
        self.indicator1 = bt.indicators.SMA(
            self.dataclose,
            period=self.params.param1
        )

        # 记录订单和持仓
        self.order = None
        self.buy_price = None

        logger.info("策略初始化完成")

    def notify_order(self, order):
        """订单状态通知"""
        if order.status in [order.Submitted, order.Accepted]:
            return

        if order.status in [order.Completed]:
            if order.isbuy():
                self.buy_price = order.executed.price
                self.log(f'买入执行, 价格: {order.executed.price:.2f}')
            else:
                self.log(f'卖出执行, 价格: {order.executed.price:.2f}')

        self.order = None

    def next(self):
        """策略主逻辑（每个交易日调用一次）"""
        # 如果有未完成的订单，等待
        if self.order:
            return

        # 获取当前仓位
        position_size = self.position.size

        # 持仓时检查出场条件
        if position_size > 0:
            # 计算盈亏
            pnl_pct = (self.dataclose[0] - self.buy_price) / self.buy_price

            # 止损
            if pnl_pct <= -self.params.stop_loss:
                self.log(f'止损卖出, 亏损: {pnl_pct*100:.2f}%')
                self.order = self.sell()
                return

            # 止盈
            if pnl_pct >= self.params.take_profit:
                self.log(f'止盈卖出, 盈利: {pnl_pct*100:.2f}%')
                self.order = self.sell()
                return

            # 其他出场条件
            if self._check_exit_signal():
                self.log('出场信号触发')
                self.order = self.sell()
                return

        # 无仓位时检查入场条件
        else:
            if self._check_entry_signal():
                # 计算买入数量
                size = self._calculate_position_size()

                if size > 0:
                    self.log(f'入场信号触发, 买入数量: {size}')
                    self.order = self.buy(size=size)

    def _check_entry_signal(self) -> bool:
        """检查入场信号"""
        # 实现你的入场逻辑
        # 例如: 指标1 > 指标2
        return self.indicator1[0] > self.indicator2[0]

    def _check_exit_signal(self) -> bool:
        """检查出场信号"""
        # 实现你的出场逻辑
        return self.indicator1[0] < self.indicator2[0]

    def _calculate_position_size(self) -> int:
        """计算仓位大小"""
        current_value = self.broker.getvalue()
        position_value = current_value * 0.30  # 30%仓位
        size = int(position_value / self.dataclose[0] / 100) * 100
        return size

    def log(self, txt, dt=None):
        """日志输出"""
        if self.params.printlog:
            dt = dt or self.datas[0].datetime.date(0)
            logger.info(f'[{dt.isoformat()}] {txt}')

    def stop(self):
        """策略结束时调用"""
        self.log(f'策略结束, 最终资金: {self.broker.getvalue():.2f}')
```

### 步骤2: 注册策略

在 `strategy.py` 末尾的策略工厂函数中添加：

```python
def get_strategy(strategy_name):
    """获取策略类"""
    strategies = {
        'ma_cross': MACrossStrategy,
        'rsi': RSIStrategy,
        'my_new': MyNewStrategy,  # 添加新策略
    }
    return strategies.get(strategy_name, MACrossStrategy)
```

### 步骤3: 编写测试

在 `test_strategy.py` 中添加测试：

```python
class TestMyNewStrategy(BaseTestCase):
    """我的新策略测试"""

    def setUp(self):
        super().setUp()
        self.cerebro = bt.Cerebro()

    def test_strategy_initialization(self):
        """测试策略初始化"""
        self.cerebro.addstrategy(MyNewStrategy)
        data = self._create_test_data()
        self.cerebro.adddata(data)

        strategies = self.cerebro.run()

        self.assertIsNotNone(strategies)
        self.assertEqual(len(strategies), 1)

    def test_entry_signal(self):
        """测试入场信号"""
        # 创建触发入场信号的数据
        # 运行回测
        # 验证是否开仓
        pass
```

### 步骤4: 运行回测

```python
import backtrader as bt
from strategy import MyNewStrategy
from data_get import DataFetcher

# 创建回测引擎
cerebro = bt.Cerebro()

# 添加策略
cerebro.addstrategy(MyNewStrategy, param1=15, param2=0.06)

# 加载数据
fetcher = DataFetcher(symbol='510300')
data = fetcher.fetch_data()
datafeed = bt.feeds.PandasData(dataname=data)
cerebro.adddata(datafeed)

# 设置初始资金
cerebro.broker.setcash(100000.0)

# 运行回测
print(f'初始资金: {cerebro.broker.getvalue():.2f}')
cerebro.run()
print(f'最终资金: {cerebro.broker.getvalue():.2f}')

# 绘制图表
cerebro.plot()
```

---

## 添加新指标

### 使用Backtrader内置指标

```python
# 移动平均线
self.sma = bt.indicators.SimpleMovingAverage(
    self.dataclose,
    period=20
)

# RSI
self.rsi = bt.indicators.RSI(
    self.dataclose,
    period=14
)

# MACD
self.macd = bt.indicators.MACD(
    self.dataclose
)

# 布林带
self.bollinger = bt.indicators.BollingerBands(
    self.dataclose,
    period=20,
    devfactor=2.0
)
```

### 自定义指标

```python
class MyCustomIndicator(bt.Indicator):
    """自定义指标"""

    lines = ('my_line',)  # 定义输出线
    params = (('period', 20),)  # 定义参数

    def __init__(self):
        # 计算逻辑
        self.addminperiod(self.params.period)

    def next(self):
        # 每个bar的计算
        # 计算结果赋值给 self.lines.my_line[0]
        value = self._calculate()
        self.lines.my_line[0] = value

    def _calculate(self):
        # 实现计算逻辑
        pass
```

---

## 测试指南

### 单元测试结构

```python
import unittest
from test_framework import BaseTestCase

class TestMyModule(BaseTestCase):
    """模块测试"""

    def setUp(self):
        """每个测试前的准备"""
        super().setUp()
        self.obj = MyClass()

    def tearDown(self):
        """每个测试后的清理"""
        self.obj = None
        super().tearDown()

    def test_basic_functionality(self):
        """测试基本功能"""
        # Arrange
        input_data = create_test_data()

        # Act
        result = self.obj.process(input_data)

        # Assert
        self.assertEqual(result, expected_value)

    def test_edge_case(self):
        """测试边界情况"""
        # 测试空数据
        result = self.obj.process([])
        self.assertIsNone(result)

    def test_exception_handling(self):
        """测试异常处理"""
        with self.assertRaises(ValueError):
            self.obj.process(invalid_data)
```

### 运行测试

```bash
# 运行所有测试
python test_framework.py

# 运行单个测试文件
python test_strategy.py

# 运行单个测试类
python test_strategy.py TestMACrossStrategy

# 运行单个测试方法
python test_strategy.py TestMACrossStrategy.test_initialization

# 详细输出
python test_strategy.py -v
```

---

## 调试技巧

### 1. 使用日志

```python
import logging

logger = logging.getLogger(__name__)

# 不同级别的日志
logger.debug("调试信息")
logger.info("一般信息")
logger.warning("警告信息")
logger.error("错误信息")
logger.critical("严重错误")
```

### 2. 策略调试

```python
def next(self):
    # 打印当前状态
    self.log(f'日期: {self.datas[0].datetime.date(0)}')
    self.log(f'收盘价: {self.dataclose[0]:.2f}')
    self.log(f'持仓: {self.position.size}')
    self.log(f'资金: {self.broker.getvalue():.2f}')

    # 打印指标值
    self.log(f'MA5: {self.ma5[0]:.2f}')
    self.log(f'MA10: {self.ma10[0]:.2f}')
```

### 3. 使用断点

```python
import pdb

def my_function():
    # 设置断点
    pdb.set_trace()

    # 代码会在这里暂停
    result = complex_calculation()

    return result
```

### 4. 性能分析

```python
import cProfile
import pstats

# 性能分析
profiler = cProfile.Profile()
profiler.enable()

# 运行代码
run_backtest()

profiler.disable()

# 查看结果
stats = pstats.Stats(profiler)
stats.sort_stats('cumulative')
stats.print_stats(20)  # 显示前20个最耗时的函数
```

---

## 性能优化

### 1. 使用向量化操作

```python
# 慢速：循环
for i in range(len(df)):
    df.loc[i, 'ma'] = df['close'][i-5:i].mean()

# 快速：向量化
df['ma'] = df['close'].rolling(window=5).mean()
```

### 2. 使用缓存

```python
from performance_optimizer import cached

@cached(expire_seconds=3600)
def expensive_calculation(param):
    # 耗时计算
    return result
```

### 3. 并行处理

```python
from performance_optimizer import ParallelProcessor

processor = ParallelProcessor(max_workers=4)
results = processor.map(process_function, items)
```

### 4. 内存优化

```python
from performance_optimizer import MemoryOptimizer

optimizer = MemoryOptimizer()
df = optimizer.optimize_dataframe(df)
```

---

## 贡献指南

### 1. Fork项目

### 2. 创建分支

```bash
git checkout -b feature/my-new-feature
```

### 3. 提交代码

```bash
git add .
git commit -m "Add: 新功能描述"
```

**提交信息规范**:
- `Add:` 新增功能
- `Fix:` 修复bug
- `Update:` 更新功能
- `Refactor:` 重构代码
- `Test:` 添加测试
- `Docs:` 更新文档

### 4. 推送分支

```bash
git push origin feature/my-new-feature
```

### 5. 创建Pull Request

---

## 常见问题

### Q1: 如何添加新的数据源？

修改 `data_get.py` 中的 `_fetch_from_source()` 方法。

### Q2: 如何修改手续费？

在 `config.py` 中修改 `COMMISSION_RATE`。

### Q3: 如何添加新的通知渠道？

实现 `BaseNotifier` 接口，参考 `wechat_notifier.py`。

### Q4: 如何优化策略参数？

使用网格搜索或贝叶斯优化，参考 `backtest.py` 中的优化示例。

---

## 资源链接

- **Backtrader文档**: https://www.backtrader.com/docu/
- **Pandas文档**: https://pandas.pydata.org/docs/
- **NumPy文档**: https://numpy.org/doc/
- **Python PEP 8**: https://pep8.org/

---

## 联系方式

如有问题，请提交Issue或联系维护者。

Happy Coding! 🚀
