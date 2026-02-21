# Tushare数据源配置指南

## 📋 为什么使用Tushare？

相比akshare，Tushare具有以下优势：
- ✅ 数据更稳定可靠
- ✅ API接口规范
- ✅ 数据质量高
- ✅ 更新及时
- ✅ 支持更多数据类型

## 🚀 快速配置（3步）

### 步骤1：注册获取Token

1. 访问：https://tushare.pro/register
2. 填写邮箱和密码注册（免费）
3. 登录后点击"个人中心"
4. 在"接口TOKEN"处复制你的token

**示例token格式**：`1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef`

### 步骤2：安装Tushare

```bash
pip install tushare
```

### 步骤3：配置Token

编辑 `config.py` 文件，找到以下行：

```python
# Tushare配置
TUSHARE_TOKEN = ''  # 需要用户填写
```

将你的token填入：

```python
# Tushare配置
TUSHARE_TOKEN = '你的token粘贴在这里'
```

**完成！** 🎉

---

## 🧪 测试配置

运行测试脚本验证配置：

```bash
cd quant_trading_pdf
python tushare_data.py
```

**预期输出**：
```
============================================================
Tushare数据获取模块测试
============================================================

✓ Token已配置: 1234567890...

1. 测试获取沪深300成分股...
✓ 成功获取 300 只股票
示例: ['600000.SH', '600004.SH', '600006.SH', '600007.SH', '600008.SH']

2. 测试获取股票数据...
✓ 成功获取 600000.SH 数据
数据行数: 30

最近5天数据:
            open  close   high    low    volume  ...
2024-01-15  10.5  10.6   10.7   10.4   123456  ...
...

3. 测试获取基本信息...
✓ 成功获取基本信息
股票名称: 浦发银行
所属行业: 银行
PE: 5.2
PB: 0.6
```

---

## 📊 使用Tushare选股

### 方法1：直接使用（推荐）

创建一个新的选股脚本 `stock_selector_tushare.py`：

```python
from tushare_data import TushareDataFetcher
import config

# 创建数据获取器
fetcher = TushareDataFetcher(token=config.TUSHARE_TOKEN)

# 获取沪深300成分股
stock_list = fetcher.get_stock_pool('hs300')
print(f"获取到 {len(stock_list)} 只股票")

# 获取单只股票数据
data = fetcher.fetch_stock_data('600000.SH', days=60)
print(data.head())

# 获取基本信息
info = fetcher.get_stock_basic_info('600000.SH')
print(f"PE: {info.get('pe')}, PB: {info.get('pb')}")
```

### 方法2：修改现有选股器

修改 `stock_selector.py`，在文件开头添加：

```python
# 选择数据源
if config.DATA_SOURCE == 'tushare':
    from tushare_data import TushareDataFetcher
    data_fetcher = TushareDataFetcher(token=config.TUSHARE_TOKEN)
else:
    # 使用akshare（默认）
    import akshare as ak
```

---

## ⚠️ 使用限制

### 免费版限制

- **调用频率**：200次/分钟
- **积分要求**：部分高级接口需要积分
- **数据延迟**：实时行情有15分钟延迟

### 获取更多权限

1. **每日签到**：登录后每日签到可获得积分
2. **分享推广**：推荐新用户注册可获得积分
3. **付费升级**：购买VIP可获得更高权限

**对于选股系统**：免费版完全够用！

---

## 🔄 数据源对比

| 特性 | Akshare | Tushare |
|------|---------|---------|
| 注册要求 | 无 | 需要注册 |
| 稳定性 | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| 数据质量 | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| API规范性 | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| 调用限制 | 无明确限制 | 200次/分钟 |
| 数据类型 | 丰富 | 非常丰富 |
| 文档质量 | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ |

**推荐**：生产环境使用Tushare，开发测试可用Akshare

---

## 🛠️ 常见问题

### Q1: Token无效怎么办？

**A**:
1. 检查token是否完整复制（64位字符）
2. 确认账号已激活（查看注册邮箱）
3. 重新登录获取新token

### Q2: 调用频率超限怎么办？

**A**:
1. 增加请求延迟（已在代码中实现）
2. 减少同时分析的股票数量
3. 使用缓存避免重复请求

### Q3: 某些数据获取失败？

**A**:
1. 检查股票代码格式（需要带市场后缀，如.SH）
2. 确认该股票在交易日有数据
3. 查看是否需要更高积分权限

### Q4: 如何切换回Akshare？

**A**:
编辑 `config.py`：
```python
DATA_SOURCE = 'akshare'  # 改回akshare
```

---

## 📚 更多资源

- **Tushare官网**：https://tushare.pro/
- **API文档**：https://tushare.pro/document/2
- **社区论坛**：https://waditu.com/
- **积分规则**：https://tushare.pro/document/1?doc_id=13

---

## ✅ 配置检查清单

- [ ] 已注册Tushare账号
- [ ] 已获取Token
- [ ] 已安装tushare包（`pip install tushare`）
- [ ] 已在config.py中配置Token
- [ ] 已运行测试脚本验证
- [ ] 测试获取股票池成功
- [ ] 测试获取股票数据成功

**全部完成后，您就可以使用稳定的Tushare数据源进行选股了！** 🎉

---

## 🎯 下一步

配置完成后，运行选股系统：

```bash
# 使用Tushare数据源运行选股
python daily_stock_selector.py --now
```

如有问题，请查看日志文件或联系技术支持。
