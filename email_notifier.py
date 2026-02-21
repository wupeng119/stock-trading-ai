"""
量化交易系统 - 邮件通知器
支持QQ邮箱、163邮箱、Gmail等SMTP服务
"""

import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import Header
from datetime import datetime
from notifier import Notifier
import config

# 配置日志
logger = logging.getLogger(__name__)


class EmailNotifier(Notifier):
    """邮件通知器"""

    def __init__(self, smtp_server=None, smtp_port=None, sender=None,
                 password=None, receiver=None, enabled=True):
        """
        初始化邮件通知器

        参数:
            smtp_server: SMTP服务器地址
            smtp_port: SMTP服务器端口
            sender: 发件人邮箱
            password: 发件人邮箱密码（或授权码）
            receiver: 收件人邮箱
            enabled: 是否启用
        """
        super().__init__(enabled)

        self.smtp_server = smtp_server or getattr(config, 'EMAIL_SMTP_SERVER', '')
        self.smtp_port = smtp_port or getattr(config, 'EMAIL_SMTP_PORT', 465)
        self.sender = sender or getattr(config, 'EMAIL_SENDER', '')
        self.password = password or getattr(config, 'EMAIL_PASSWORD', '')
        self.receiver = receiver or getattr(config, 'EMAIL_RECEIVER', '')

        # 检查配置
        if not all([self.smtp_server, self.sender, self.password, self.receiver]):
            logger.warning('邮件通知器配置不完整，将禁用')
            self.enabled = False

    def send(self, title, message, level='INFO'):
        """
        发送邮件通知

        参数:
            title: 邮件标题
            message: 邮件内容
            level: 通知级别

        返回:
            bool: 发送是否成功
        """
        if not self.enabled:
            logger.debug('邮件通知器未启用')
            return False

        try:
            # 创建邮件对象
            msg = MIMEMultipart('alternative')
            msg['From'] = Header(f'量化交易系统 <{self.sender}>', 'utf-8')
            msg['To'] = Header(self.receiver, 'utf-8')
            msg['Subject'] = Header(f'[{level}] {title}', 'utf-8')
            msg['Date'] = datetime.now().strftime('%a, %d %b %Y %H:%M:%S %z')

            # 构造HTML内容
            html_content = self._build_html(title, message, level)

            # 添加纯文本和HTML内容
            text_part = MIMEText(message, 'plain', 'utf-8')
            html_part = MIMEText(html_content, 'html', 'utf-8')

            msg.attach(text_part)
            msg.attach(html_part)

            # 连接SMTP服务器并发送
            if self.smtp_port == 465:
                # SSL连接
                server = smtplib.SMTP_SSL(self.smtp_server, self.smtp_port, timeout=10)
            else:
                # TLS连接
                server = smtplib.SMTP(self.smtp_server, self.smtp_port, timeout=10)
                server.starttls()

            server.login(self.sender, self.password)
            server.sendmail(self.sender, [self.receiver], msg.as_string())
            server.quit()

            logger.info(f'邮件通知发送成功: {title}')
            return True

        except smtplib.SMTPAuthenticationError:
            logger.error('邮件通知发送失败: 认证失败，请检查邮箱和密码')
            return False
        except smtplib.SMTPException as e:
            logger.error(f'邮件通知发送失败: {e}')
            return False
        except Exception as e:
            logger.error(f'邮件通知发送异常: {e}')
            return False

    def _build_html(self, title, message, level):
        """
        构造HTML邮件内容

        参数:
            title: 标题
            message: 消息内容
            level: 级别

        返回:
            str: HTML内容
        """
        # 级别颜色映射
        level_colors = {
            'INFO': '#17a2b8',
            'WARNING': '#ffc107',
            'ERROR': '#dc3545',
            'CRITICAL': '#721c24'
        }
        color = level_colors.get(level, '#17a2b8')

        # 将换行符转换为<br>
        message_html = message.replace('\n', '<br>')

        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    line-height: 1.6;
                    color: #333;
                    max-width: 600px;
                    margin: 0 auto;
                    padding: 20px;
                }}
                .header {{
                    background-color: {color};
                    color: white;
                    padding: 20px;
                    border-radius: 5px 5px 0 0;
                }}
                .content {{
                    background-color: #f8f9fa;
                    padding: 20px;
                    border: 1px solid #dee2e6;
                    border-radius: 0 0 5px 5px;
                }}
                .footer {{
                    margin-top: 20px;
                    padding-top: 20px;
                    border-top: 1px solid #dee2e6;
                    font-size: 12px;
                    color: #6c757d;
                    text-align: center;
                }}
            </style>
        </head>
        <body>
            <div class="header">
                <h2 style="margin: 0;">{title}</h2>
                <p style="margin: 5px 0 0 0;">级别: {level}</p>
            </div>
            <div class="content">
                <p>{message_html}</p>
            </div>
            <div class="footer">
                <p>量化交易系统自动通知</p>
                <p>{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
            </div>
        </body>
        </html>
        """
        return html


# ==================== 测试代码 ====================
if __name__ == '__main__':
    print("=" * 60)
    print("邮件通知器测试")
    print("=" * 60)

    # 创建邮件通知器
    notifier = EmailNotifier()

    if notifier.is_enabled():
        print("\n✓ 邮件通知器已启用")
        print(f"SMTP服务器: {notifier.smtp_server}:{notifier.smtp_port}")
        print(f"发件人: {notifier.sender}")
        print(f"收件人: {notifier.receiver}")

        # 测试发送
        print("\n发送测试邮件...")
        success = notifier.send(
            title='量化交易系统测试',
            message='这是一条测试邮件\n\n系统状态: 正常\n时间: 2024-01-01 12:00:00',
            level='INFO'
        )

        if success:
            print("✓ 测试邮件发送成功")
        else:
            print("✗ 测试邮件发送失败")
    else:
        print("\n✗ 邮件通知器未启用")
        print("请在 config.py 中配置邮件参数:")
        print("  - EMAIL_SMTP_SERVER")
        print("  - EMAIL_SMTP_PORT")
        print("  - EMAIL_SENDER")
        print("  - EMAIL_PASSWORD (授权码)")
        print("  - EMAIL_RECEIVER")
