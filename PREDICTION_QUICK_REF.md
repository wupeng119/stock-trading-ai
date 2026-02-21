# ⚡ 多因子+机器学习 - 快速参考

## 🎯 6大核心因子

```python
# 1. 价值因子 - 寻找低估
price_to_ma20 = close / ma20
if price_to_ma20 < 0.95: score += 20

# 2. 动量因子 - 捕捉趋势
momentum_20d = (close / close_20d_ago - 1) * 100
if momentum_20d > 5: score += 20

# 3. 质量因子 - 优质公司
if ROE > 15%: score += 20

# 4. 波动率因子 - 风险度量
volatility = returns.std() * sqrt(252)
if volatility < market_avg: score += 10

# 5. 流动性因子 - 可交易性
volume_ratio = volume / volume_ma20
if volume_ratio > 1.5: score += 10

# 6. 技术因子 - 技术信号
if MA5 > MA10 > MA20 > MA60: score += 30
```

---

## 🤖 4种机器学习模型

```python
# 1. Random Forest（稳定）
from sklearn.ensemble import RandomForestClassifier
model = RandomForestClassifier(n_estimators=100)

# 2. XGBoost（精度高）
import xgboost as xgb
model = xgb.XGBClassifier(n_estimators=100)

# 3. LightGBM（速度快）
import lightgbm as lgb
model = lgb.LGBMClassifier(n_estimators=100)

# 4. LSTM（深度学习）
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense
model = Sequential([
    LSTM(50, input_shape=(60, 30)),
    Dense(1, activation='sigmoid')
])
```

---

## 🎯 模型融合

```python
# 加权平均
final_score = (
    0.30 * factor_score +
    0.25 * rf_pred +
    0.25 * xgb_pred +
    0.20 * lgb_pred
)

# 投资建议
if final_score >= 70:
    recommendation = "强烈买入"
elif final_score >= 60:
    recommendation = "买入"
elif final_score >= 40:
    recommendation = "持有"
else:
    recommendation = "卖出"
```

---

## 📊 评估指标

```python
# 分类指标
accuracy = accuracy_score(y_true, y_pred)      # 目标: >55%
precision = precision_score(y_true, y_pred)    # 目标: >60%
recall = recall_score(y_true, y_pred)          # 目标: >50%
auc = roc_auc_score(y_true, y_pred_proba)      # 目标: >0.6

# 交易指标
sharpe_ratio = returns.mean() / returns.std() * sqrt(252)  # 目标: >1.5
max_drawdown = (cum_returns / cum_returns.cummax() - 1).min()  # 目标: <20%
win_rate = (returns > 0).sum() / len(returns)  # 目标: >50%
```

---

## 🚀 快速开始

```bash
# 1. 安装依赖
pip install scikit-learn xgboost lightgbm

# 2. 运行测试
python advanced_stock_predictor.py

# 3. 集成到系统
from integrated_prediction_system import IntegratedPredictionSystem
predictor = IntegratedPredictionSystem()
result = predictor.predict_stock(stock_data)
```

---

## 💡 最佳实践

### ✅ 应该做的
1. **因子优先**：先优化因子，再优化模型
2. **交叉验证**：避免过拟合
3. **滚动训练**：每月重新训练
4. **模型融合**：多模型投票
5. **风险控制**：设置止损止盈

### ❌ 不应该做的
1. ~~过多因子~~（>30个）
2. ~~过度拟合~~（训练集100%准确）
3. ~~忽略交易成本~~
4. ~~追求完美预测~~（55%已经很好）
5. ~~频繁调整模型~~（保持稳定）

---

## 📈 预期效果

| 指标 | 优化前 | 优化后 | 提升 |
|------|--------|--------|------|
| 准确率 | 50-52% | 55-60% | +5-8% |
| 夏普比率 | 1.0-1.5 | 1.8-2.5 | +0.8-1.0 |
| 年化收益 | 10-15% | 18-25% | +8-10% |
| 最大回撤 | 15-20% | 10-15% | -5% |

---

## 🎯 记住这些

✅ **因子质量 > 模型复杂度**
✅ **简单模型 + 好因子 > 复杂模型 + 差因子**
✅ **55%准确率已经很好**（不要追求100%）
✅ **持续优化 > 一次完美**
❌ **不要过拟合**（训练集和测试集都要好）

---

*保存此文件作为快速参考！*
