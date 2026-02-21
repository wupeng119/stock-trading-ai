# 敏感信息安全配置指南

## ⚠️ 重要提示

本项目已完成敏感信息安全加固，所有API密钥和敏感配置已从代码中移除，改为使用环境变量管理。

---

## 📋 已修复的安全问题

### 1. 移除硬编码密钥
- ✅ 微信通知密钥 (WECHAT_SENDKEY)
- ✅ Tushare API Token (TUSHARE_TOKEN)
- ✅ 邮箱密码 (EMAIL_PASSWORD)
- ✅ 券商账户密码 (BROKER_PASSWORD)

### 2. 新增文件
- ✅ `.env.example` - 配置模板文件
- ✅ `.env` - 实际配置文件（已加入 .gitignore）
- ✅ `.gitignore` - Git忽略规则
- ✅ `config_loader.py` - 配置加载器

### 3. 修改文件
- ✅ `config.py` - 使用环境变量替代硬编码

---

## 🚀 快速开始

### 步骤1：配置环境变量

**方式A：使用 .env 文件（推荐）**

1. 已为你创建了 `.env` 文件，包含原有的密钥
2. 如需修改，直接编辑 `.env` 文件
3. 确保 `.env` 文件不要上传到Git

**方式B：使用系统环境变量**

Windows PowerShell:
```powershell
$env:WECHAT_SENDKEY="your_sendkey_here"
$env:TUSHARE_TOKEN="your_token_here"
```

Windows CMD:
```cmd
set WECHAT_SENDKEY=your_sendkey_here
set TUSHARE_TOKEN=your_token_here
```

Linux/Mac:
```bash
export WECHAT_SENDKEY="your_sendkey_here"
export TUSHARE_TOKEN="your_token_here"
```

### 步骤2：验证配置

运行配置验证工具：

```bash
python config_loader.py
```

输出示例：
```
============================================================
配置加载器测试
============================================================

.env 文件加载: ✓ 成功

配置验证:
✓ 所有必需配置已设置

配置状态:
  WECHAT_SENDKEY: SCT313...
  TUSHARE_TOKEN: cc27dd...
  EMAIL_PASSWORD: 未配置
  BROKER_ACCOUNT: 未配置
  BROKER_PASSWORD: 未配置
```

### 步骤3：运行系统

配置完成后，正常运行系统：

```bash
python main.py --mode backtest
```

---

## 📝 配置项说明

### 必需配置

| 配置项 | 说明 | 获取方式 |
|--------|------|----------|
| `WECHAT_SENDKEY` | 微信通知密钥 | https://sct.ftqq.com/ |

### 可选配置

| 配置项 | 说明 | 获取方式 |
|--------|------|----------|
| `TUSHARE_TOKEN` | Tushare数据源Token | https://tushare.pro/register |
| `EMAIL_PASSWORD` | 邮箱授权码 | QQ邮箱设置 → 账户 → 生成授权码 |
| `BROKER_ACCOUNT` | 券商账户 | 券商提供 |
| `BROKER_PASSWORD` | 券商密码 | 券商提供 |

---

## 🔒 安全最佳实践

### 1. 保护 .env 文件

```bash
# 确保 .env 已加入 .gitignore
git check-ignore .env

# 如果未忽略，手动添加
echo ".env" >> .gitignore
```

### 2. 检查Git历史

如果之前已经提交过包含密钥的文件：

```bash
# 查看历史提交
git log --all --full-history -- config.py

# 如果发现敏感信息，需要清理历史（谨慎操作）
# 建议使用 git-filter-repo 或 BFG Repo-Cleaner
```

### 3. 定期更换密钥

- 微信SendKey：每3-6个月更换一次
- Tushare Token：如有泄露立即更换
- 券商密码：定期修改

### 4. 权限控制

```bash
# Linux/Mac: 限制 .env 文件权限
chmod 600 .env

# 只有文件所有者可以读写
```

---

## 🧪 测试验证

### 测试1：配置加载

```bash
python config_loader.py
```

### 测试2：微信通知

```bash
python test_wechat_notification.py
```

### 测试3：数据获取

```bash
python test_data_and_notification.py
```

---

## ❓ 常见问题

### Q1: 提示 "微信通知器未配置SendKey"

**原因**: `.env` 文件未加载或 WECHAT_SENDKEY 未设置

**解决**:
1. 检查 `.env` 文件是否存在
2. 检查 `WECHAT_SENDKEY` 是否正确填写
3. 运行 `python config_loader.py` 验证

### Q2: 配置修改后不生效

**原因**: 环境变量缓存

**解决**:
1. 重启Python进程
2. 或使用 `importlib.reload(config)`

### Q3: 如何在生产环境部署

**建议**:
1. 使用系统环境变量（不使用 .env 文件）
2. 使用密钥管理服务（如 AWS Secrets Manager）
3. 使用容器环境变量（Docker/K8s）

---

## 📚 相关文档

- [Server酱文档](https://sct.ftqq.com/sendkey)
- [Tushare文档](https://tushare.pro/document/2)
- [Python-dotenv文档](https://github.com/theskumar/python-dotenv)

---

## ✅ 检查清单

在提交代码前，请确认：

- [ ] `.env` 文件已加入 `.gitignore`
- [ ] `config.py` 中无硬编码密钥
- [ ] `.env.example` 已更新（不含真实密钥）
- [ ] 运行 `python config_loader.py` 验证通过
- [ ] Git历史中无敏感信息

---

## 🆘 紧急情况

如果密钥已泄露：

1. **立即更换密钥**
   - 微信SendKey: 登录 https://sct.ftqq.com/ 重新生成
   - Tushare Token: 登录 https://tushare.pro/ 重置Token

2. **检查异常使用**
   - 查看Server酱推送记录
   - 查看Tushare API调用记录

3. **清理Git历史**
   - 使用 BFG Repo-Cleaner 清理历史提交
   - 强制推送到远程仓库

---

**最后更新**: 2026-02-09
**维护者**: 量化交易系统开发团队
