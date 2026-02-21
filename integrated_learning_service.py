"""
整合学习服务 - 24小时不间断运行
功能：
1. 整合外部数据源（A股分时数据、金融数据）
2. 实时学习优化
3. 自动适应市场变化
4. 24小时不间断运行
5. 自动重启和错误恢复
"""

import time
import logging
import json
import threading
from datetime import datetime, timedelta
from pathlib import Path
import pandas as pd
import numpy as np
import traceback
import sys

# 导入现有模块
import config
from continuous_learning_service import ContinuousLearningService
from external_data_loader import ExternalDataLoader
from wechat_notifier import WeChatNotifier

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/integrated_learning.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class IntegratedLearningService:
    """整合学习服务 - 24小时运行"""

    def __init__(self):
        """初始化整合学习服务"""
        self.running = False
        self.start_time = None
        self.error_count = 0
        self.max_errors = 10  # 最大连续错误次数

        # 初始化组件
        self.base_service = ContinuousLearningService()
        self.external_loader = ExternalDataLoader()
        self.wechat = WeChatNotifier()

        # 初始化持仓推送服务
        try:
            from hourly_position_push import HourlyPositionPush
            self.position_push = HourlyPositionPush(interval=3600)  # 每小时
            logger.info("✅ 持仓推送服务初始化成功")
        except Exception as e:
            logger.warning(f"持仓推送服务初始化失败: {e}")
            self.position_push = None

        # 数据更新配置
        self.external_data_interval = 600  # 每10分钟检查外部数据
        self.learning_interval = 3600  # 每小时学习一次
        self.report_interval = 21600  # 每6小时报告一次

        # 统计信息
        self.stats = {
            'start_time': None,
            'total_learning_cycles': 0,
            'total_data_updates': 0,
            'external_data_loads': 0,
            'errors': 0,
            'last_learning': None,
            'last_data_update': None,
            'last_report': None
        }

        logger.info("✅ 整合学习服务初始化完成")

    def start(self):
        """启动服务"""
        if self.running:
            logger.warning("服务已在运行")
            return

        self.running = True
        self.start_time = datetime.now()
        self.stats['start_time'] = self.start_time.strftime('%Y-%m-%d %H:%M:%S')

        logger.info("=" * 60)
        logger.info("🚀 启动整合学习服务 - 24小时不间断运行")
        logger.info("=" * 60)

        # 发送启动通知
        self._send_notification(
            "🚀 整合学习服务启动",
            f"服务已启动，开始24小时不间断学习\n\n"
            f"启动时间: {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"外部数据路径: D:\\BaiduNetdiskDownload\n"
            f"学习间隔: {self.learning_interval}秒\n"
            f"数据更新间隔: {self.external_data_interval}秒"
        )

        # 启动基础学习服务
        try:
            self.base_service.start()
            logger.info("✅ 基础学习服务已启动")
        except Exception as e:
            logger.error(f"启动基础学习服务失败: {e}")

        # 启动外部数据更新线程
        self.external_data_thread = threading.Thread(target=self._external_data_loop, daemon=True)
        self.external_data_thread.start()
        logger.info("✅ 外部数据更新线程已启动")

        # 启动定期报告线程
        self.report_thread = threading.Thread(target=self._report_loop, daemon=True)
        self.report_thread.start()
        logger.info("✅ 定期报告线程已启动")

        # 启动持仓推送服务
        if self.position_push:
            try:
                self.position_push.start()
                logger.info("✅ 持仓推送服务已启动（每小时推送）")
            except Exception as e:
                logger.error(f"启动持仓推送服务失败: {e}")

        logger.info("✅ 所有服务组件已启动，进入24小时运行模式")

    def stop(self):
        """停止服务"""
        if not self.running:
            return

        logger.info("正在停止整合学习服务...")
        self.running = False

        # 停止持仓推送服务
        if self.position_push:
            try:
                self.position_push.stop()
            except Exception as e:
                logger.error(f"停止持仓推送服务失败: {e}")

        # 停止基础服务
        try:
            self.base_service.stop()
        except Exception as e:
            logger.error(f"停止基础服务失败: {e}")

        # 发送停止通知
        runtime = datetime.now() - self.start_time
        self._send_notification(
            "⏹️ 整合学习服务停止",
            f"服务已停止\n\n"
            f"运行时长: {self._format_duration(runtime)}\n"
            f"学习周期: {self.stats['total_learning_cycles']}\n"
            f"数据更新: {self.stats['total_data_updates']}\n"
            f"外部数据加载: {self.stats['external_data_loads']}\n"
            f"错误次数: {self.stats['errors']}"
        )

        logger.info("✅ 整合学习服务已停止")

    def _external_data_loop(self):
        """外部数据更新循环"""
        logger.info("外部数据更新循环已启动")

        while self.running:
            try:
                self._update_external_data()
                self.stats['total_data_updates'] += 1
                self.stats['last_data_update'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                self.error_count = 0  # 重置错误计数

            except Exception as e:
                self.error_count += 1
                self.stats['errors'] += 1
                logger.error(f"外部数据更新失败 ({self.error_count}/{self.max_errors}): {e}")
                logger.error(traceback.format_exc())

                if self.error_count >= self.max_errors:
                    logger.critical("连续错误次数过多，发送告警")
                    self._send_notification(
                        "⚠️ 服务告警",
                        f"外部数据更新连续失败 {self.error_count} 次\n\n"
                        f"最后错误: {str(e)}\n"
                        f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
                    )
                    self.error_count = 0  # 重置计数

            # 等待下次更新
            time.sleep(self.external_data_interval)

    def _update_external_data(self):
        """更新外部数据"""
        logger.info("开始更新外部数据...")

        try:
            # 1. 加载最新股票指标
            indicators = self.external_loader.load_stock_indicators()
            if indicators is not None:
                logger.info(f"✅ 加载股票指标: {len(indicators)} 条")
                self.stats['external_data_loads'] += 1

                # 将数据保存到系统数据目录
                output_path = Path(config.DATA_DIR) / 'external' / 'stock_indicators.csv'
                output_path.parent.mkdir(parents=True, exist_ok=True)
                indicators.to_csv(output_path, index=False, encoding='utf-8-sig')
                logger.info(f"保存到: {output_path}")

            # 2. 加载大盘数据
            market_data = self.external_loader.load_market_data()
            if market_data is not None:
                logger.info(f"✅ 加载大盘数据: {len(market_data)} 条")
                self.stats['external_data_loads'] += 1

                output_path = Path(config.DATA_DIR) / 'external' / 'market_data.csv'
                market_data.to_csv(output_path, index=False, encoding='utf-8-sig')
                logger.info(f"保存到: {output_path}")

            # 3. 获取数据摘要
            summary = self.external_loader.get_latest_data_summary()
            logger.info(f"数据摘要: {summary}")

            logger.info("✅ 外部数据更新完成")

        except Exception as e:
            logger.error(f"更新外部数据失败: {e}")
            raise

    def _report_loop(self):
        """定期报告循环"""
        logger.info("定期报告循环已启动")

        while self.running:
            try:
                time.sleep(self.report_interval)

                if self.running:
                    self._send_progress_report()
                    self.stats['last_report'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

            except Exception as e:
                logger.error(f"发送报告失败: {e}")

    def _send_progress_report(self):
        """发送进度报告"""
        runtime = datetime.now() - self.start_time

        report = f"""
## 📊 整合学习进度报告

**运行时长**: {self._format_duration(runtime)}

**学习统计**:
- 学习周期: {self.stats['total_learning_cycles']}
- 数据更新: {self.stats['total_data_updates']}
- 外部数据加载: {self.stats['external_data_loads']}
- 错误次数: {self.stats['errors']}

**最后更新**:
- 学习: {self.stats['last_learning'] or '未开始'}
- 数据: {self.stats['last_data_update'] or '未开始'}
- 报告: {self.stats['last_report'] or '首次'}

**系统状态**: ✅ 正常运行
"""

        self._send_notification("📊 学习进度报告", report)

    def _send_notification(self, title, message):
        """发送通知"""
        try:
            self.wechat.send(title, message, level='INFO')
        except Exception as e:
            logger.error(f"发送通知失败: {e}")

    def _format_duration(self, duration):
        """格式化时长"""
        total_seconds = int(duration.total_seconds())
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        return f"{hours}小时{minutes}分钟"

    def get_status(self):
        """获取服务状态"""
        if not self.running:
            return {"status": "stopped"}

        runtime = datetime.now() - self.start_time

        return {
            "status": "running",
            "runtime": self._format_duration(runtime),
            "stats": self.stats,
            "error_count": self.error_count
        }


# 全局服务实例
_service = None


def get_service():
    """获取服务实例"""
    global _service
    if _service is None:
        _service = IntegratedLearningService()
    return _service


if __name__ == '__main__':
    # 启动服务
    service = get_service()

    try:
        service.start()

        logger.info("=" * 60)
        logger.info("整合学习服务正在运行 - 24小时不间断")
        logger.info("按 Ctrl+C 停止服务")
        logger.info("=" * 60)

        # 保持运行
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        logger.info("\n收到停止信号...")
        service.stop()
        logger.info("服务已停止")
    except Exception as e:
        logger.critical(f"服务异常退出: {e}")
        logger.critical(traceback.format_exc())
        service.stop()
        sys.exit(1)
