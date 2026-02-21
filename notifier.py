"""
量化交易系统 - 通知系统基类
支持多种通知渠道：微信、邮件等
"""

import logging
from abc import ABC, abstractmethod
from datetime import datetime

# 配置日志
logger = logging.getLogger(__name__)


class NotificationLevel:
    """通知级别常量"""
    INFO = 'INFO'           # 信息
    WARNING = 'WARNING'     # 警告
    ERROR = 'ERROR'         # 错误
    CRITICAL = 'CRITICAL'   # 严重


class Notifier(ABC):
    """通知系统基类"""

    def __init__(self, enabled=True):
        """
        初始化通知器

        参数:
            enabled: 是否启用通知
        """
        self.enabled = enabled
        self.name = self.__class__.__name__
        logger.info(f"初始化通知器: {self.name}, 启用状态: {self.enabled}")

    @abstractmethod
    def send(self, title, message, level='INFO'):
        """
        发送通知（抽象方法，子类必须实现）

        参数:
            title: 通知标题
            message: 通知内容
            level: 通知级别 ('INFO', 'WARNING', 'ERROR', 'CRITICAL')

        返回:
            bool: 发送是否成功
        """
        pass

    def is_enabled(self):
        """检查通知器是否启用"""
        return self.enabled

    def enable(self):
        """启用通知器"""
        self.enabled = True
        logger.info(f'{self.__class__.__name__} 已启用')

    def disable(self):
        """禁用通知器"""
        self.enabled = False
        logger.info(f'{self.__class__.__name__} 已禁用')

    def format_message(self, title, message, level='INFO'):
        """
        格式化通知消息

        参数:
            title: 标题
            message: 内容
            level: 级别

        返回:
            str: 格式化后的消息
        """
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        # 根据级别添加标识
        level_prefix = {
            'INFO': '[信息]',
            'WARNING': '[警告]',
            'ERROR': '[错误]',
            'CRITICAL': '[严重]'
        }
        prefix = level_prefix.get(level, '[信息]')

        formatted = f"{prefix} {title}\n\n"
        formatted += f"时间: {timestamp}\n"
        formatted += f"级别: {level}\n\n"
        formatted += f"详情:\n{message}"

        return formatted


class NotificationManager:
    """通知管理器 - 管理多个通知渠道"""

    def __init__(self):
        """初始化通知管理器"""
        self.notifiers = []

    def add_notifier(self, notifier):
        """
        添加通知器

        参数:
            notifier: Notifier实例
        """
        if isinstance(notifier, Notifier):
            self.notifiers.append(notifier)
            logger.info(f'添加通知器: {notifier.__class__.__name__}')
        else:
            logger.error(f'无效的通知器类型: {type(notifier)}')

    def send(self, title, message, level='INFO'):
        """
        通过所有启用的通知器发送通知

        参数:
            title: 通知标题
            message: 通知内容
            level: 通知级别

        返回:
            dict: 各通知器的发送结果
        """
        results = {}

        for notifier in self.notifiers:
            if notifier.is_enabled():
                try:
                    success = notifier.send(title, message, level)
                    results[notifier.__class__.__name__] = success
                except Exception as e:
                    logger.error(f'{notifier.__class__.__name__} 发送失败: {e}')
                    results[notifier.__class__.__name__] = False
            else:
                logger.debug(f'{notifier.__class__.__name__} 未启用，跳过')

        return results


# ==================== 测试代码 ====================
if __name__ == '__main__':
    print("=" * 60)
    print("通知系统基类测试")
    print("=" * 60)

    # 创建通知管理器
    manager = NotificationManager()
    print("\n✓ 通知管理器创建成功")

    print("\n通知系统基类加载完成")
    print("请使用 wechat_notifier.py 和 email_notifier.py 实现具体通知功能")
