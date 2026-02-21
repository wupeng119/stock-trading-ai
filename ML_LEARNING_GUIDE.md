# 机器学习持续学习系统使用指南

## 🎯 系统简介

本系统整合了您的A股分时数据，实现了机器学习模型的持续训练和优化。

### 核心功能

1. **多时间周期支持**: 1分钟、5分钟、15分钟、30分钟、60分钟
2. **丰富的技术指标**: MA、EMA、MACD、RSI、布林带、ATR等
3. **模式识别**: 金叉死叉、突破、超买超卖等
4. **多模型集成**: 随机森林、梯度提升、AdaBoost、神经网络
5. **持续学习**: 自动定期训练，不断优化
6. **性能监控**: 跟踪模型表现，生成报告

## 📁 数据源

**位置**: `D:\BaiduNetdiskDownload\A股分时数据\A股_分时数据_沪深`

**数据结构**:
```
A股_分时数据_沪深/
├── 1分钟_按年汇总/
├── 5分钟_按年汇总/
├── 15分钟_按年汇总/
├── 30分钟_按年汇总/
└── 60分钟_按年汇总/
```

每个文件包含：时间、代码、名称、开盘价、收盘价、最高价、最低价、成交量、成交额、涨幅、振幅

## 🚀 快速开始

### 方式1: 立即训练一次（推荐首次使用）

```bash
# 进入项目目录
cd C:\Users\55155\quant_trading_pdf

# 执行一次训练（使用2023-2024年的15分钟数据）
python ml_continuous_learning.py
```

**预计时间**: 10-30分钟（取决于数据量）

**输出**:
- 训练好的模型保存在 `data/ml_models/`
- 性能指标显示在控制台

### 方式2: 启动持续学习调度器

```bash
# 启动调度器（后台持续运行）
python ml_scheduler.py --mode schedule
```

**调度配置**:
- 每天18:00自动增量训练
- 每周日20:00完整重新训练
- 自动生成训练报告

### 方式3: 手动执行一次训练

```bash
# 执行每日增量训练
python ml_scheduler.py --mode once-daily

# 执行每周完整训练
python ml_scheduler.py --mode once-weekly
```

## 📊 训练流程

### 1. 数据加载
- 从zip文件中读取分时数据
- 支持按年份、股票代码筛选
- 自动缓存加速后续加载

### 2. 特征工程
- **技术指标**: MA5/10/20/30/60, EMA12/26, MACD, RSI, 布林带, ATR
- **成交量指标**: 成交量均线、成交量比率
- **动量指标**: Momentum, ROC
- **模式特征**: 金叉死叉、突破、超买超卖

### 3. 标签生成
- 预测未来20个周期的收益率
- 标签：1=盈利超过5%, 0=未达到

### 4. 模型训练
- **随机森林**: 100棵树，最大深度10
- **梯度提升**: 100个估计器，最大深度5
- **AdaBoost**: 50个估计器
- **神经网络**: 100-50隐藏层

### 5. 模型评估
- 准确率 (Accuracy)
- 精确率 (Precision)
- 召回率 (Recall)
- F1分数 (F1 Score)

### 6. 模型保存
- 所有模型保存为pickle文件
- 标准化器保存
- 性能历史记录保存为JSON

## 🎯 使用训练好的模型

### 在策略中集成

```python
from ml_continuous_learning import ContinuousLearningSystem

# 初始化系统
system = ContinuousLearningSystem(
    data_root_path=r"D:\BaiduNetdiskDownload\A股分时数据\A股_分时数据_沪深"
)

# 加载已训练的模型
system.model.load_models()

# 准备当前数据的特征
# ... (获取当前股票数据并计算特征)

# 预测
prediction = system.model.predict(X, ensemble=True)

# prediction = 1 表示预测会盈利，可以买入
# prediction = 0 表示预测不会盈利，不建议买入
```

### 集成到回测系统

修改 `strategy.py`，在交易信号生成时加入ML预测：

```python
def next(self):
    # 原有的技术指标信号
    ma_signal = self.ma_short[0] > self.ma_long[0]

    # ML预测信号
    ml_signal = self.get_ml_prediction()

    # 组合信号：技术指标 + ML预测
    if ma_signal and ml_signal == 1:
        self.buy()
```

## 📈 性能监控

### 查看训练报告

训练报告保存在: `reports/ml_training/`

**报告内容**:
- 各模型的性能指标
- 最佳模型推荐
- 历史性能趋势

### 查看模型文件

模型文件保存在: `data/ml_models/`

