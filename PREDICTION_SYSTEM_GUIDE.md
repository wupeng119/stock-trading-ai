# 🎯 多因子+机器学习融合框架 - 完整指南

## 📊 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                    股票预测系统架构                          │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  第1层：数据层                                               │
│  ├─ 行情数据（OHLCV）                                       │
│  ├─ 财务数据（PE、PB、ROE）                                 │
│  ├─ 市场数据（大盘指数、板块）                              │
│  └─ 另类数据（新闻、情绪）                                  │
│                                                              │
│  第2层：因子层（Alpha因子）                                  │
│  ├─ 价值因子（Value）      - 寻找低估股票                   │
│  ├─ 动量因子（Momentum）   - 趋势延续                       │
│  ├─ 质量因子（Quality）    - 基本面质量                     │
│  ├─ 波动率因子（Volatility）- 风险度量                      │
│  ├─ 流动性因子（Liquidity） - 交易活跃度                    │
│  └─ 技术因子（Technical）   - 技术指标                      │
│                                                              │
│  第3层：模型层                                               │
│  ├─ 因子评分模型（规则based）                               │
│  ├─ 机器学习模型（RandomForest、GBDT）                      │
│  ├─ 深度学习模型（LSTM、Transformer）                       │
│  └─ 集成模型（Ensemble）                                    │
│                                                              │
│  第4层：决策层                                               │
│  ├─ 预测融合（加权平均）                                    │
│  ├─ 风险控制（止损止盈）                                    │
│  ├─ 仓位管理（Kelly公式）                                   │
│  └─ 交易执行                                                │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## 🔬 核心因子详解

### **1. 价值因子（Value Factors）**

**目标**：寻找被低估的股票

```python
# 核心指标
- PE倒数（EP）：盈利收益率
- PB倒数（BP）：账面市值比
- 价格相对MA：当前价格/均线
- 价格相对高点：当前价格/历史高点

# 评分逻辑
if 价格 < MA20 * 0.95:  # 低于均线5%
    score += 20  # 可能被低估
elif 价格 > MA20 * 1.05:  # 高于均线5%
    score -= 10  # 可能被高估
```

**参考**：
- Fama-French三因子模型
- 巴菲特价值投资理念

---

### **2. 动量因子（Momentum Factors）**

**目标**：捕捉趋势延续

```python
# 核心指标
- 短期动量：1日、5日收益率
- 中期动量：10日、20日收益率
- 长期动量：60日、120日收益率
- 动量加速度：短期动量 - 长期动量

# 评分逻辑
if 5日涨幅 > 3%:
    score += 20  # 强势上涨
elif 5日跌幅 > 3%:
    score -= 20  # 弱势下跌

# 动量反转（短期）
if 1日涨幅 > 5%:
    score -= 10  # 短期超买，可能回调
```

**参考**：
- Jegadeesh and Titman (1993)
- Carhart四因子模型

---

### **3. 质量因子（Quality Factors）**

**目标**：选择高质量公司

```python
# 核心指标
- ROE：净资产收益率
- 盈利稳定性：利润波动率
- 价格稳定性：波动率倒数
- 成交量稳定性：成交量波动率倒数

# 评分逻辑
if ROE > 15%:
    score += 20  # 高盈利能力
if 价格波动率 < 市场平均:
    score += 10  # 稳定性好
```

**参考**：
- Piotroski F-Score
- Buffett质量投资

---

### **4. 波动率因子（Volatility Factors）**

**目标**：度量风险

```python
# 核心指标
- 历史波动率：收益率标准差
- ATR：平均真实波幅
- 波动率偏度：收益率分布偏度
- 波动率变化：短期/长期波动率

# 评分逻辑
if 波动率 < 市场平均 * 0.8:
    score += 10  # 低波动，风险小
elif 波动率 > 市场平均 * 1.5:
    score -= 15  # 高波动，风险大
```

**参考**：
- VIX指数
- Black-Scholes模型

---

### **5. 流动性因子（Liquidity Factors）**

**目标**：确保可交易性

```python
# 核心指标
- 成交量比率：当前成交量/均值
- 成交额：价格 × 成交量
- 换手率：成交量/流通股本
- Amihud非流动性：|收益率|/成交额

# 评分逻辑
if 成交量 > 均值 * 1.5:
    score += 10  # 流动性好
elif 成交量 < 均值 * 0.5:
    score -= 15  # 流动性差
```

**参考**：
- Amihud (2002)
- Pastor-Stambaugh流动性因子

---

### **6. 技术因子（Technical Factors）**

**目标**：技术分析信号

```python
# 核心指标
- 均线系统：MA5、MA10、MA20、MA60
- MACD：趋势指标
- RSI：超买超卖
- 布林带：波动通道
- KDJ：随机指标

# 评分逻辑
if MA5 > MA10 > MA20 > MA60:
    score += 30  # 多头排列
if MACD金叉 and MACD > 0:
    score += 20  # 强势金叉
if RSI < 30:
    score += 15  # 超卖反弹
elif RSI > 70:
    score -= 15  # 超买回调
```

