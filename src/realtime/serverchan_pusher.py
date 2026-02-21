"""
Server酱微信推送服务
支持将预测结果推送到微信
"""

import sys
sys.path.append('C:\\Users\\55155\\quant_trading_pdf')

import requests
import json
import logging
from datetime import datetime
from typing import Dict, Optional

logger = logging.getLogger(__name__)


class ServerChanPusher:
    """Server酱推送服务"""

    def __init__(self, sendkey: str):
        """
        初始化Server酱推送服务

        参数:
            sendkey: Server酱的SendKey
                    获取方式: https://sct.ftqq.com/
                    1. 登录Server酱官网
                    2. 微信扫码绑定
                    3. 获取SendKey
        """
        self.sendkey = sendkey
        self.api_url = f"https://sctapi.ftqq.com/{sendkey}.send"
        logger.info(f"Server酱推送服务初始化完成")

    def send_message(self, title: str, content: str = "", desp: str = "") -> bool:
        """
        发送消息到微信

        参数:
            title: 消息标题（必填）
            content: 消息内容（可选）
            desp: 详细描述，支持Markdown（可选）

        返回:
            是否发送成功
        """
        try:
            data = {
                "title": title,
                "desp": desp if desp else content
            }

            response = requests.post(self.api_url, data=data, timeout=10)
            result = response.json()

            if result.get('code') == 0:
                logger.info(f"消息发送成功: {title}")
                return True
            else:
                logger.error(f"消息发送失败: {result.get('message')}")
                return False

        except Exception as e:
            logger.error(f"发送消息异常: {e}")
            return False

    def send_prediction(self, prediction: Dict) -> bool:
        """
        发送预测结果到微信

        参数:
            prediction: 预测结果字典

        返回:
            是否发送成功
        """
        try:
            signal = prediction.get('signal', 'N/A')
            confidence = prediction.get('confidence', 0)
            pred_value = prediction.get('prediction', 0)
            price = prediction.get('current_price', 0)
            timestamp = prediction.get('timestamp', '')

            # 根据信号选择emoji
            if signal == 'BUY':
                emoji = '📈'
                signal_text = '买入'
            elif signal == 'SELL':
                emoji = '📉'
                signal_text = '卖出'
            else:
                emoji = '➡️'
                signal_text = '持有'

            # 构建标题
            title = f"{emoji} AI量化交易信号: {signal_text}"

            # 构建详细内容（Markdown格式）
            desp = f"""
## {emoji} 交易信号: **{signal_text}**

---

### 📊 预测详情

- **信号**: {signal_text}
- **置信度**: {confidence:.2f}%
- **预测值**: {pred_value:.4f}
- **当前价格**: ¥{price:.2f}

---

### ⏰ 时间信息

- **生成时间**: {timestamp}

---

### 💡 操作建议

"""
            if signal == 'BUY':
                desp += "✅ **建议买入**\n\n根据AI模型预测，价格可能上涨。"
            elif signal == 'SELL':
                desp += "⚠️ **建议卖出**\n\n根据AI模型预测，价格可能下跌。"
            else:
                desp += "⏸️ **建议持有**\n\n根据AI模型预测，价格可能持平。"

            desp += f"\n\n---\n\n*AI量化交易系统 - 实时推送*"

            return self.send_message(title, desp=desp)

        except Exception as e:
            logger.error(f"发送预测消息异常: {e}")
            return False

    def send_test_message(self) -> bool:
        """发送测试消息"""
        title = "🎉 AI量化交易系统 - 测试消息"
        desp = """
## 测试消息

恭喜！Server酱推送配置成功！

---

### ✅ 功能说明

- 实时接收AI预测信号
- 买入/卖出/持有提醒
- 置信度和价格信息

---

### 📱 推送频率

- 每60秒推送一次预测结果
- 仅推送重要信号（可配置）

---

*AI量化交易系统已就绪*
"""
        return self.send_message(title, desp=desp)


def main():
    """测试Server酱推送"""
    print("=" * 80)
    print("Server酱微信推送测试")
    print("=" * 80)
    print()
    print("请按照以下步骤获取SendKey:")
    print("1. 访问: https://sct.ftqq.com/")
    print("2. 微信扫码登录")
    print("3. 复制SendKey")
    print()
    print("=" * 80)
    print()

    # 获取SendKey
    sendkey = input("请输入您的SendKey: ").strip()

    if not sendkey:
        print("错误: SendKey不能为空")
        return

    print()
    print("正在测试推送...")
    print()

    # 创建推送服务
    pusher = ServerChanPusher(sendkey)

    # 发送测试消息
    if pusher.send_test_message():
        print("✅ 测试消息发送成功！")
        print("请检查您的微信，应该会收到一条测试消息")
        print()

        # 发送模拟预测
        print("发送模拟预测消息...")
        test_prediction = {
            'signal': 'BUY',
            'confidence': 78.5,
            'prediction': 0.0234,
            'current_price': 3.52,
            'timestamp': datetime.now().isoformat()
        }

        if pusher.send_prediction(test_prediction):
            print("✅ 预测消息发送成功！")
            print()
            print("=" * 80)
            print("配置成功！")
            print("=" * 80)
            print()
            print("下一步:")
            print("1. 将SendKey保存到配置文件")
            print("2. 启动实时服务: python run_realtime_with_wechat.py")
            print()
        else:
            print("❌ 预测消息发送失败")
    else:
        print("❌ 测试消息发送失败")
        print()
        print("可能的原因:")
        print("1. SendKey错误")
        print("2. 网络连接问题")
        print("3. Server酱服务异常")


if __name__ == '__main__':
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    main()