**文件列表**:
- `random_forest_YYYYMMDD_HHMMSS.pkl`
- `gradient_boosting_YYYYMMDD_HHMMSS.pkl`
- `adaboost_YYYYMMDD_HHMMSS.pkl`
- `mlp_YYYYMMDD_HHMMSS.pkl`
- `scaler_YYYYMMDD_HHMMSS.pkl`
- `performance_history_YYYYMMDD_HHMMSS.json`

## ⚙️ 配置选项

### 修改训练参数

编辑 `ml_continuous_learning.py`:

```python
# 修改模型参数
self.models = {
    'random_forest': RandomForestClassifier(
        n_estimators=200,  # 增加树的数量
        max_depth=15,      # 增加深度
        random_state=42
    ),
    # ...
}

# 修改标签生成参数
def create_labels(df, forward_periods=20, profit_threshold=0.05):
    # forward_periods: 预测周期（20个时间单位）
    # profit_threshold: 盈利阈值（5%）
```

### 修改调度配置

编辑 `ml_scheduler.py` 或在代码中传入配置:

```python
schedule_config = {
    'daily_training': True,           # 是否每日训练
    'daily_time': '18:00',           # 每日训练时间
    'weekly_full_training': True,    # 是否每周完整训练
    'weekly_day': 'sunday',          # 每周训练日
    'weekly_time': '20:00',          # 每周训练时间
    'timeframes': ['15分钟', '30分钟', '60分钟'],  # 时间周期
    'lookback_years': 2,             # 回看年数
}

scheduler = ContinuousLearningScheduler(data_path, schedule_config)
```

## 💡 最佳实践

### 1. 首次使用

```bash
# 第1步：测试数据加载（使用少量数据）
python -c "
from ml_continuous_learning import IntraDayDataLoader
loader = IntraDayDataLoader(r'D:\BaiduNetdiskDownload\A股分时数据\A股_分时数据_沪深')
df = loader.load_data(timeframe='15分钟', years=[2024], symbols=['sh600000'])
print(f'加载成功: {len(df)} 条记录')
"

# 第2步：执行一次完整训练
python ml_continuous_learning.py

# 第3步：查看训练结果
# 检查 data/ml_models/ 目录下的模型文件

# 第4步：启动持续学习
python ml_scheduler.py --mode schedule
```

### 2. 数据选择建议

- **时间周期**:
  - 短线交易: 5分钟、15分钟
  - 中线交易: 30分钟、60分钟
  - 长线交易: 日线数据（需要另外获取）

- **历史数据**:
  - 至少使用2年数据训练
  - 保留最近3-6个月作为验证集

- **股票筛选**:
  - 可以只选择沪深300成分股
  - 或选择特定行业的股票

### 3. 性能优化

- **内存优化**: 每次只加载100只股票，避免内存溢出
- **缓存使用**: 首次加载后会缓存，后续加载更快
- **并行处理**: 可以修改代码使用多进程加载数据

### 4. 模型调优

- **特征选择**: 根据特征重要性删除不重要的特征
- **超参数优化**: 使用GridSearch或RandomSearch优化模型参数
- **集成方法**: 使用投票或加权平均组合多个模型

## 🔧 故障排除

### 问题1: 内存不足

**解决方法**:
```python
# 减少加载的股票数量
df = loader.load_data(timeframe='15分钟', years=[2024],
                     symbols=['sh600000', 'sh600016'])  # 只加载指定股票
```

### 问题2: 训练时间过长

**解决方法**:
- 减少训练数据量（只用1年数据）
- 减少模型复杂度（减少树的数量）
- 使用更快的时间周期（60分钟而不是1分钟）

### 问题3: 模型性能不佳

**可能原因**:
- 数据质量问题
- 特征不够有效
- 标签定义不合理
- 过拟合或欠拟合

**解决方法**:
- 检查数据是否有异常值
- 增加更多有效特征
- 调整盈利阈值和预测周期
- 使用交叉验证评估

### 问题4: 数据加载失败

**检查**:
- 数据路径是否正确
- zip文件是否完整
- 是否有读取权限

## 📞 技术支持

如有问题，请检查：
1. 日志文件: `logs/trading_*.log`
2. 训练报告: `reports/ml_training/`
3. 模型文件: `data/ml_models/`

## 🎉 下一步

1. ✅ 完成首次训练
2. ✅ 启动持续学习调度器
3. ✅ 将ML预测集成到交易策略
4. ✅ 监控模型性能
5. ✅ 定期优化和调整

---

**系统版本**: v1.0
**创建日期**: 2026-02-08
**状态**: ✅ 已完成并可使用