**参考**：
- 技术分析经典理论
- 量化技术指标

---

## 🤖 机器学习模型

### **模型1：随机森林（Random Forest）**

**优势**：
- 处理非线性关系
- 特征重要性分析
- 抗过拟合

```python
from sklearn.ensemble import RandomForestClassifier

model = RandomForestClassifier(
    n_estimators=100,      # 100棵树
    max_depth=10,          # 最大深度10
    min_samples_split=20,  # 最小分裂样本20
    random_state=42
)

# 训练
model.fit(X_train, y_train)

# 预测
prediction = model.predict_proba(X_test)[:, 1]
```

**特征重要性**：
```python
importances = model.feature_importances_
# 查看哪些因子最重要
```

---

### **模型2：梯度提升（Gradient Boosting）**

**优势**：
- 更高的预测精度
- 串行优化
- 处理复杂模式

```python
from sklearn.ensemble import GradientBoostingClassifier

model = GradientBoostingClassifier(
    n_estimators=100,
    learning_rate=0.1,
    max_depth=5,
    random_state=42
)
```

---

### **模型3：XGBoost（推荐）**

**优势**：
- 业界最强
- 速度快
- 效果好

```python
import xgboost as xgb

model = xgb.XGBClassifier(
    n_estimators=100,
    max_depth=6,
    learning_rate=0.1,
    subsample=0.8,
    colsample_bytree=0.8,
    random_state=42
)
```

---

### **模型4：LightGBM（推荐）**

**优势**：
- 更快的训练速度
- 更低的内存占用
- 适合大数据集

```python
import lightgbm as lgb

model = lgb.LGBMClassifier(
    n_estimators=100,
    max_depth=6,
    learning_rate=0.1,
    num_leaves=31,
    random_state=42
)
```

---

## 🎯 模型融合策略

### **方法1：简单平均**

```python
# 多个模型预测
pred1 = model1.predict_proba(X)[:, 1]
pred2 = model2.predict_proba(X)[:, 1]
pred3 = model3.predict_proba(X)[:, 1]

# 简单平均
final_pred = (pred1 + pred2 + pred3) / 3
```

---

### **方法2：加权平均**

```python
# 根据模型表现设置权重
weights = {
    'factor_score': 0.3,    # 因子评分30%
    'random_forest': 0.25,  # 随机森林25%
    'xgboost': 0.25,        # XGBoost 25%
    'lightgbm': 0.20        # LightGBM 20%
}

final_pred = (
    weights['factor_score'] * factor_score +
    weights['random_forest'] * rf_pred +
    weights['xgboost'] * xgb_pred +
    weights['lightgbm'] * lgb_pred
)
```

---

### **方法3：Stacking（推荐）**

```python
from sklearn.ensemble import StackingClassifier

# 第1层：基础模型
base_models = [
    ('rf', RandomForestClassifier()),
    ('xgb', xgb.XGBClassifier()),
    ('lgb', lgb.LGBMClassifier())
]

# 第2层：元模型
meta_model = LogisticRegression()

# Stacking
stacking_model = StackingClassifier(
    estimators=base_models,
    final_estimator=meta_model,
    cv=5
)

stacking_model.fit(X_train, y_train)
```

---

## 📈 特征工程

### **特征选择**

```python
from sklearn.feature_selection import SelectKBest, f_classif

# 选择Top 30特征
selector = SelectKBest(f_classif, k=30)
X_selected = selector.fit_transform(X, y)

# 查看选中的特征
selected_features = X.columns[selector.get_support()]
```

---

### **特征交叉**

```python
# 创建交叉特征
df['momentum_x_volume'] = df['momentum_20d'] * df['volume_ratio']
df['value_x_quality'] = df['value_ep'] * df['quality_roe']
df['tech_x_volatility'] = df['tech_ma_bullish'] * (1 / df['volatility_20d'])
```

---

### **特征标准化**

```python
from sklearn.preprocessing import StandardScaler, RobustScaler

# 标准化（均值0，方差1）
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

# 鲁棒标准化（对异常值不敏感）
robust_scaler = RobustScaler()
X_robust = robust_scaler.fit_transform(X)
```

---

## 🎓 模型训练流程

### **完整训练流程**

```python
# 1. 数据准备
df = load_stock_data()
df = calculate_factors(df)

# 2. 创建标签
df['target'] = (df['close'].shift(-5) > df['close']).astype(int)  # 5日后上涨

# 3. 特征和标签
features = ['value_score', 'momentum_score', 'technical_score', ...]
X = df[features]
y = df['target']

# 4. 划分训练集和测试集
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

# 5. 特征标准化
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)

# 6. 训练模型
model = xgb.XGBClassifier()
model.fit(X_train_scaled, y_train)

# 7. 评估
y_pred = model.predict(X_test_scaled)
accuracy = accuracy_score(y_test, y_pred)
print(f"准确率: {accuracy:.2%}")

# 8. 保存模型
import pickle
with open('model.pkl', 'wb') as f:
    pickle.dump(model, f)
```

