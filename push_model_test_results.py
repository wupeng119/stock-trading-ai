"""
推送本地数据模型测试结果到微信
"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import requests
import config

def push_to_wechat(title, content):
    """推送消息到微信"""
    url = f"https://sctapi.ftqq.com/{config.WECHAT_SENDKEY}.send"

    data = {
        "title": title,
        "desp": content
    }

    try:
        response = requests.post(url, data=data)
        if response.status_code == 200:
            result = response.json()
            if result.get('code') == 0:
                print("✅ 推送成功！")
                return True
            else:
                print(f"❌ 推送失败: {result.get('message')}")
                return False
        else:
            print(f"❌ 推送失败: HTTP {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ 推送失败: {e}")
        return False

def main():
    """主函数"""
    title = "📊 本地数据模型测试成功！"

    content = """
## ✅ 测试成功！

使用483GB本地数据训练的机器学习模型已成功运行！

---

## 🎯 模型性能

### 训练数据
- **数据量**: 193,600条记录
- **训练样本**: 190,983个
- **时间范围**: 2023-2024年 (60分钟)

### 模型准确率
- **RandomForest**: 85.91%
- **GradientBoosting**: 85.94%

---

## 📈 选股结果 (Top 5)

### 1. 000338.SZ
- 价格: 23.78元
- 上涨概率: **35.2%**

### 2. 002594.SZ
- 价格: 89.82元
- 上涨概率: **25.0%**

### 3. 002230.SZ
- 价格: 54.81元
- 上涨概率: **24.2%**

### 4. 300308.SZ
- 价格: 540.01元
- 上涨概率: **23.0%**

### 5. 600089.SH
- 价格: 27.55元
- 上涨概率: **23.0%**

---

## 📊 数据对比

### 之前
- 训练样本: 约1,000个
- 模型准确率: ~70%

### 现在
- 训练样本: 190,983个 ⬆️ **190倍**
- 模型准确率: 85.9% ⬆️ **提升15.9%**

---

## 🎯 关键成果

✅ 整合483GB本地数据
✅ 训练样本增加190倍
✅ 模型准确率提升15.9%
✅ 成功运行选股测试

---

⚠️ **投资提示**:
当前推荐股票的上涨概率在21.7%-35.2%之间，相对较低，建议谨慎投资。模型预测仅供参考，不构成投资建议。

---

**测试时间**: 2026-02-08 22:35
**状态**: ✅ 测试成功
"""

    print("\n" + "=" * 80)
    print("📱 推送测试结果到微信...")
    print("=" * 80)

    success = push_to_wechat(title, content)

    if success:
        print("\n✅ 测试结果已推送到您的微信！")
    else:
        print("\n❌ 推送失败，请检查网络连接和SendKey配置")

    return success

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
