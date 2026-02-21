#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
每日选股服务 - 后台运行版本

功能:
1. 作为后台服务持续运行
2. 每天15:30自动执行选股分析
3. 自动推送结果到微信
4. 支持手动触发和状态查询

使用方法:
    python daily_service.py start    # 启动服务
    python daily_service.py stop     # 停止服务
    python daily_service.py status   # 查看状态
    python daily_service.py run      # 立即执行一次
"""

import sys
import os
import time
import schedule
import logging
from datetime import datetime
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

import config
from stock_selector import StockSelector
from wechat_notifier import WeChatNotifier

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/daily_service.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class DailyStockService:
    """每日选股服务"""

    def __init__(self):
        self.selector = StockSelector()
        self.notifier = WeChatNotifier()
        self.is_running = False
        self.pid_file = Path('daily_service.pid')

    def run_selection(self):
        """执行选股分析"""
        try:
            logger.info("=" * 60)
            logger.info("开始执行每日选股分析...")
            logger.info(f"执行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

            # 执行选股
            results = self.selector.select_stocks(
                pool_size=50,
                top_n=10
            )

            if not results:
                logger.warning("未找到符合条件的股票")
                return

            # 生成报告
            report_path = self.selector.generate_report(results)
            logger.info(f"选股报告已生成: {report_path}")

            # 推送通知
            self._send_notification(results)

            logger.info("每日选股分析完成！")
            logger.info("=" * 60)

        except Exception as e:
            logger.error(f"选股分析失败: {e}", exc_info=True)
            # 发送错误通知
            self.notifier.send(
                "选股分析失败",
                f"执行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
                f"错误信息: {str(e)}",
                level='ERROR'
            )

    def _send_notification(self, results):
        """发送微信通知"""
        try:
            # 构建消息
            message = f"## 📊 今日选股推荐 ({datetime.now().strftime('%Y-%m-%d')})\n\n"
            message += f"**分析股票数**: {len(results['all_stocks'])}只\n"
            message += f"**符合条件**: {len(results['qualified_stocks'])}只\n\n"

            message += "### 🏆 Top 3 推荐\n\n"
            for i, stock in enumerate(results['top_stocks'][:3], 1):
                message += f"**{i}. {stock['name']} ({stock['code']})**\n"
                message += f"- 综合得分: {stock['total_score']}分\n"
                message += f"- 当前价格: ¥{stock['close']:.2f}\n"

                # 显示信号
                signals = []
                if stock.get('ma_golden_cross'):
                    signals.append('均线金叉')
                if stock.get('macd_golden_cross'):
                    signals.append('MACD金叉')
                if stock.get('rsi_oversold'):
                    signals.append('RSI超卖')
                if stock.get('boll_lower_touch'):
                    signals.append('触及布林下轨')

                if signals:
                    message += f"- 买入信号: {', '.join(signals)}\n"
                message += "\n"

            message += f"\n📄 详细报告: reports/stock_selection_{datetime.now().strftime('%Y%m%d')}.md"

            # 发送通知
            self.notifier.send(
                f"每日选股推荐 - {datetime.now().strftime('%m月%d日')}",
                message,
                level='INFO'
            )

            logger.info("✓ 选股结果已推送到微信")

        except Exception as e:
            logger.error(f"发送通知失败: {e}")

    def start(self):
        """启动服务"""
        # 检查是否已在运行
        if self.pid_file.exists():
            logger.warning("服务可能已在运行，请先检查状态")
            return

        # 写入PID文件
        with open(self.pid_file, 'w') as f:
            f.write(str(os.getpid()))

        logger.info("=" * 60)
        logger.info("每日选股服务启动")
        logger.info(f"PID: {os.getpid()}")
        logger.info(f"计划执行时间: 每天 15:30")
        logger.info("=" * 60)

        # 设置定时任务
        schedule.every().day.at("15:30").do(self.run_selection)

        # 显示下次执行时间
        next_run = schedule.next_run()
        if next_run:
            logger.info(f"下次执行时间: {next_run.strftime('%Y-%m-%d %H:%M:%S')}")

        self.is_running = True

        try:
            while self.is_running:
                schedule.run_pending()
                time.sleep(60)  # 每分钟检查一次

        except KeyboardInterrupt:
            logger.info("收到停止信号，正在关闭服务...")
        finally:
            self.stop()

    def stop(self):
        """停止服务"""
        self.is_running = False
        if self.pid_file.exists():
            self.pid_file.unlink()
        logger.info("服务已停止")

    def status(self):
        """查看服务状态"""
        if self.pid_file.exists():
            with open(self.pid_file, 'r') as f:
                pid = f.read().strip()
            print(f"✓ 服务正在运行 (PID: {pid})")

            # 显示下次执行时间
            next_run = schedule.next_run()
            if next_run:
                print(f"下次执行时间: {next_run.strftime('%Y-%m-%d %H:%M:%S')}")
        else:
            print("✗ 服务未运行")


def main():
    """主函数"""
    service = DailyStockService()

    if len(sys.argv) < 2:
        print("使用方法:")
        print("  python daily_service.py start    # 启动服务")
        print("  python daily_service.py stop     # 停止服务")
        print("  python daily_service.py status   # 查看状态")
        print("  python daily_service.py run      # 立即执行一次")
        return

    command = sys.argv[1].lower()

    if command == 'start':
        service.start()
    elif command == 'stop':
        service.stop()
    elif command == 'status':
        service.status()
    elif command == 'run':
        service.run_selection()
    else:
        print(f"未知命令: {command}")


if __name__ == '__main__':
    main()
