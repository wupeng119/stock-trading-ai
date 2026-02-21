# 量化交易系统 v3.0 - 智能交易版

基于Python的完整量化交易系统，支持多种交易策略、智能选股分析、微信自动推送、**机器学习持续优化**和**智能持仓管理**。

---

## ⚠️ 重要声明

### 🔴 功能状态说明

| 功能模块 | 状态 | 说明 |
|---------|------|------|
| 数据获取 | ✅ 完整实现 | 支持akshare、tushare等数据源 |
| 策略回测 | ✅ 完整实现 | 基于Backtrader框架 |
| 参数优化 | ✅ 完整实现 | 网格搜索、遗传算法 |
| 风险控制 | ✅ 完整实现 | 止损止盈、仓位管理 |
| 机器学习 | ✅ 完整实现 | 多模型集成、持续学习 |
| 微信通知 | ✅ 完整实现 | Server酱推送 |
| Web界面 | ✅ 完整实现 | Streamlit可视化 |
| **实盘交易** | ❌ **未实现** | **仅支持模拟交易** |

### 🚨 实盘交易功能说明

**本系统的实盘交易功能尚未完成**，具体情况：

- ❌ **券商API对接未实现** - 通达信、同花顺API接口为空实现（TODO标记）
- ❌ **真实下单功能未实现** - 所有下单操作都是模拟的
- ❌ **账户查询未实现** - 无法获取真实账户信息
- ✅ **模拟交易可用** - 可以在模拟环境中测试策略

**如需实盘交易，您需要**：
1. 自行实现券商API对接（参考 `live_trading.py` 中的TODO部分）
2. 完成真实下单、查询、撤单等功能
3. 进行充分的测试和验证
4. 承担所有交易风险

### ⚠️ 免责声明

1. **本系统仅供学习研究使用**，不构成任何投资建议
2. **历史回测不代表未来收益**，实际交易可能亏损
3. **软件可能存在bug**，使用前请充分测试
4. **投资有风险**，入市需谨慎，请根据自身情况谨慎决策
5. **作者不承担任何投资损失责任**

### 🎯 推荐使用方式

- ✅ **学习量化交易** - 理解策略逻辑和回测方法
- ✅ **策略研究** - 开发和测试交易策略
- ✅ **回测分析** - 验证策略历史表现
- ✅ **模拟交易** - 在模拟环境中测试
- ❌ **直接实盘** - 不推荐，需自行完成实盘功能

---

## 🎉 最新升级：智能交易系统

**系统已全面升级为智能交易系统！** 整合多数据源、机器学习和持仓管理，实现每日自动推荐和交易建议。

### 🚀 核心功能

#### 1. 多数据源整合
- ✅ **沪深A股分时数据**: 1/5/15/30/60分钟级别
- ✅ **北京交易所数据**: 完整分时数据
- ✅ **指数数据**: 主要指数实时数据
- ✅ **板块数据**: 通达信板块分时数据

#### 2. 智能选股系统（100分评分）
- ✅ **技术面评分**: 30分（均线、MACD、RSI、布林带）
- ✅ **量价评分**: 20分（成交量、换手率、量价配合）
- ✅ **基本面评分**: 20分（PE、PB估值）
- ✅ **ML预测评分**: 30分（机器学习模型预测）

#### 3. 持仓管理系统（120万资金）
- ✅ **自动跟踪持仓**: 实时盈亏计算
- ✅ **智能买卖建议**: 基于ML和技术指标
- ✅ **持仓优化**: 自动优化持仓配置
- ✅ **风险控制**: 止损止盈自动提醒

#### 4. 定时推送系统
- ✅ **早上9:00**: 推荐3只优秀个股
- ✅ **下午14:30**: 推荐买卖操作和持仓建议
- ✅ **微信自动推送**: 详细的交易建议
- ✅ **报告生成**: 完整的分析报告

#### 5. 机器学习增强
- ✅ **4种模型集成**: 随机森林、梯度提升、AdaBoost、神经网络
- ✅ **持续学习**: 每日增量训练，每周完整训练
- ✅ **自动优化**: 根据市场变化自动调整策略参数

### 📊 快速开始（4步完成）

