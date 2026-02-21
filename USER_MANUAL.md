# 量化交易系统 - 用户手册

## 📖 用户手册

本手册面向系统使用者，提供从安装到运行的完整指南。

---

## 目录

1. [快速开始](#快速开始)
2. [系统安装](#系统安装)
3. [配置说明](#配置说明)
4. [运行回测](#运行回测)
5. [策略选择](#策略选择)
6. [结果分析](#结果分析)
7. [常见问题](#常见问题)
8. [故障排除](#故障排除)

---

## 快速开始

### 5分钟快速体验

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 运行示例回测
python main.py

# 3. 查看结果
# 报告保存在 reports/ 目录
# 图表保存在 charts/ 目录
```

---

## 系统安装

### 系统要求

- **操作系统**: Windows 10+, Linux, macOS
- **Python版本**: 3.8+
- **内存**: 4GB+
- **磁盘空间**: 1GB+

### 安装步骤

#### 1. 安装Python

访问 [python.org](https://www.python.org/) 下载并安装Python 3.8或更高版本。

**验证安装**:
```bash
python --version
# 输出: Python 3.8.x 或更高
```

#### 2. 下载项目

```bash
# 方式1: Git克隆
git clone <repository_url>
cd quant_trading_pdf

# 方式2: 下载ZIP
# 解压到本地目录
```

#### 3. 安装依赖包

```bash
pip install -r requirements.txt
```

**主要依赖**:
- `backtrader`: 回测框架
- `pandas`: 数据处理
- `numpy`: 数值计算
- `matplotlib`: 图表绘制
- `akshare`: 数据获取

#### 4. 配置环境变量

```bash
# 复制配置模板
cp .env.example .env

# 编辑.env文件（可选）
# 如果需要实时数据，填入API密钥
```

---

## 配置说明

### 基础配置

编辑 `config.py` 文件：

#### 1. 交易标的

```python
# 单标的交易
SYMBOL = '510300'        # 沪深300ETF
SYMBOL_NAME = '沪深300ETF'

# 多标的交易（可选）
SYMBOLS = {
    '510300': {'name': '沪深300ETF', 'max_position': 0.30},
    '510050': {'name': '上证50ETF', 'max_position': 0.25},
}
```

#### 2. 回测参数

```python
# 初始资金
INITIAL_CASH = 100000    # 10万元

# 回测时间范围
BACKTEST_START_DATE = '2019-01-01'
BACKTEST_END_DATE = '2024-12-31'

# 交易费用
COMMISSION_RATE = 0.0001  # 万1
SLIPPAGE_RATE = 0.001     # 0.1%
```

#### 3. 策略参数

```python
# 均线参数
SHORT_MA_PERIOD = 10     # 短期均线
LONG_MA_PERIOD = 20      # 长期均线

# 止损止盈
STOP_LOSS_PCT = 0.05     # 止损5%
TAKE_PROFIT_PCT = 0.10   # 止盈10%

# 仓位管理
MAX_SINGLE_POSITION = 0.05   # 单次最大5%
MAX_TOTAL_POSITION = 0.70    # 总仓位70%
```

#### 4. 风控参数

```python
# 单标的风控
SINGLE_LOSS_ALERT = 0.05    # 浮亏5%预警
SINGLE_LOSS_LIMIT = 0.10    # 浮亏10%限制

# 总账户风控
TOTAL_LOSS_ALERT = 0.10     # 总浮亏10%预警
TOTAL_LOSS_LIMIT = 0.15     # 总浮亏15%清仓
```

---

## 运行回测

### 方式1: 使用主程序

```bash
python main.py
```

**输出**:
```
============================================================
量化交易系统 - 回测开始
============================================================

[1/5] 加载配置...
  ✓ 配置加载完成

[2/5] 获取数据...
  ✓ 数据获取完成: 510300, 1000条

[3/5] 初始化策略...
  ✓ 策略: MACrossStrategy

[4/5] 运行回测...
  ✓ 回测完成

[5/5] 生成报告...
  ✓ 报告已保存: reports/backtest_report_20240209.txt
  ✓ 图表已保存: charts/equity_curve_20240209.png

============================================================
回测结果摘要
============================================================
初始资金: 100,000.00
最终资金: 115,230.00
总收益: 15,230.00 (15.23%)
年化收益率: 12.5%
最大回撤: -8.3%
夏普比率: 1.85
胜率: 58.3%
============================================================
```

### 方式2: 使用回测脚本

```python
# my_backtest.py
import backtrader as bt
from strategy import MACrossStrategy
from data_get import DataFetcher
import config

# 创建Cerebro引擎
cerebro = bt.Cerebro()

# 添加策略
cerebro.addstrategy(
    MACrossStrategy,
    short_period=10,
    long_period=20,
    stop_loss=0.05
)

# 获取数据
fetcher = DataFetcher(
    symbol='510300',
    start_date='2024-01-01',
    end_date='2024-12-31'
)
data = fetcher.fetch_data()
data = fetcher.add_indicators()

# 添加数据到Cerebro
datafeed = bt.feeds.PandasData(dataname=data)
cerebro.adddata(datafeed)

# 设置初始资金
cerebro.broker.setcash(100000.0)

# 设置手续费
cerebro.broker.setcommission(commission=0.0001)

# 运行回测
print('初始资金: %.2f' % cerebro.broker.getvalue())
cerebro.run()
print('最终资金: %.2f' % cerebro.broker.getvalue())

# 绘制图表
cerebro.plot()
```

运行:
```bash
python my_backtest.py
```

---

## 策略选择

### 可用策略

| 策略名称 | 适用市场 | 风险等级 | 推荐仓位 |
|---------|---------|---------|---------|
| MA Cross | 趋势市 | 中 | 30% |
| Bollinger | 震荡市 | 中 | 30% |
| MACD | 趋势市 | 中 | 35% |
| KDJ | 震荡市 | 中 | 30% |
| Turtle | 突破行情 | 高 | 40% |
| RSI | 震荡市 | 低 | 30% |
| Mean Reversion | 横盘 | 中 | 40% |
| Multi Factor | 全市场 | 中 | 35% |

### 策略选择指南

#### 1. 根据市场环境

**强趋势上涨**:
```python
# 推荐: MA Cross, MACD
cerebro.addstrategy(MACrossStrategy)
```

**震荡市场**:
```python
# 推荐: RSI, Bollinger
from strategy_advanced import RSIStrategy
cerebro.addstrategy(RSIStrategy)
```

**横盘整理**:
```python
# 推荐: Mean Reversion
from strategy_advanced import MeanReversionStrategy
cerebro.addstrategy(MeanReversionStrategy)
```

**不确定市场**:
```python
# 推荐: Multi Factor
from strategy_advanced import MultiFactorStrategy
cerebro.addstrategy(MultiFactorStrategy)
```

#### 2. 根据风险偏好

**保守型** (低风险):
```python
# RSI策略 + 小仓位
cerebro.addstrategy(
    RSIStrategy,
    max_position=0.20,  # 20%仓位
    stop_loss=0.03      # 3%止损
)
```

**稳健型** (中风险):
```python
# MA Cross策略 + 中等仓位
cerebro.addstrategy(
    MACrossStrategy,
    max_position=0.30,  # 30%仓位
    stop_loss=0.05      # 5%止损
)
```

**积极型** (高风险):
```python
# Turtle策略 + 大仓位
cerebro.addstrategy(
    TurtleStrategy,
    max_position=0.50,  # 50%仓位
    stop_loss=0.08      # 8%止损
)
```

---

## 结果分析

### 查看回测报告

报告保存在 `reports/` 目录：

```
reports/
├── backtest_report_20240209.txt    # 文本报告
├── backtest_report_20240209.html   # HTML报告
└── performance_metrics.csv         # 性能指标
```

### 关键指标解读

#### 1. 收益指标

**总收益率**:
```
总收益率 = (最终资金 - 初始资金) / 初始资金
```
- > 15%: 优秀
- 10-15%: 良好
- 5-10%: 一般
- < 5%: 需改进

**年化收益率**:
```
年化收益率 = (1 + 总收益率)^(365/交易天数) - 1
```
- > 20%: 优秀
- 15-20%: 良好
- 10-15%: 一般
- < 10%: 需改进

#### 2. 风险指标

**最大回撤**:
```
最大回撤 = (峰值 - 谷底) / 峰值
```
- < 10%: 优秀
- 10-20%: 良好
- 20-30%: 一般
- > 30%: 风险过高

**夏普比率**:
```
夏普比率 = (年化收益率 - 无风险利率) / 年化波动率
```
- > 2: 优秀
- 1-2: 良好
- 0.5-1: 一般
- < 0.5: 需改进

#### 3. 交易指标

**胜率**:
```
胜率 = 盈利交易次数 / 总交易次数
```
- > 60%: 优秀
- 50-60%: 良好
- 40-50%: 一般
- < 40%: 需改进

**盈亏比**:
```
盈亏比 = 平均盈利 / 平均亏损
```
- > 2: 优秀
- 1.5-2: 良好
- 1-1.5: 一般
- < 1: 需改进

### 图表分析

#### 1. 权益曲线

![权益曲线示例](charts/equity_curve_example.png)

**分析要点**:
- 曲线向上: 策略盈利
- 曲线平滑: 风险可控
- 大幅回撤: 需要优化

#### 2. 回撤曲线

**分析要点**:
- 回撤深度: 最大损失
- 回撤持续时间: 恢复能力
- 回撤频率: 策略稳定性

---

## 常见问题

### Q1: 如何提高策略收益？

**A**:
1. 优化参数（使用参数优化工具）
2. 组合多个策略
3. 改进入场/出场条件
4. 增加过滤条件

### Q2: 如何降低回撤？

**A**:
1. 收紧止损
2. 降低仓位
3. 增加趋势过滤
4. 使用动态止损

### Q3: 策略在实盘中表现不如回测？

**A**:
可能原因:
1. 过度拟合历史数据
2. 滑点和手续费设置不准确
3. 市场环境变化
4. 心理因素影响执行

**解决方案**:
1. 使用滚动回测验证
2. 增加滑点和手续费
3. 定期重新优化参数
4. 严格执行交易纪律

### Q4: 如何选择合适的策略？

**A**:
1. 分析当前市场环境（趋势/震荡）
2. 评估自己的风险承受能力
3. 回测多个策略对比
4. 选择夏普比率高的策略

### Q5: 数据获取失败怎么办？

**A**:
1. 检查网络连接
2. 检查API密钥是否正确
3. 使用模拟数据测试
4. 查看日志文件排查问题

---

## 故障排除

### 问题1: 导入错误

```
ModuleNotFoundError: No module named 'backtrader'
```

**解决**:
```bash
pip install backtrader
```

### 问题2: 数据为空

```
ValueError: 数据量不足，需要至少60条数据
```

**解决**:
1. 检查日期范围
2. 检查股票代码是否正确
3. 使用更长的时间范围

### 问题3: 内存不足

```
MemoryError: Unable to allocate array
```

**解决**:
1. 减少回测时间范围
2. 使用数据采样
3. 启用内存优化:
```python
from performance_optimizer import MemoryOptimizer
optimizer = MemoryOptimizer()
data = optimizer.optimize_dataframe(data)
```

### 问题4: 运行缓慢

**解决**:
1. 启用数据缓存:
```python
from performance_optimizer import cached

@cached(expire_seconds=3600)
def fetch_data():
    ...
```

2. 使用并行处理:
```python
from performance_optimizer import ParallelProcessor
processor = ParallelProcessor(max_workers=4)
```

---

## 获取帮助

### 文档资源

- **API文档**: `API_DOCUMENTATION.md`
- **架构文档**: `ARCHITECTURE.md`
- **开发者指南**: `DEVELOPER_GUIDE.md`

### 日志文件

查看日志获取详细错误信息:
```
logs/
├── trading.log          # 交易日志
├── error.log            # 错误日志
└── system.log           # 系统日志
```

### 联系支持

- GitHub Issues: 提交问题和建议
- 邮件支持: support@example.com

---

## 附录

### A. 配置参数完整列表

参见 `config.example.py`

### B. 策略参数说明

参见 `STRATEGY_PARAMETERS.md`

### C. 风控规则说明

参见 `RISK_CONTROL_RULES.md`

---

**版本**: v2.0
**更新日期**: 2026-02-09
**作者**: Claude Code

---

祝您交易顺利！📈