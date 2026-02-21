# ✅ 智能选股系统 V2 - 配置完成

## 🎉 改进成功！

您的选股系统已经升级到 V2 版本，具备以下新功能：

### 1. 详细日志输出 ✓

**改进效果**：
```
[1/5] 处理: 300750.SZ
  [300750.SZ] 300750 - 开始分析...
  [300750.SZ] ✓ 分析完成 - 得分: 0分

[2/5] 处理: 600519.SH
  [600519.SH] 600519 - 开始分析...
  [600519.SH] ✓ 分析完成 - 得分: 20分
  ✓ 符合条件 (得分: 20)
```

**优势**：
- 清楚看到每只股票的处理状态
- 实时进度显示
- 成功/失败一目了然

### 2. 断点续跑功能 ✓

**工作原理**：
- 每处理5只股票自动保存进度
- 程序中断后可以继续运行
- 不会重复处理已成功的股票

**缓存文件**：
- `data/cache/selection_progress.json` - 进度记录
- `data/cache/selection_results.json` - 结果缓存

### 3. 测试结果 ✓

**测试参数**：
- 股票池: 5只
- 最低得分: 20分

**测试结果**：
```
总处理: 5 只
成功: 5 只
失败: 0 只
符合条件: 1 只

Top 1 推荐:
1. 600519 (600519.SH) - 20分
   价格: ¥1515.01
   信号: 均线金叉
```

---

## 📋 使用方法

### 快速测试（5-10只股票）

```bash
cd C:\Users\55155\quant_trading_pdf
python stock_selector_v2.py --pool-size 10 --min-score 25
```

### 标准选股（50只股票）

```bash
python stock_selector_v2.py --pool-size 50 --min-score 30
```

### 深度选股（100只股票）

```bash
python stock_selector_v2.py --pool-size 100 --min-score 35
```

### 断点续跑示例

```bash
# 第一次运行（假设处理到第20只时中断）
python stock_selector_v2.py --pool-size 50

# 继续运行（自动从第21只开始）
python stock_selector_v2.py --pool-size 50
```

### 清除缓存重新开始

```bash
python stock_selector_v2.py --clear-cache --pool-size 50
```

---

## 📊 命令行参数

| 参数 | 说明 | 默认值 | 示例 |
|------|------|--------|------|
| `--pool-size` | 股票池大小 | 50 | `--pool-size 100` |
| `--min-score` | 最低得分 | 30 | `--min-score 35` |
| `--no-resume` | 不使用断点续跑 | False | `--no-resume` |
| `--clear-cache` | 清除缓存 | False | `--clear-cache` |

---

## 📁 输出文件

### 1. 日志文件
**位置**: `logs/stock_selector_v2.log`
- 完整的运行日志
- 每只股票的处理详情
- 错误信息

### 2. 进度文件
**位置**: `data/cache/selection_progress.json`
- 已处理的股票列表
- 成功/失败统计

### 3. 结果文件
**位置**: `data/cache/selection_results.json`
- 所有符合条件的股票
- 详细的技术指标
- 买入信号

### 4. 选股报告
**位置**: `reports/stock_selection_v2_YYYYMMDD.md`
- Top 10 推荐股票
- 详细分析报告

---

## 🔍 日志查看

### Windows

```bash
# 查看最新日志
notepad logs\stock_selector_v2.log

# 或使用 PowerShell
Get-Content logs\stock_selector_v2.log -Tail 50
```

### 实时监控

```bash
# PowerShell
Get-Content logs\stock_selector_v2.log -Wait
```

---

## 💡 使用场景

### 场景1: 网络不稳定

```bash
# 多次运行直到完成，自动续跑
python stock_selector_v2.py --pool-size 50
python stock_selector_v2.py --pool-size 50  # 继续
python stock_selector_v2.py --pool-size 50  # 再继续
```

### 场景2: 快速验证

```bash
# 先测试小规模
python stock_selector_v2.py --pool-size 5 --min-score 20

# 确认正常后扩大
python stock_selector_v2.py --pool-size 50 --min-score 30
```

### 场景3: 定期选股

```bash
# 每天清除缓存重新分析
python stock_selector_v2.py --clear-cache --pool-size 50
```

---

## 🆚 与旧版本对比

| 功能 | 旧版本 | V2版本 |
|------|--------|--------|
| 日志输出 | 简单 | 详细 ✓ |
| 进度显示 | 无 | 实时 ✓ |
| 断点续跑 | 不支持 | 支持 ✓ |
| 数据缓存 | 无 | 有 ✓ |
| 错误定位 | 困难 | 容易 ✓ |
| 网络中断恢复 | 不支持 | 支持 ✓ |

---

## 🎯 评分系统

### 技术指标（最高70分）
- 均线金叉: 20分
- MACD金叉: 20分
- RSI超卖: 15分
- 触及布林下轨: 15分

### 量价配合（最高30分）
- 量比 > 1.5: 20分
- 量比 > 1.2: 10分

**总分范围**: 0-100分
**推荐阈值**: 30分以上

---

## ⚠️ 注意事项

### 1. API限流

系统已内置延迟机制：
- 每只股票处理后延迟0.5秒
- 失败自动重试（最多3次）
- 避免触发Tushare API限流

### 2. 数据要求

- 最少需要20个交易日数据
- 数据来源：Tushare Pro
- Token已配置：`cc27dd3a8dde5747e7ad654466b816ae541267ef28a3496200a28c22`

### 3. 缓存管理

- 建议每周清理一次缓存
- 使用 `--clear-cache` 参数
- 缓存位置：`data/cache/`

---

## 🚀 下一步

### 集成到自动化系统

可以将 V2 版本集成到每日自动选股中：

```python
# 在 daily_stock_selector.py 中使用
from stock_selector_v2 import StockSelectorV2

selector = StockSelectorV2()
results = selector.select_stocks(pool_size=50, min_score=30)
```

### 配合微信推送

```bash
# 运行选股并推送结果
python stock_selector_v2.py --pool-size 50
# 结果会保存到 reports/ 目录
# 可以配合通知系统自动推送
```

---

## 📚 相关文档

- **STOCK_SELECTOR_V2_GUIDE.md** - 详细使用指南
- **SETUP_COMPLETE.md** - 系统配置总览
- **AUTO_PUSH_GUIDE.md** - 自动推送配置

---

## ✅ 总结

智能选股系统 V2 已经成功部署并测试通过！

**主要改进**：
1. ✅ 详细的日志输出 - 方便定位问题
2. ✅ 断点续跑功能 - 避免重复失败
3. ✅ 数据缓存机制 - 提高效率
4. ✅ 进度自动保存 - 不怕中断

**测试状态**：
- ✅ 基本功能正常
- ✅ 数据获取成功
- ✅ 指标计算正确
- ✅ 评分系统工作
- ✅ 报告生成成功

**可以开始使用了！** 🎊

```bash
# 推荐命令
python stock_selector_v2.py --pool-size 50 --min-score 30
```

祝您选股顺利！📈
