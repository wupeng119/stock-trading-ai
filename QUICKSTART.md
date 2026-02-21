# 量化交易系统 - 快速入门指南

## 🚀 5分钟快速开始

### 方法1: 使用启动脚本（推荐）

#### Windows用户
1. 双击运行 `start.bat`
2. 按照提示选择运行模式
3. 查看生成的报告和图表

#### Linux/Mac用户
```bash
bash start.sh
```

### 方法2: 命令行运行

#### 第一步：安装依赖
```bash
cd quant_trading_pdf
pip install -r requirements.txt
```

**注意**: 如果TA-Lib安装失败，可以跳过，系统会自动使用pandas替代。

#### 第二步：运行系统测试
```bash
python test_system.py
```

如果看到"✓ 系统测试通过"，说明系统正常。

#### 第三步：选择运行模式

**模式1: 回测模式（推荐新手）**
```bash
python main.py --mode backtest
```
- 运行时间: 2-5分钟
- 输出: Excel报告 + 图表
- 位置: `reports/` 和 `charts/` 目录

**模式2: 参数优化模式**
```bash
# 网格搜索（全面但较慢）
python main.py --mode optimize --optimize-method grid

# 遗传算法（更快）
python main.py --mode optimize --optimize-method genetic --max-iter 30
```
- 运行时间: 10-30分钟
- 输出: 最优参数 + 优化结果报告

**模式3: 模拟交易模式**
```bash
python main.py --mode live --simulation
```
- 实时监控（每10分钟刷新）
- 按 `Ctrl+C` 停止
- 输出: 交易日志

**模式4: 完整流程**
```bash
python main.py --mode all
```
- 运行所有功能
- 适合全面了解系统

## 📊 查看结果

运行完成后，查看以下目录：

```
quant_trading_pdf/
├── reports/          # Excel报告
│   ├── backtest_report_*.xlsx
│   └── optimization_results_*.csv
├── charts/           # 图表
│   └── backtest_*.png
└── logs/             # 日志
    ├── trading_*.log
    └── trade_log_*.csv
```

## 🎯 典型使用流程

### 新手流程
1. **运行回测** → 了解策略表现
2. **查看报告** → 分析收益和风险
3. **调整参数** → 修改 `config.py`
4. **再次回测** → 验证改进效果
5. **模拟交易** → 测试实盘环境

### 进阶流程
1. **参数优化** → 找到最优配置
2. **样本外测试** → 验证参数稳定性
3. **市场风格识别** → 自适应策略切换
4. **模拟交易1-2周** → 观察实际表现
5. **小资金实盘** → 逐步增加投入

## ⚙️ 常用命令

### 指定日期范围
```bash
python main.py --mode backtest --start-date 2020-01-01 --end-date 2023-12-31
```

### 使用不同策略
```bash
# 均线交叉策略（趋势市）
python main.py --mode backtest --strategy ma_cross

# 布林带策略（震荡市）
python main.py --mode backtest --strategy bollinger
```

### 优化特定目标
```bash
# 最大化夏普比率
python main.py --mode optimize --objective sharpe

# 最大化收益率
python main.py --mode optimize --objective return

# 最小化回撤
python main.py --mode optimize --objective drawdown
```

### 优化后立即回测
```bash
python main.py --mode optimize --test-best
```

## 🔧 自定义配置

编辑 `config.py` 修改参数：

```python
# 修改初始资金
INITIAL_CASH = 200000  # 改为20万

# 修改均线周期
SHORT_MA_PERIOD = 3    # 改为3日
LONG_MA_PERIOD = 15    # 改为15日

# 修改止损止盈
STOP_LOSS_PCT = 0.03   # 改为3%
TAKE_PROFIT_PCT = 0.20 # 改为20%

# 修改仓位限制
MAX_SINGLE_POSITION = 0.10  # 改为10%
MAX_TOTAL_POSITION = 0.80   # 改为80%
```

修改后重新运行回测即可。

## 📈 理解回测结果

### 关键指标解读

**收益指标**
- 总收益率: 整个回测期间的收益
- 年化收益率: 按年计算的收益率
- 月均收益: 年化收益率 / 12

**风险指标**
- 最大回撤: 从最高点到最低点的最大跌幅
  - < 10%: 优秀
  - 10-20%: 可接受
  - > 20%: 风险较高
- 夏普比率: 风险调整后的收益
  - > 2: 优秀
  - 1-2: 良好
  - < 1: 较差

**交易指标**
- 胜率: 盈利交易占比
  - > 60%: 优秀
  - 40-60%: 正常
  - < 40%: 需要改进
- 盈亏比: 平均盈利/平均亏损
  - > 2: 优秀
  - 1-2: 正常
  - < 1: 需要改进

### 示例报告解读

```
年化收益率: 15.5%     ← 每年平均赚15.5%
最大回撤: -8.2%        ← 最大亏损8.2%
夏普比率: 1.85         ← 风险调整后收益良好
胜率: 55.3%            ← 55%的交易盈利
盈亏比: 1.8            ← 平均盈利是亏损的1.8倍
```

**评价**: 这是一个不错的策略，收益稳定，风险可控。

## ❓ 常见问题

### Q: 首次运行很慢？
A: 第一次会下载数据，需要几分钟。之后会使用缓存，速度会快很多。

### Q: 提示缺少某个库？
A: 运行 `pip install 库名` 安装，或重新运行 `pip install -r requirements.txt`

### Q: TA-Lib安装失败？
A: 可以跳过，系统会自动使用pandas替代，功能完全相同。

### Q: 回测结果不理想？
A:
1. 尝试参数优化: `python main.py --mode optimize`
2. 调整回测时间范围
3. 尝试不同策略
4. 查看市场风格是否匹配

### Q: 如何实盘交易？
A:
1. 先充分回测（至少3-5年数据）
2. 模拟交易1-2周
3. 配置券商API（见README.md）
4. 小资金测试
5. 逐步增加投入

### Q: 数据获取失败？
A: akshare接口可能不稳定，系统会自动使用模拟数据。可以稍后重试。

## ⚠️ 重要提示

1. **风险警告**: 投资有风险，历史表现不代表未来收益
2. **充分测试**: 实盘前务必充分回测和模拟交易
3. **风控第一**: 严格执行止损，控制仓位
4. **小额开始**: 建议从小额资金开始测试
5. **持续学习**: 定期优化参数，适应市场变化

## 📞 获取帮助

- 查看 `README.md` 获取详细文档
- 查看 `VERIFICATION_REPORT.md` 了解系统验证结果
- 查看代码注释了解实现细节
- 运行测试代码学习使用方法

## 🎓 学习资源

### 系统文件说明
- `config.py` - 所有参数配置
- `data_get.py` - 数据获取和处理
- `strategy.py` - 策略逻辑实现
- `backtest.py` - 回测框架
- `risk_control.py` - 风控系统
- `learn.py` - 机器学习优化
- `live_trading.py` - 实盘交易

### 每个文件都可以单独运行测试
```bash
python config.py        # 测试配置
python data_get.py      # 测试数据获取
python strategy.py      # 测试策略
python backtest.py      # 测试回测
python risk_control.py  # 测试风控
python learn.py         # 测试优化
python live_trading.py  # 测试实盘
```

## 🎉 开始您的量化交易之旅！

现在您已经准备好了，选择一个模式开始吧：

```bash
# 推荐新手从这里开始
python main.py --mode backtest
```

祝您交易顺利！📈

---

**记住**: 风险控制永远是第一位的！