```bash
# 第1步：进入项目目录
cd C:\Users\55155\quant_trading_pdf

# 第2步：设置持仓信息
python setup_positions.py

# 第3步：训练ML模型（首次使用，10-30分钟）
python ml_continuous_learning.py

# 第4步：启动定时任务（早上9:00和下午14:30自动推送）
python daily_stock_selector.py --mode schedule --capital 1200000
```

**完成！** 系统将自动在每天早上9点和下午2:30推送交易建议到您的微信！

详细文档：[UPGRADE_COMPLETE.md](UPGRADE_COMPLETE.md) | [SMART_TRADING_GUIDE.md](SMART_TRADING_GUIDE.md)

### 🚀 快速开始（3步完成）

```bash
# 第1步：进入项目目录
cd C:\Users\55155\quant_trading_pdf

# 第2步：运行快速启动脚本
python quick_start.py

# 第3步：选择"1. 设置自动任务"，然后选择"3. 立即执行一次测试"
```

**完成！** 几分钟后您就会在微信上收到第一条选股推荐！

### ✨ 核心功能亮点

- ✅ **5种交易策略**: 均线交叉、布林带、MACD、KDJ、海龟策略
- ✅ **智能选股系统**: 多因子分析（技术+量价+基本面）
- ✅ **微信自动推送**: 每天15:30自动推送Top 3推荐
- ✅ **Web可视化界面**: Streamlit实时监控面板
- ✅ **多标的支持**: 沪深300、上证50、创业板、中证500
- ✅ **动态止损止盈**: 基于ATR波动率自动调整
- ✅ **机器学习优化**: 集成A股分时数据，持续学习优化策略
- ✅ **多模型集成**: 随机森林、梯度提升、神经网络等4种模型
- ✅ **自动化训练**: 每日增量学习，每周完整训练

### 📱 您将收到的推送示例

```
📊 今日选股推荐 (2026-02-08)

分析股票数: 50只
符合条件: 31只

🏆 Top 3 推荐

1. 北方华创 (002371.SZ) - 40分
   当前价格: ¥245.30
   买入信号: 均线金叉, MACD金叉

2. 兴业银行 (601166.SH) - 35分
   当前价格: ¥18.52
   买入信号: RSI超卖, 触及布林下轨

3. 海光信息 (688041.SH) - 35分
   当前价格: ¥68.90
   买入信号: 均线金叉
```

### 📚 详细文档

- **SETUP_COMPLETE.md** - 配置完成总结和快速开始
- **AUTO_PUSH_GUIDE.md** - 自动推送详细指南
- **DEPLOYMENT_COMPLETE.md** - 系统部署文档

---

## 📋 目录

