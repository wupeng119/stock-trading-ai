"""
量化交易系统 - 钉钉通知模块
通过钉钉机器人Webhook发送交易通知
"""

import logging
import requests
import hashlib
import hmac
import base64
import time
import urllib.parse
from notifier import Notifier

# 配置日志
logger = logging.getLogger(__name__)


class DingTalkNotifier(Notifier):
    """钉钉通知器"""

    def __init__(self, webhook_url=None, secret=None, enabled=True):
        """
        初始化钉钉通知器

        参数:
            webhook_url: 钉钉机器人Webhook地址
            secret: 加签密钥（可选，如果机器人开启了加签验证）
            enabled: 是否启用通知
        """
        super().__init__(enabled)
        self.webhook_url = webhook_url
        self.secret = secret

        if not webhook_url:
            logger.warning("钉钉通知器未配置Webhook地址")
            self.enabled = False

    def _generate_sign(self):
        """
        生成签名（如果配置了加签密钥）

        返回:
            tuple: (timestamp, sign) 或 (None, None)
        """
        if not self.secret:
            return None, None

        timestamp = str(round(time.time() * 1000))
        secret_enc = self.secret.encode('utf-8')
        string_to_sign = f'{timestamp}\n{self.secret}'
        string_to_sign_enc = string_to_sign.encode('utf-8')
        hmac_code = hmac.new(secret_enc, string_to_sign_enc, digestmod=hashlib.sha256).digest()
        sign = urllib.parse.quote_plus(base64.b64encode(hmac_code))

        return timestamp, sign

    def send(self, title, message, level='INFO'):
        """
        发送钉钉通知

        参数:
            title: 通知标题
            message: 通知内容
            level: 通知级别

        返回:
            bool: 发送是否成功
        """
        if not self.enabled:
            logger.debug("钉钉通知器未启用")
            return False

        if not self.webhook_url:
            logger.error("钉钉Webhook地址未配置")
            return False

        try:
            # 构建请求URL（如果有加签）
            url = self.webhook_url
            timestamp, sign = self._generate_sign()
            if timestamp and sign:
                url = f"{self.webhook_url}&timestamp={timestamp}&sign={sign}"

            # 添加级别标识
            level_prefix = {
                'INFO': '📊 [信息]',
                'WARNING': '⚠️ [警告]',
                'ERROR': '❌ [错误]',
                'CRITICAL': '🚨 [严重]'
            }
            prefix = level_prefix.get(level, '📊 [信息]')

            # 构建Markdown消息
            markdown_text = f"### {prefix} {title}\n\n"
            markdown_text += f"**时间**: {time.strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            markdown_text += f"**级别**: {level}\n\n"
            markdown_text += f"**详情**:\n\n{message}"

            # 构建请求体
            payload = {
                "msgtype": "markdown",
                "markdown": {
                    "title": title,
                    "text": markdown_text
                }
            }

            # 发送请求
            headers = {'Content-Type': 'application/json'}
            response = requests.post(url, json=payload, headers=headers, timeout=10)

            if response.status_code == 200:
                result = response.json()
                if result.get('errcode') == 0:
                    logger.info(f"钉钉通知发送成功: {title}")
                    return True
                else:
                    logger.error(f"钉钉API返回错误: {result}")
                    return False
            else:
                logger.error(f"钉钉请求失败: {response.status_code}")
                return False

        except requests.exceptions.Timeout:
            logger.error("钉钉请求超时")
            return False
        except Exception as e:
            logger.error(f"钉钉通知发送失败: {e}")
            return False

    def send_text(self, content, at_mobiles=None, at_all=False):
        """
        发送纯文本消息

        参数:
            content: 消息内容
            at_mobiles: 需要@的手机号列表
            at_all: 是否@所有人

        返回:
            bool: 发送是否成功
        """
        if not self.enabled or not self.webhook_url:
            return False

        try:
            url = self.webhook_url
            timestamp, sign = self._generate_sign()
            if timestamp and sign:
                url = f"{self.webhook_url}&timestamp={timestamp}&sign={sign}"

            payload = {
                "msgtype": "text",
                "text": {
                    "content": content
                },
                "at": {
                    "atMobiles": at_mobiles or [],
                    "isAtAll": at_all
                }
            }

            headers = {'Content-Type': 'application/json'}
            response = requests.post(url, json=payload, headers=headers, timeout=10)

            if response.status_code == 200 and response.json().get('errcode') == 0:
                logger.info("钉钉文本消息发送成功")
                return True
            return False

        except Exception as e:
            logger.error(f"钉钉文本消息发送失败: {e}")
            return False

    def send_action_card(self, title, text, btn_title, btn_url):
        """
        发送ActionCard消息（带按钮）

        参数:
            title: 标题
            text: 内容（Markdown格式）
            btn_title: 按钮文字
            btn_url: 按钮链接

        返回:
            bool: 发送是否成功
        """
        if not self.enabled or not self.webhook_url:
            return False

        try:
            url = self.webhook_url
            timestamp, sign = self._generate_sign()
            if timestamp and sign:
                url = f"{self.webhook_url}&timestamp={timestamp}&sign={sign}"

            payload = {
                "msgtype": "actionCard",
                "actionCard": {
                    "title": title,
                    "text": text,
                    "singleTitle": btn_title,
                    "singleURL": btn_url
                }
            }

            headers = {'Content-Type': 'application/json'}
            response = requests.post(url, json=payload, headers=headers, timeout=10)

            if response.status_code == 200 and response.json().get('errcode') == 0:
                logger.info("钉钉ActionCard消息发送成功")
                return True
            return False

        except Exception as e:
            logger.error(f"钉钉ActionCard消息发送失败: {e}")
            return False


# ==================== 测试代码 ====================
if __name__ == '__main__':
    print("=" * 60)
    print("钉钉通知模块测试")
    print("=" * 60)

    # 从环境变量读取配置
    import os
    webhook_url = os.getenv('DINGTALK_WEBHOOK', '')
    secret = os.getenv('DINGTALK_SECRET', '')

    if webhook_url:
        notifier = DingTalkNotifier(webhook_url=webhook_url, secret=secret)
        success = notifier.send(
            title="量化交易系统测试",
            message="这是一条测试消息\n\n- 系统运行正常\n- 策略执行中",
            level='INFO'
        )
        print(f"发送结果: {'成功' if success else '失败'}")
    else:
        print("请设置环境变量 DINGTALK_WEBHOOK")
        print("\n获取方式:")
        print("1. 在钉钉群中添加自定义机器人")
        print("2. 复制Webhook地址")
        print("3. 如果开启了加签，还需设置 DINGTALK_SECRET")
