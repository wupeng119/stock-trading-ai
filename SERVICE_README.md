# 📊 综合交易服务使用说明

## 🎯 服务功能

您的综合交易服务已经启动，包含以下功能：

### 1. 实时行情下载
- **频率**: 每5分钟自动更新一次
- **数据源**: 新浪财经实时接口
- **覆盖范围**: 您的持仓股票
- **保存位置**: `data/latest_market_data.json`

### 2. 股票推荐推送
- **时间**: 每天下午 **14:30** 自动推送
- **推荐数量**: 5只股票
- **选股策略**: 均线多头排列 + 短期趋势向上
- **保存位置**: `data/recommendations_*.txt`

### 3. 机器学习优化
- **状态**: 可选功能（需要本地数据）
- **训练频率**: 每天凌晨2:00
- **模型类型**: RandomForest + GradientBoosting

## 📋 服务管理命令

```bash
# 进入项目目录
cd quant_trading_pdf

# 启动服务
python service_manager.py start

# 查看状态
python service_manager.py status

# 停止服务
python service_manager.py stop

# 重启服务
python service_manager.py restart
```

## 📁 重要文件位置

### 配置文件
- `service_config.py` - 服务配置（推送时间、更新频率等）
- `config.py` - Tushare API配置

### 数据文件
- `data/positions.json` - 持仓信息
- `data/latest_market_data.json` - 最新行情数据
- `data/realtime_positions.json` - 实时持仓盈亏
- `data/position_analysis.json` - 持仓分析报告
- `data/service_status.json` - 服务运行状态

### 日志文件
- `logs/service_output.log` - 服务运行日志
- `logs/integrated_service.log` - 详细日志

## 🔔 微信推送配置（可选）

如需接收微信推送通知：

1. 访问 https://sct.ftqq.com/
2. 微信扫码登录
3. 复制您的 SendKey
4. 编辑 `service_config.py`，填入 SendKey：
   ```python
   SERVERCHAN_SENDKEY = "你的SendKey"
   ```
5. 重启服务：`python service_manager.py restart`

## 📊 今日任务时间表

| 时间 | 任务 | 说明 |
|------|------|------|
| 09:30-15:00 | 实时数据更新 | 每5分钟更新一次持仓行情 |
| **14:30** | **股票推荐推送** | **自动推送5只优质股票** |
| 15:00后 | 数据归档 | 保存当日数据 |
| 02:00 | 模型训练 | 机器学习模型优化（可选） |

## 🎯 下午2:30推送内容

推送将包含：
- 5只精选推荐股票
- 当前价格和技术指标
- 推荐理由
- 风险提示

示例：
```
📊 股票推荐 (14:30)
========================================

1. 贵州茅台 (600519.SH)
   当前价: ¥1850.00
   MA5: ¥1845.00
   MA10: ¥1840.00
   5日均涨: +2.5%
   推荐理由: 均线多头排列，短期趋势向上

...

========================================
⚠️ 仅供参考，投资需谨慎
```

## 🛠️ 常用操作

### 查看实时持仓
```bash
cd quant_trading_pdf
python get_realtime_prices.py
```

### 查看持仓分析
```bash
cd quant_trading_pdf
python analyze_positions.py
```

### 手动触发推荐
```bash
cd quant_trading_pdf
python -c "from auto_trading_service import IntegratedTradingService; s = IntegratedTradingService(); s.push_recommendations()"
```

### 查看服务日志
```bash
cd quant_trading_pdf
tail -f logs/service_output.log
```

## ⚠️ 注意事项

1. **服务持续运行**: 服务会在后台持续运行，直到手动停止
2. **交易日检测**: 周末和节假日会自动跳过推送
3. **数据更新**: 非交易时间获取的是最后交易日数据
4. **网络依赖**: 需要稳定的网络连接
5. **API限制**: Tushare免费版有调用频率限制

## 📞 问题排查

### 服务未启动
```bash
# 检查日志
cat quant_trading_pdf/logs/service_output.log

# 重新启动
cd quant_trading_pdf
python service_manager.py restart
```

### 未收到推送
1. 检查是否配置了 SendKey
2. 检查是否是交易日
3. 查看日志确认推送是否执行

### 数据更新失败
1. 检查网络连接
2. 确认 Tushare Token 配置正确
3. 查看日志中的错误信息

## 🎉 服务已启动

✅ 实时行情下载服务 - 运行中
✅ 定时推送服务 - 已设置（14:30）
✅ 状态监控 - 已启用

**下午2:30将自动为您推送优质股票推荐！**

---

*最后更新: 2026-02-09 10:46*
