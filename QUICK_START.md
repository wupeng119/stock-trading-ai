# 🚀 快速启动指南

## ✅ 系统已准备就绪！

您的智能交易系统已经完全配置好，现在可以开始使用了！

## 📋 启动步骤

### 方式1：双击启动（最简单）

直接双击运行：
```
start_trading_service.bat
```

系统将自动在以下时间推送：
- **早上 9:00** - 推荐3只优秀个股
- **下午 14:30** - 推荐买卖操作

### 方式2：命令行启动

```bash
cd C:\Users\55155\quant_trading_pdf
python daily_stock_selector.py --mode schedule --capital 1200000
```

## 💼 管理持仓

### 查看当前持仓

```bash
python -c "from position_manager import PositionManager; pm = PositionManager(1200000); import json; print(json.dumps(pm.positions, indent=2, ensure_ascii=False))"
```

### 添加持仓

```bash
# 方式1：双击运行
add_position_example.bat

# 方式2：命令行
python -c "from position_manager import PositionManager; pm = PositionManager(1200000); pm.add_position('sh600000', '浦发银行', 10000, 6.50)"
```

### 卖出持仓

```bash
# 卖出部分
python -c "from position_manager import PositionManager; pm = PositionManager(1200000); pm.remove_position('sh600000', 5000)"

# 全部卖出
python -c "from position_manager import PositionManager; pm = PositionManager(1200000); pm.remove_position('sh600000')"
```

## 🧪 测试功能

### 测试早盘推荐

```bash
python daily_stock_selector.py --mode morning --capital 1200000
```

### 测试午盘建议

```bash
python daily_stock_selector.py --mode afternoon --capital 1200000
```

### 同时测试两个功能

```bash
python daily_stock_selector.py --mode both --capital 1200000
```

## ⏰ 定时推送时间

- **早上 9:00** 📊
  - 推荐3只优秀个股
  - 综合评分（100分制）
  - 买入理由和价格
  - 各项评分明细

- **下午 14:30** 💼
  - 当前持仓和盈亏
  - 买入建议（股票、数量、价格）
  - 卖出建议（止损/止盈）
  - 持有建议

## 📱 推送内容示例

### 早盘推荐（9:00）

```
📊 早盘选股推荐 (2026-02-08)

🏆 Top 3 推荐

1. 招商银行 (sh600036) - 85分
   当前价格: ¥35.50 (+1.20%)
   买入理由: 均线多头排列, MACD金叉, ML预测盈利
   技术: 20分 | 量价: 15分 | 基本面: 20分 | ML: 30分

💡 建议：开盘后观察走势，择机买入
💰 可用资金: ¥1,200,000.00
```

### 午盘建议（14:30）

```
📊 持仓报告 (2026-02-08 14:30)

💰 账户情况
总资产: ¥1,200,000.00
持仓市值: ¥0.00
可用资金: ¥1,200,000.00
总盈亏: ¥0.00 (0.00%)

📈 买入建议
• 招商银行 (sh600036)
  数量: 3000股 | 价格: ¥35.50 | 金额: ¥106,500.00
  评分: 85分 | 原因: 均线多头排列, MACD金叉, ML预测盈利
```

## 🔧 常用操作

### 停止定时任务

按 `Ctrl+C` 停止程序

### 修改推送时间

```bash
# 自定义时间（早上8:30和下午14:00）
python daily_stock_selector.py --mode schedule --morning-time 08:30 --afternoon-time 14:00 --capital 1200000
```

### 查看日志

```bash
# 查看最新日志
tail -f logs/trading_*.log

# Windows查看
type logs\trading_*.log
```

### 查看报告

报告保存在 `reports/` 目录：
- `morning_recommendation_*.md` - 早盘推荐报告
- `afternoon_recommendation_*.md` - 午盘建议报告

## 💡 使用建议

1. **首次使用**
   - 先运行测试模式，确认功能正常
   - 添加您的实际持仓信息
   - 检查微信推送是否正常

2. **日常使用**
   - 保持程序运行（可以最小化窗口）
   - 及时查看推送消息
   - 根据建议理性操作

3. **持仓管理**
   - 买入后及时添加持仓
   - 卖出后及时更新持仓
   - 定期检查持仓准确性

## ⚠️ 重要提示

1. **程序需要保持运行** - 定时任务需要程序持续运行
2. **微信推送需配置** - 确保 `config.py` 中微信通知已配置
3. **理性对待建议** - 推荐仅供参考，请结合实际情况决策
4. **风险控制** - 严格执行止损，不要满仓操作

## 📞 需要帮助？

- 查看日志：`logs/trading_*.log`
- 查看报告：`reports/`
- 详细文档：`SMART_TRADING_GUIDE.md`

## 🎉 现在就开始！

```bash
# 双击运行
start_trading_service.bat

# 或命令行运行
python daily_stock_selector.py --mode schedule --capital 1200000
```

**系统将准时推送交易建议到您的微信！** 📱💰

---

**提示**：首次使用建议先运行测试模式，确认功能正常后再启动定时任务。
