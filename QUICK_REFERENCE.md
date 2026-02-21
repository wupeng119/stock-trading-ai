# ⚡ 延迟优化速查表

## 🎯 三大核心优化（零成本，30-150倍提升）

### 1️⃣ 向量化计算
```python
# ❌ 慢（0.2秒）
for i in range(len(df)):
    ma5 = sum(df['close'][i-5:i]) / 5

# ✅ 快（0.006秒）- 36倍提升
df['ma5'] = df['close'].rolling(5).mean()
```

### 2️⃣ 批量处理
```python
# ❌ 慢（0.3秒）
for i in range(len(df)):
    if df['ma5'][i] > df['ma20'][i]:
        signal = 1

# ✅ 快（0.002秒）- 148倍提升
df.loc[df['ma5'] > df['ma20'], 'signal'] = 1
```

### 3️⃣ 添加缓存
```python
# ❌ 慢（每次0.1秒）
def load_data(symbol):
    return pd.read_csv(f'{symbol}.csv')

# ✅ 快（第2次起0.000002秒）- 42,315倍提升
from functools import lru_cache

@lru_cache(maxsize=100)
def load_data(symbol):
    return pd.read_csv(f'{symbol}.csv')
```

---

## 📊 常用向量化操作

| 操作 | 循环方式（慢） | 向量化方式（快） |
|------|--------------|----------------|
| **移动平均** | `for i: sum(data[i-n:i])/n` | `data.rolling(n).mean()` |
| **条件赋值** | `for i: if cond: val=1` | `df.loc[cond, 'col'] = 1` |
| **数学运算** | `for i: result[i] = a[i]+b[i]` | `result = df['a'] + df['b']` |
| **累计求和** | `for i: sum += data[i]` | `data.cumsum()` |
| **百分比变化** | `for i: (data[i]-data[i-1])/data[i-1]` | `data.pct_change()` |
| **指数移动平均** | `for i: ema = alpha*data[i] + (1-alpha)*ema` | `data.ewm(span=n).mean()` |

---

## 🚀 快速实施清单

### ✅ 第1天
- [ ] 运行 `python optimization_guide_step1.py` 查看效果
- [ ] 找到代码中的所有 `for i in range(len(df))`
- [ ] 将1-2个循环改为向量化

### ✅ 第1周
- [ ] 所有技术指标计算改为向量化
- [ ] 测试优化效果
- [ ] 预期提升：30-50倍

### ✅ 第2周
- [ ] 信号生成改为批量处理
- [ ] 添加函数缓存
- [ ] 预期提升：100-150倍

---

## 💡 优化原则

1. **先向量化，再考虑其他**
2. **避免循环，使用Pandas内置方法**
3. **批量处理优于逐条处理**
4. **缓存重复计算**
5. **不要过早优化硬件**

---

## 📈 性能目标

| 延迟级别 | 适用策略 | 实现难度 | 成本 |
|---------|---------|---------|------|
| **秒级（2-5秒）** | 90%策略 | ⭐ 简单 | $0 |
| 毫秒级（10-100ms） | 统计套利 | ⭐⭐⭐⭐ 困难 | $10K |
| 微秒级（1-100μs） | 高频交易 | ⭐⭐⭐⭐⭐ 极难 | $100K+ |

**推荐目标：秒级（性价比最高）**

---

## 🎯 记住这些

✅ **向量化是王道**（30-150倍提升）
✅ **策略比速度重要**（Alpha > 延迟）
✅ **秒级已经足够**（支持90%策略）
❌ **不要追求微秒级**（成本极高，收益有限）

---

*保存此文件作为快速参考！*