- [系统简介](#系统简介)
- [核心功能](#核心功能)
- [技术架构](#技术架构)
- [快速开始](#快速开始)
- [详细使用指南](#详细使用指南)
- [模块说明](#模块说明)
- [参数配置](#参数配置)
- [常见问题](#常见问题)
- [注意事项](#注意事项)

## 🎯 系统简介

本系统是一个完整的量化交易解决方案，包含数据获取、策略回测、参数优化、风险控制、机器学习和实盘交易等功能。

### 交易标的
- **主要标的**: 沪深300ETF (510300)
- **市场**: 上海证券交易所

### 策略类型
- **主策略**: 均线交叉 + 成交量验证（趋势市）
- **辅助策略**: 布林带策略（震荡市）
- **自适应**: 自动识别市场风格并切换策略

### 核心特色
✅ 完整的6大模块设计
✅ 机器学习参数优化
✅ 市场风格自动识别
✅ 严格的风控体系
✅ 完整中文注释
✅ 一键运行

## 🚀 核心功能

### 1. 数据获取模块 (data_get.py)
- 使用akshare获取ETF历史数据
- 自动数据清洗和验证
- 计算技术指标（均线、RSI、ATR、布林带等）
- 数据缓存机制

### 2. 策略逻辑模块 (strategy.py)
- **开仓条件**:
  - 5日均线上穿20日均线（金叉）
  - 当日成交量 > 5日平均成交量的1.2倍
- **平仓条件**（满足任一）:
  - 浮亏达到5%（止损）
  - 5日均线下穿20日均线（死叉）
  - 浮盈达到15%（止盈）
- **仓位管理**:
  - 单次开仓 ≤ 5%
  - 总仓位 ≤ 70%
  - 浮盈10%可加仓

### 3. 回测验证模块 (backtest.py)
- 基于Backtrader框架
- 完整的性能指标计算
- 自动生成净值曲线和回撤曲线
- 导出Excel报告

### 4. 风控监控模块 (risk_control.py)
- **事前风控**: 开仓前校验资金、仓位、流动性
- **事中风控**: 实时监控浮亏/浮盈，自动止损止盈
- **事后风控**: 生成每日/每周风控报告
- **极端情况**: 总回撤达15%自动清仓，暂停交易30天

### 5. 自学习优化模块 (learn.py)
- **参数优化**: 网格搜索 + 遗传算法
- **市场风格识别**: 随机森林分类器
- **策略监控**: 实盘vs回测对比
- **自动迭代**: 每月更新优化

### 6. 实盘适配模块 (live_trading.py) - ⚠️ 未完整实现

**状态**: 仅支持模拟交易，真实交易功能未实现

**已实现**:
- ✅ 模拟交易引擎
- ✅ 模拟账户管理
- ✅ 风险预警功能
- ✅ 完整交易日志

**未实现**:
- ❌ 券商API对接
- ❌ 真实下单功能
- ❌ 真实账户查询

## 🏗️ 技术架构

```
quant_trading_pdf/
├── main.py                 # 主程序入口
├── config.py               # 全局配置
├── data_get.py            # 数据获取
├── strategy.py            # 策略逻辑
├── backtest.py            # 回测验证
├── risk_control.py        # 风控监控
├── learn.py               # 自学习优化
├── live_trading.py        # 实盘适配
├── requirements.txt       # 依赖清单
├── README.md              # 项目文档
├── data/                  # 数据存储
├── logs/                  # 日志文件
├── reports/               # 报告输出
└── charts/                # 图表输出
```

## ⚡ 快速开始

### 环境要求
- Python 3.8+
- Windows/Linux/MacOS

### 安装步骤

#### 1. 安装依赖
```bash
pip install -r requirements.txt
```

**注意**: TA-Lib在Windows上安装较复杂，如果安装失败可以跳过（系统会使用pandas替代）。

Windows用户可以从以下地址下载预编译的whl文件：
https://www.lfd.uci.edu/~gohlke/pythonlibs/#ta-lib

#### 2. 配置环境变量

**重要**: 敏感信息（API密钥等）通过环境变量配置，不要硬编码在代码中。

```bash
# 1. 复制环境变量模板
copy .env.example .env

# 2. 编辑 .env 文件，填写你的配置
notepad .env

# 3. 验证配置
python config_loader.py
```

**必需配置**:
- `WECHAT_SENDKEY` - 微信通知密钥（从 https://sct.ftqq.com/ 获取）

**可选配置**:
- `TUSHARE_TOKEN` - Tushare数据源Token
- `EMAIL_PASSWORD` - 邮件通知密码
- `BROKER_ACCOUNT` - 券商账户（实盘交易需要）
- `BROKER_PASSWORD` - 券商密码（实盘交易需要）

详细配置说明请参考：[CONFIG_GUIDE.md](CONFIG_GUIDE.md)

#### 3. 验证配置
```bash
python config.py
```

如果看到"✓ 配置参数验证通过"，说明配置正确。

#### 3. 运行回测
```bash
python main.py --mode backtest
```

第一次运行会自动下载数据（可能需要几分钟），之后会使用缓存。

## 📖 详细使用指南

### 模式1: 回测模式

运行策略回测，生成性能报告和图表。

```bash
# 基本回测
python main.py --mode backtest

# 指定日期范围
python main.py --mode backtest --start-date 2020-01-01 --end-date 2023-12-31

# 使用布林带策略
python main.py --mode backtest --strategy bollinger
```

**输出**:
- 控制台显示详细回测日志
- `reports/` 目录生成Excel报告
- `charts/` 目录生成净值曲线和回撤曲线

### 模式2: 参数优化模式

自动寻找最优策略参数。

```bash
# 网格搜索（推荐新手）
python main.py --mode optimize --optimize-method grid

# 遗传算法（更快但可能不够全面）
python main.py --mode optimize --optimize-method genetic --max-iter 50

# 优化后自动回测
python main.py --mode optimize --test-best
```

**优化目标**:
- `--objective sharpe`: 最大化夏普比率（默认）
- `--objective return`: 最大化年化收益率
- `--objective drawdown`: 最小化最大回撤

### 模式3: 实盘监控模式（⚠️ 未完整实现）

**重要提示**: 实盘交易功能未完整实现，仅支持模拟交易。

```bash
# 模拟交易（可用）
python main.py --mode live --simulation

# 实盘交易（不可用 - 需要自行实现券商API）
# python main.py --mode live
```

**模拟模式功能**:
- ✅ 模拟账户管理
- ✅ 模拟下单成交
- ✅ 风险控制测试
- ✅ 策略验证

**实盘模式限制**:
- ❌ 券商API未对接（需自行实现）
- ❌ 无法真实下单
- ❌ 无法查询真实账户

**监控功能**:
- 每10分钟刷新账户信息
- 实时计算持仓盈亏
- 自动风控检查
- 触发预警时弹窗提示

**停止监控**: 按 `Ctrl+C`

### 模式4: 完整流程模式

一键运行所有功能。

```bash
# 完整流程
python main.py --mode all

# 跳过参数优化（节省时间）
python main.py --mode all --skip-optimize

# 跳过实盘监控
python main.py --mode all --skip-live
```

## 📦 模块说明

### config.py - 全局配置

所有参数都在这里配置，包括：

```python
# 资金参数
INITIAL_CASH = 100000  # 初始资金10万元

# 交易费用
COMMISSION_RATE = 0.0001  # 手续费万1
SLIPPAGE_RATE = 0.001     # 滑点0.1%

# 策略参数
SHORT_MA_PERIOD = 5       # 短期均线5日
LONG_MA_PERIOD = 20       # 长期均线20日
STOP_LOSS_PCT = 0.05      # 止损5%
TAKE_PROFIT_PCT = 0.15    # 止盈15%

# 仓位管理
MAX_SINGLE_POSITION = 0.05  # 单次开仓5%
MAX_TOTAL_POSITION = 0.70   # 总仓位70%
```

### data_get.py - 数据获取

```python
from data_get import get_stock_data

# 获取数据
data = get_stock_data(
    symbol='510300',
    start_date='2019-01-01',
    end_date='2024-12-31'
)

# 数据包含：open, high, low, close, volume
# 以及技术指标：ma_5, ma_20, rsi, atr, bb_upper等
```

### strategy.py - 策略逻辑

```python
from strategy import MACrossStrategy, BollingerBandsStrategy

# 均线交叉策略（趋势市）
strategy = MACrossStrategy

# 布林带策略（震荡市）
strategy = BollingerBandsStrategy
```

### backtest.py - 回测验证

```python
from backtest import run_backtest

# 运行回测
engine = run_backtest(
    strategy_name='ma_cross',
    start_date='2020-01-01',
    end_date='2023-12-31',
    plot=True,
    export=True
)

# 查看指标
metrics = engine.metrics
print(f"年化收益率: {metrics['年化收益率']:.2f}%")
print(f"夏普比率: {metrics['夏普比率']:.2f}")
print(f"最大回撤: {metrics['最大回撤']:.2f}%")
```

### risk_control.py - 风控监控

```python
from risk_control import RiskController

# 创建风控管理器
rc = RiskController()

# 事前检查
passed, reason = rc.check_pre_trade(broker, data, 'buy', size=1000)

# 事中检查
signal = rc.check_during_trade(broker, data, position)

# 生成报告
daily_report = rc.generate_daily_report()
weekly_report = rc.generate_weekly_report()
```

### learn.py - 自学习优化

```python
from learn import optimize_parameters, train_market_classifier

# 参数优化
best_params = optimize_parameters(
    method='grid',
    objective='sharpe'
)

# 市场风格识别
classifier = train_market_classifier()
style = classifier.predict(data)  # 0=震荡市, 1=趋势市
```

### live_trading.py - 实盘适配

```python
from live_trading import LiveTradingEngine

# 创建交易引擎
engine = LiveTradingEngine(mode='simulation')

# 连接券商
engine.connect_broker()

# 下单
order = engine.place_order('510300', 'buy', 1000, 4.5)

# 启动监控
engine.monitor(interval=600)  # 每10分钟
```

## ⚙️ 参数配置

### 修改策略参数

编辑 `config.py` 文件：

```python
# 调整均线周期
SHORT_MA_PERIOD = 3   # 改为3日均线
LONG_MA_PERIOD = 15   # 改为15日均线

# 调整止损止盈
STOP_LOSS_PCT = 0.03    # 改为3%止损
TAKE_PROFIT_PCT = 0.20  # 改为20%止盈

# 调整仓位
MAX_SINGLE_POSITION = 0.10  # 改为单次10%
MAX_TOTAL_POSITION = 0.80   # 改为总仓位80%
```

### 配置券商API（实盘交易 - ⚠️ 需自行实现）

**重要**: 券商API对接功能未实现，需要自行开发。

如需实现，请编辑 `live_trading.py`:

```python
# 在 live_trading.py 中找到 TODO 标记并实现
# 第98行: TODO: 实际对接通达信API
# 第104行: TODO: 实际对接同花顺API
# 第126行: TODO: 实际API调用（账户查询）
# 第141行: TODO: 实际API调用（持仓查询）
# 第228行: TODO: 实际API调用（下单）
```

**推荐方案**:
1. **通达信**: 使用 pytdx 库
   ```bash
   pip install pytdx
   ```

2. **配置环境变量** (在 .env 文件中):
```bash
BROKER_TYPE=tdx
BROKER_HOST=localhost
BROKER_PORT=7709
BROKER_ACCOUNT=your_account
BROKER_PASSWORD=your_password
```

编辑 `config.py` 中的 `BROKER_API` 部分：

```python
BROKER_API = {
    'type': 'tdx',  # 通达信
    'host': 'localhost',
    'port': 7709,
    'account': '你的账号',
    'password': '你的密码'
}
```

**通达信API配置步骤**:
1. 下载安装pytdx: `pip install pytdx`
2. 打开通达信软件
3. 工具 -> 系统设置 -> 网络设置 -> 启用网络接口
4. 记录端口号（默认7709）
5. 在config.py中填写配置

**同花顺API配置步骤**:
1. 访问同花顺开放平台申请API权限
2. 获取账号和密钥
3. 在config.py中填写配置

## ❓ 常见问题

### Q1: akshare获取数据失败？

**A**: 可能是网络问题或akshare接口变化。解决方法：
1. 检查网络连接
2. 更新akshare: `pip install --upgrade akshare`
3. 如果仍然失败，系统会自动使用模拟数据进行测试

### Q2: TA-Lib安装失败？

**A**: TA-Lib在Windows上安装较复杂。解决方法：
1. 从 https://www.lfd.uci.edu/~gohlke/pythonlibs/#ta-lib 下载对应版本的whl文件
2. 使用 `pip install TA_Lib-xxx.whl` 安装
3. 或者跳过TA-Lib，系统会使用pandas替代（功能相同）

### Q3: 回测速度慢？

**A**: 优化方法：
1. 减少回测时间范围
2. 使用数据缓存（默认开启）
3. 参数优化时减少搜索空间
4. 使用遗传算法代替网格搜索

### Q4: 如何修改交易标的？

**A**: 编辑 `config.py`:
```python
SYMBOL = '159919'  # 改为其他ETF代码
SYMBOL_NAME = '沪深300ETF'
```

### Q5: 实盘交易如何开始？

**A**: ⚠️ **重要提示：实盘交易功能未完整实现**

**当前可用**:
1. 运行回测验证策略: `python main.py --mode backtest`
2. 使用模拟模式测试: `python main.py --mode live --simulation`
3. 观察模拟交易表现

**如需真实交易**:
1. 需要自行实现券商API对接（参考 `live_trading.py` 中的TODO）
2. 推荐使用 pytdx 库对接通达信
3. 或使用券商官方SDK
4. 完成实现后进行充分测试
5. 小资金谨慎测试
6. **风险自负**

### Q6: 如何查看历史报告？

**A**: 所有报告保存在以下目录：
- Excel报告: `reports/`
- 图表: `charts/`
- 日志: `logs/`
- 交易记录: `logs/trade_log_*.csv`

### Q7: 策略不盈利怎么办？

**A**: 可能的原因和解决方法：
1. **市场环境不适合**: 使用市场风格识别，切换策略
2. **参数不优**: 运行参数优化模式
3. **回测过拟合**: 使用更长的历史数据，增加样本外测试
4. **交易成本过高**: 检查手续费和滑点设置
5. **风控过严**: 适当放宽止损止盈比例

## ⚠️ 注意事项

### 风险提示

1. **投资有风险**: 本系统仅供学习和研究使用，不构成投资建议
2. **历史不代表未来**: 回测表现不代表实盘表现
3. **市场变化**: 策略可能在不同市场环境下表现差异巨大
4. **技术风险**: 软件可能存在bug，实盘前请充分测试
5. **资金安全**: 建议使用小额资金测试，不要投入全部资金

### 使用建议

1. **充分回测**: 至少使用3-5年历史数据回测
2. **样本外测试**: 保留最近6个月数据作为样本外测试
3. **参数稳定性**: 测试参数在不同时期的稳定性
4. **风控第一**: 严格执行止损，控制仓位
5. **持续优化**: 定期（每月）重新优化参数
6. **分散投资**: 不要把所有资金投入单一策略

### 系统限制

1. **数据源**: 依赖akshare免费接口，可能不稳定
2. **实盘API**: 需要自行申请券商API权限
3. **计算资源**: 参数优化可能需要较长时间
4. **交易品种**: 目前仅支持ETF，不支持股票、期货等
5. **交易时间**: 仅支持A股交易时间

## 📊 性能指标说明

### 收益指标
- **总收益率**: (最终资金 - 初始资金) / 初始资金
- **年化收益率**: 按年化计算的收益率
- **月均收益率**: 年化收益率 / 12

### 风险指标
- **最大回撤**: 从最高点到最低点的最大跌幅
- **夏普比率**: (年化收益率 - 无风险利率) / 收益波动率，衡量风险调整后收益
- **波动率**: 收益率的标准差

### 交易指标
- **总交易次数**: 完整的买入卖出次数
- **胜率**: 盈利交易次数 / 总交易次数
- **盈亏比**: 平均盈利 / 平均亏损
- **月均交易次数**: 总交易次数 / 回测月数

### 指标解读
- **夏普比率 > 2**: 优秀
- **夏普比率 1-2**: 良好
- **夏普比率 < 1**: 较差
- **最大回撤 < 10%**: 优秀
- **最大回撤 10-20%**: 可接受
- **最大回撤 > 20%**: 风险较高

## 🔧 高级功能

### 自定义策略

在 `strategy.py` 中添加新策略：

```python
class MyStrategy(bt.Strategy):
    def __init__(self):
        # 初始化指标
        pass

    def next(self):
        # 策略逻辑
        pass
```

### 自定义指标

在 `data_get.py` 的 `add_indicators()` 方法中添加：

```python
def add_indicators(self):
    # 现有指标...

    # 添加自定义指标
    df['my_indicator'] = ...
```

### 多标的回测

修改代码支持多个交易标的：

```python
symbols = ['510300', '510500', '159919']
for symbol in symbols:
    engine = run_backtest(symbol=symbol)
```

## 📞 技术支持

如有问题或建议，请通过以下方式联系：

- 提交Issue到项目仓库
- 查看代码注释获取详细说明
- 参考各模块的测试代码

## 📄 许可证

本项目仅供学习和研究使用。

## 🙏 致谢

本系统使用了以下开源项目：
- akshare: 数据获取
- backtrader: 回测框架
- scikit-learn: 机器学习
- pandas/numpy: 数据处理
- matplotlib: 可视化

---

**祝您交易顺利！** 📈

记住：**风险控制永远是第一位的！**
