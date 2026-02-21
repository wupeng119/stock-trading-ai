# 智能选股系统使用指南

## 📋 系统概述

智能选股系统已成功集成到量化交易系统中，具备以下功能：

### ✨ 核心功能

1. **多维度分析**
   - 技术面分析（MACD、KDJ、RSI、布林带、均线）
   - 量价分析（成交量、换手率、量比）
   - 基本面分析（PE、PB、市值）
   - 机器学习预测（待完善）

2. **智能评分**
   - 综合评分系统（0-100分）
   - 多信号识别
   - 自动排序推荐

3. **自动化运行**
   - 每日定时选股
   - 微信/邮件推送
   - 报告自动生成

---

## 🚀 快速开始

### 1. 立即运行一次选股

```bash
cd quant_trading_pdf
python daily_stock_selector.py --now
```

### 2. 设置每日定时选股

```bash
# 每天15:30自动运行（收盘后）
python daily_stock_selector.py --time 15:30
```

### 3. 自定义时间

```bash
# 每天21:00运行
python daily_stock_selector.py --time 21:00
```

---

## 📊 选股逻辑

### 技术面评分（最高70分）

| 信号 | 分数 | 说明 |
|------|------|------|
| 均线多头排列 | 20分 | MA5 > MA10 > MA20 |
| MACD金叉 | 20分 | MACD线上穿信号线 |
| RSI超卖 | 15分 | RSI < 30 |
| 布林带下轨 | 15分 | 价格在布林带下轨附近 |

### 量价面评分（最高45分）

| 信号 | 分数 | 说明 |
|------|------|------|
| 放量 | 20分 | 量比 > 1.5 |
| 量价齐升 | 15分 | 价涨量增 |
| 换手率适中 | 10分 | 3% < 换手率 < 15% |

### 基本面评分（最高25分）

| 信号 | 分数 | 说明 |
|------|------|------|
| PE合理 | 15分 | 0 < PE < 30 |
| PB合理 | 10分 | 0 < PB < 3 |

### 推荐标准

- **总分 > 60分**：强烈推荐
- **总分 40-60分**：一般推荐
- **总分 < 40分**：不推荐

---

## 🔧 配置说明

### 1. 修改股票池

编辑 `stock_selector.py`:

```python
# 沪深300（默认）
selector = StockSelector(stock_pool='hs300')

# 中证500
selector = StockSelector(stock_pool='zz500')

# 全A股
selector = StockSelector(stock_pool='all')
```

### 2. 调整推荐数量

```python
# 推荐3只（默认）
selected_stocks = selector.select_stocks(top_n=3)

# 推荐5只
selected_stocks = selector.select_stocks(top_n=5)
```

### 3. 修改评分标准

编辑 `stock_selector.py` 中的 `calculate_综合_score()` 方法，调整各项指标的分数。

---

## 📱 通知配置

### 启用通知

编辑 `config.py`:

```python
# 启用通知系统
ENABLE_NOTIFICATIONS = True
NOTIFICATION_CHANNELS = ['wechat', 'email']

# 微信通知（Server酱）
WECHAT_SENDKEY = 'your_sendkey_here'  # 从 https://sct.ftqq.com/ 获取

# 邮件通知
EMAIL_SENDER = 'your_email@qq.com'
EMAIL_PASSWORD = 'your_auth_code'  # QQ邮箱授权码
EMAIL_RECEIVER = 'receiver@example.com'
```

---

## ⚠️ 当前问题和优化建议

### 问题1：网络连接不稳定

**现象**：部分股票数据获取失败

**解决方案**：
1. 添加重试机制
2. 增加请求延迟
3. 使用代理或更换数据源

### 问题2：数据格式不一致

**现象**：部分股票列数不匹配

**解决方案**：
1. 改进数据清洗逻辑
2. 添加异常处理
3. 使用更稳定的数据接口

### 问题3：评分标准需优化

**现象**：符合条件的股票较少

**解决方案**：
1. 降低评分阈值
2. 调整各项指标权重
3. 增加更多选股因子

---

## 🔄 优化计划

### 短期优化（1-2天）

1. **改进数据获取**
   - 添加重试机制（最多3次）
   - 增加请求延迟（0.5秒/次）
   - 优化错误处理

2. **调整评分系统**
   - 降低推荐阈值（总分 > 30分）
   - 优化权重分配
   - 增加更多技术指标

3. **完善报告**
   - 添加图表展示
   - 增加历史对比
   - 提供操作建议

### 中期优化（3-5天）

1. **机器学习模型**
   - 训练预测模型
   - 特征工程优化
   - 回测验证

2. **Web界面集成**
   - 添加选股页面
   - 实时查看推荐
   - 历史记录查询

3. **性能优化**
   - 并行数据获取
   - 缓存机制
   - 数据库存储

### 长期优化（1-2周）

1. **高级功能**
   - 行业轮动分析
   - 资金流向监控
   - 市场情绪指标

2. **回测系统**
   - 选股策略回测
   - 收益率统计
   - 策略优化

3. **风控系统**
   - 组合风险评估
   - 相关性分析
   - 止损止盈建议

---

## 📈 使用示例

### 示例1：每日自动选股

```bash
# 1. 设置定时任务（每天15:30运行）
python daily_stock_selector.py --time 15:30

# 2. 系统会自动：
#    - 获取沪深300成分股数据
#    - 计算技术指标和评分
#    - 生成选股报告
#    - 推送到微信/邮件

# 3. 查看报告
# 报告保存在: reports/stock_selection_YYYYMMDD.md
```

### 示例2：手动运行选股

```bash
# 立即运行一次
python daily_stock_selector.py --now

# 查看结果
cat reports/stock_selection_*.md
```

### 示例3：集成到现有系统

```python
from stock_selector import StockSelector

# 创建选股器
selector = StockSelector(stock_pool='hs300')

# 选股
selected_stocks = selector.select_stocks(top_n=3)

# 查看结果
for stock in selected_stocks:
    print(f"{stock['symbol']}: {stock['total_score']}分")
    print(f"信号: {stock['signals']}")
```

---

## 🎯 下一步行动

### 立即可做

1. **测试选股系统**
   ```bash
   python daily_stock_selector.py --now
   ```

2. **配置通知**
   - 编辑 `config.py`
   - 填写微信SendKey或邮箱信息

3. **设置定时任务**
   ```bash
   python daily_stock_selector.py --time 15:30
   ```

### 需要优化

1. **改进数据获取**（添加重试和延迟）
2. **调整评分标准**（降低阈值）
3. **完善错误处理**（更好的异常捕获）

### 未来扩展

1. **机器学习预测**
2. **Web界面集成**
3. **回测验证系统**

---

## ⚠️ 重要提示

1. **风险警告**
   - 本系统仅供参考，不构成投资建议
   - 股市有风险，投资需谨慎
   - 请根据自身情况决策

2. **数据来源**
   - 使用akshare获取数据
   - 数据可能有延迟
   - 建议交叉验证

3. **合规性**
   - 仅供个人学习使用
   - 不得用于商业推荐
   - 遵守相关法律法规

---

## 📞 技术支持

如有问题，请查看：
- 项目文档：`README.md`
- 故障排除：`TROUBLESHOOTING.md`
- 功能报告：`FEATURE_EXPANSION_REPORT.md`

**祝选股顺利！** 📈💰
