"""
量化交易系统 - Telegram通知模块
通过Telegram Bot API发送交易通知
"""

import logging
import requests
from notifier import Notifier

# 配置日志
logger = logging.getLogger(__name__)


class TelegramNotifier(Notifier):
    """Telegram通知器"""

    def __init__(self, bot_token=None, chat_id=None, enabled=True):
        """
        初始化Telegram通知器

        参数:
            bot_token: Telegram Bot Token (从 @BotFather 获取)
            chat_id: 目标聊天ID (可以是用户ID或群组ID)
            enabled: 是否启用通知
        """
        super().__init__(enabled)
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.api_url = f"https://api.telegram.org/bot{bot_token}/sendMessage" if bot_token else None

        if not bot_token or not chat_id:
            logger.warning("Telegram通知器未配置完整，请设置bot_token和chat_id")
            self.enabled = False

    def send(self, title, message, level='INFO'):
        """
        发送Telegram通知

        参数:
            title: 通知标题
            message: 通知内容
            level: 通知级别

        返回:
            bool: 发送是否成功
        """
        if not self.enabled:
            logger.debug("Telegram通知器未启用")
            return False

        if not self.bot_token or not self.chat_id:
            logger.error("Telegram配置不完整")
            return False

        try:
            # 格式化消息
            formatted_message = self.format_message(title, message, level)

            # 添加表情符号
            emoji_map = {
                'INFO': '📊',
                'WARNING': '⚠️',
                'ERROR': '❌',
                'CRITICAL': '🚨'
            }
            emoji = emoji_map.get(level, '📊')

            # 构建消息
            text = f"{emoji} *{title}*\n\n{message}"

            # 发送请求
            payload = {
                'chat_id': self.chat_id,
                'text': text,
                'parse_mode': 'Markdown'
            }

            response = requests.post(self.api_url, json=payload, timeout=10)

            if response.status_code == 200:
                result = response.json()
                if result.get('ok'):
                    logger.info(f"Telegram通知发送成功: {title}")
                    return True
                else:
                    logger.error(f"Telegram API返回错误: {result}")
                    return False
            else:
                logger.error(f"Telegram请求失败: {response.status_code}")
                return False

        except requests.exceptions.Timeout:
            logger.error("Telegram请求超时")
            return False
        except Exception as e:
            logger.error(f"Telegram通知发送失败: {e}")
            return False

    def send_photo(self, photo_path, caption=None):
        """
        发送图片通知

        参数:
            photo_path: 图片路径
            caption: 图片说明

        返回:
            bool: 发送是否成功
        """
        if not self.enabled or not self.bot_token or not self.chat_id:
            return False

        try:
            url = f"https://api.telegram.org/bot{self.bot_token}/sendPhoto"

            with open(photo_path, 'rb') as photo:
                files = {'photo': photo}
                data = {'chat_id': self.chat_id}
                if caption:
                    data['caption'] = caption

                response = requests.post(url, files=files, data=data, timeout=30)

            if response.status_code == 200 and response.json().get('ok'):
                logger.info(f"Telegram图片发送成功")
                return True
            return False

        except Exception as e:
            logger.error(f"Telegram图片发送失败: {e}")
            return False


# ==================== 测试代码 ====================
if __name__ == '__main__':
    print("=" * 60)
    print("Telegram通知模块测试")
    print("=" * 60)

    # 从环境变量或配置文件读取
    import os
    bot_token = os.getenv('TELEGRAM_BOT_TOKEN', '')
    chat_id = os.getenv('TELEGRAM_CHAT_ID', '')

    if bot_token and chat_id:
        notifier = TelegramNotifier(bot_token=bot_token, chat_id=chat_id)
        success = notifier.send(
            title="量化交易系统测试",
            message="这是一条测试消息\n系统运行正常",
            level='INFO'
        )
        print(f"发送结果: {'成功' if success else '失败'}")
    else:
        print("请设置环境变量 TELEGRAM_BOT_TOKEN 和 TELEGRAM_CHAT_ID")
        print("获取方式:")
        print("1. 在Telegram中搜索 @BotFather 创建Bot获取Token")
        print("2. 发送消息给Bot后，访问 https://api.telegram.org/bot<TOKEN>/getUpdates 获取chat_id")