---

## 📊 模型评估指标

### **分类指标**

```python
from sklearn.metrics import (
    accuracy_score,      # 准确率
    precision_score,     # 精确率
    recall_score,        # 召回率
    f1_score,           # F1分数
    roc_auc_score,      # AUC
    confusion_matrix    # 混淆矩阵
)

# 计算所有指标
accuracy = accuracy_score(y_true, y_pred)
precision = precision_score(y_true, y_pred)
recall = recall_score(y_true, y_pred)
f1 = f1_score(y_true, y_pred)
auc = roc_auc_score(y_true, y_pred_proba)

print(f"准确率: {accuracy:.2%}")
print(f"精确率: {precision:.2%}")
print(f"召回率: {recall:.2%}")
print(f"F1分数: {f1:.2%}")
print(f"AUC: {auc:.2%}")
```

---

### **回测指标**

```python
# 年化收益率
annual_return = (final_value / initial_value) ** (252 / days) - 1

# 最大回撤
cumulative_returns = (1 + returns).cumprod()
running_max = cumulative_returns.cummax()
drawdown = (cumulative_returns - running_max) / running_max
max_drawdown = drawdown.min()

# 夏普比率
sharpe_ratio = returns.mean() / returns.std() * np.sqrt(252)

# 胜率
win_rate = (returns > 0).sum() / len(returns)
```

---

## 🚀 实战应用

### **每日选股流程**

```python
# 1. 获取股票池
stock_pool = get_stock_pool('hs300')  # 沪深300

# 2. 批量预测
predictions = {}
for stock in stock_pool:
    data = fetch_stock_data(stock)
    pred = predictor.predict_stock(data)
    predictions[stock] = pred

# 3. 排序选股
df_pred = pd.DataFrame(predictions).T
df_pred = df_pred.sort_values('综合评分', ascending=False)

# 4. Top 10推荐
top_10 = df_pred.head(10)
print("今日推荐Top 10:")
print(top_10[['综合评分', '投资建议', '置信度']])
```

---

### **实时监控**

```python
import schedule
import time

def daily_prediction():
    """每日预测任务"""
    logger.info("开始每日预测...")

    # 获取数据
    stocks = get_stock_pool()

    # 预测
    results = []
    for stock in stocks:
        data = fetch_stock_data(stock)
        pred = predictor.predict_stock(data)
        results.append({
            'stock': stock,
            'score': pred['综合评分'],
            'recommendation': pred['投资建议']
        })

    # 保存结果
    df = pd.DataFrame(results)
    df.to_csv(f'predictions_{datetime.now().date()}.csv')

    logger.info("预测完成！")

# 每天早上9点执行
schedule.every().day.at("09:00").do(daily_prediction)

while True:
    schedule.run_pending()
    time.sleep(60)
```

---

## 💡 最佳实践

### **1. 数据质量**
- ✅ 使用高质量数据源
- ✅ 处理缺失值和异常值
- ✅ 数据标准化
- ❌ 不要使用未来数据（避免前视偏差）

### **2. 因子设计**
- ✅ 多样化因子（价值、动量、质量等）
- ✅ 因子正交化（降低相关性）
- ✅ 因子标准化
- ❌ 不要过度拟合历史数据

### **3. 模型训练**
- ✅ 使用交叉验证
- ✅ 防止过拟合（正则化、早停）
- ✅ 模型集成
- ❌ 不要在测试集上调参

### **4. 风险控制**
- ✅ 设置止损止盈
- ✅ 仓位管理
- ✅ 分散投资
- ❌ 不要满仓单只股票

### **5. 持续优化**
- ✅ 定期重新训练模型
- ✅ 监控模型表现
- ✅ 根据市场变化调整
- ❌ 不要频繁更换策略

---

## 📁 文件说明

1. **`integrated_prediction_system.py`** - 完整的多因子+机器学习框架
2. **`advanced_stock_predictor.py`** - 实战版预测系统（已测试）
3. 本文档 - 完整使用指南

---

## 🎯 下一步行动

### **第1周：理解框架**
```bash
# 1. 运行示例
python advanced_stock_predictor.py

# 2. 查看预测结果
# 3. 理解因子计算逻辑
```

### **第2周：集成到系统**
```python
# 1. 导入预测器
from advanced_stock_predictor import AdvancedStockPredictor

# 2. 在您的系统中使用
predictor = AdvancedStockPredictor()
prediction = predictor.predict_stock(stock_data)
```

### **第3周：优化和调参**
- 调整因子权重
- 尝试不同的机器学习模型
- 添加新的因子

---

## 🏆 预期效果

完成集成后，您的系统将：

✅ **多维度分析**：6大类因子，30+指标
✅ **智能预测**：机器学习+因子模型融合
✅ **高准确率**：目标准确率60-70%
✅ **风险可控**：置信度评估+风险提示

---

**记住**：没有100%准确的预测，关键是风险控制和持续优化！

*创建时间: 2026-02-11*
*版本: v1.0*
