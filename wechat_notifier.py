"""
量化交易系统 - 微信通知器
使用Server酱（https://sct.ftqq.com/）实现微信推送
"""

import requests
import logging
from notifier import Notifier
import config

# 配置日志
logger = logging.getLogger(__name__)


class WeChatNotifier(Notifier):
    """微信通知器（基于Server酱）"""

    def __init__(self, sendkey=None, enabled=True):
        """
        初始化微信通知器

        参数:
            sendkey: Server酱SendKey（从 https://sct.ftqq.com/ 获取）
            enabled: 是否启用
        """
        super().__init__(enabled)
        self.sendkey = sendkey or getattr(config, 'WECHAT_SENDKEY', '')
        self.api_url = f'https://sctapi.ftqq.com/{self.sendkey}.send'

        if not self.sendkey:
            logger.warning('微信通知器未配置SendKey，将禁用')
            self.enabled = False

    def send(self, title, message, level='INFO'):
        """
        发送微信通知

        参数:
            title: 通知标题
            message: 通知内容（支持Markdown格式）
            level: 通知级别

        返回:
            bool: 发送是否成功
        """
        if not self.enabled:
            logger.debug('微信通知器未启用')
            return False

        if not self.sendkey:
            logger.error('微信通知器SendKey未配置')
            return False

        try:
            # 添加级别标识
            level_emoji = {
                'INFO': 'ℹ️',
                'WARNING': '⚠️',
                'ERROR': '❌',
                'CRITICAL': '🚨'
            }
            emoji = level_emoji.get(level, 'ℹ️')
            full_title = f'{emoji} {title}'

            # 构造请求数据
            data = {
                'title': full_title,
                'desp': message
            }

            # 发送POST请求
            response = requests.post(self.api_url, data=data, timeout=10)
            response.raise_for_status()

            result = response.json()

            if result.get('code') == 0:
                logger.info(f'微信通知发送成功: {title}')
                return True
            else:
                logger.error(f'微信通知发送失败: {result.get("message")}')
                return False

        except requests.exceptions.Timeout:
            logger.error('微信通知发送超时')
            return False
        except requests.exceptions.RequestException as e:
            logger.error(f'微信通知发送失败: {e}')
            return False
        except Exception as e:
            logger.error(f'微信通知发送异常: {e}')
            return False


# ==================== 测试代码 ====================
if __name__ == '__main__':
    print("=" * 60)
    print("微信通知器测试")
    print("=" * 60)

    # 创建微信通知器
    notifier = WeChatNotifier()

    if notifier.is_enabled():
        print("\n✓ 微信通知器已启用")
        print(f"API地址: {notifier.api_url}")

        # 测试发送
        print("\n发送测试通知...")
        success = notifier.send(
            title='量化交易系统测试',
            message='这是一条测试消息\n\n**系统状态**: 正常\n**时间**: 2024-01-01 12:00:00',
            level='INFO'
        )

        if success:
            print("✓ 测试通知发送成功")
        else:
            print("✗ 测试通知发送失败")
    else:
        print("\n✗ 微信通知器未启用")
        print("请在 config.py 中配置 WECHAT_SENDKEY")
        print("获取SendKey: https://sct.ftqq.com/")
