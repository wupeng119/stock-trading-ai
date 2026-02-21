"""
持续学习调度器
自动定期执行模型训练和优化

功能：
1. 定时训练：每天/每周自动训练模型
2. 性能监控：跟踪模型性能变化
3. 自动优化：根据性能自动调整参数
4. 报告生成：生成训练报告和性能分析
"""

import schedule
import time
import logging
from datetime import datetime, timedelta
import pandas as pd
from pathlib import Path

from ml_continuous_learning import ContinuousLearningSystem
import config

logger = logging.getLogger(__name__)


class ContinuousLearningScheduler:
    """持续学习调度器"""

    def __init__(self, data_root_path, schedule_config=None):
        """
        初始化调度器

        参数:
            data_root_path: A股分时数据根目录
            schedule_config: 调度配置
        """
        self.system = ContinuousLearningSystem(data_root_path)
        self.schedule_config = schedule_config or {
            'daily_training': True,      # 每天训练
            'daily_time': '18:00',       # 每天18:00训练
            'weekly_full_training': True, # 每周完整训练
            'weekly_day': 'sunday',      # 每周日
            'weekly_time': '20:00',      # 20:00
            'timeframes': ['15分钟', '30分钟', '60分钟'],  # 使用的时间周期
            'lookback_years': 2,         # 回看年数
        }

        self.training_history = []
        self.report_dir = Path(config.REPORTS_DIR) / 'ml_training'
        self.report_dir.mkdir(exist_ok=True)

        logger.info("持续学习调度器初始化完成")

    def daily_training_job(self):
        """每日训练任务：增量学习"""
        logger.info("=" * 60)
        logger.info(f"开始每日训练任务: {datetime.now()}")
        logger.info("=" * 60)

        try:
            # 使用最近的数据进行增量学习
            current_year = datetime.now().year
            years = [current_year - 1, current_year]

            results_all = {}

            for timeframe in self.schedule_config['timeframes']:
                logger.info(f"\n训练时间周期: {timeframe}")

                results = self.system.incremental_learning(
                    timeframe=timeframe,
                    years=years,
                    symbols=None
                )

                results_all[timeframe] = results

            # 记录训练历史
            self.training_history.append({
                'timestamp': datetime.now(),
                'type': 'daily_incremental',
                'results': results_all
            })

            # 生成报告
            self.generate_training_report(results_all, 'daily')

            logger.info("每日训练任务完成")

        except Exception as e:
            logger.error(f"每日训练任务失败: {e}", exc_info=True)

    def weekly_full_training_job(self):
        """每周完整训练任务：从头训练"""
        logger.info("=" * 60)
        logger.info(f"开始每周完整训练任务: {datetime.now()}")
        logger.info("=" * 60)

        try:
            # 使用更长的历史数据进行完整训练
            current_year = datetime.now().year
            years = list(range(current_year - self.schedule_config['lookback_years'], current_year + 1))

            results_all = {}

            for timeframe in self.schedule_config['timeframes']:
                logger.info(f"\n训练时间周期: {timeframe}")

                results = self.system.train_from_scratch(
                    timeframe=timeframe,
                    years=years,
                    symbols=None
                )

                results_all[timeframe] = results

            # 记录训练历史
            self.training_history.append({
                'timestamp': datetime.now(),
                'type': 'weekly_full',
                'results': results_all
            })

            # 生成报告
            self.generate_training_report(results_all, 'weekly')

            logger.info("每周完整训练任务完成")

        except Exception as e:
            logger.error(f"每周完整训练任务失败: {e}", exc_info=True)

    def generate_training_report(self, results, report_type):
        """
        生成训练报告

        参数:
            results: 训练结果
            report_type: 报告类型 ('daily' 或 'weekly')
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = self.report_dir / f"training_report_{report_type}_{timestamp}.md"

        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(f"# 机器学习训练报告 - {report_type.upper()}\n\n")
            f.write(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")

            f.write("## 训练结果\n\n")

            for timeframe, models_results in results.items():
                f.write(f"### {timeframe}\n\n")

                if not models_results:
                    f.write("*训练失败或无结果*\n\n")
                    continue

                # 创建表格
                f.write("| 模型 | 准确率 | 精确率 | 召回率 | F1分数 |\n")
                f.write("|------|--------|--------|--------|--------|\n")

                for model_name, metrics in models_results.items():
                    f.write(f"| {model_name} | "
                          f"{metrics['accuracy']:.4f} | "
                          f"{metrics['precision']:.4f} | "
                          f"{metrics['recall']:.4f} | "
                          f"{metrics['f1']:.4f} |\n")

                f.write("\n")

                # 找出最佳模型
                best_model = max(models_results.items(), key=lambda x: x[1]['f1'])
                f.write(f"**最佳模型**: {best_model[0]} (F1: {best_model[1]['f1']:.4f})\n\n")

            # 历史性能趋势
            if len(self.training_history) > 1:
                f.write("## 性能趋势\n\n")
                f.write("*最近5次训练的F1分数变化*\n\n")

                recent_history = self.training_history[-5:]
                for record in recent_history:
                    f.write(f"- {record['timestamp'].strftime('%Y-%m-%d %H:%M')}: ")
                    f.write(f"{record['type']}\n")

            f.write("\n---\n\n")
            f.write("*报告由持续学习系统自动生成*\n")

        logger.info(f"训练报告已生成: {report_file}")

    def setup_schedule(self):
        """设置调度任务"""
        logger.info("设置调度任务...")

        # 每日训练
        if self.schedule_config['daily_training']:
            schedule.every().day.at(self.schedule_config['daily_time']).do(self.daily_training_job)
            logger.info(f"  每日训练: {self.schedule_config['daily_time']}")

        # 每周完整训练
        if self.schedule_config['weekly_full_training']:
            day = self.schedule_config['weekly_day']
            time_str = self.schedule_config['weekly_time']

            if day == 'monday':
                schedule.every().monday.at(time_str).do(self.weekly_full_training_job)
            elif day == 'tuesday':
                schedule.every().tuesday.at(time_str).do(self.weekly_full_training_job)
            elif day == 'wednesday':
                schedule.every().wednesday.at(time_str).do(self.weekly_full_training_job)
            elif day == 'thursday':
                schedule.every().thursday.at(time_str).do(self.weekly_full_training_job)
            elif day == 'friday':
                schedule.every().friday.at(time_str).do(self.weekly_full_training_job)
            elif day == 'saturday':
                schedule.every().saturday.at(time_str).do(self.weekly_full_training_job)
            elif day == 'sunday':
                schedule.every().sunday.at(time_str).do(self.weekly_full_training_job)

            logger.info(f"  每周完整训练: 每{day} {time_str}")

        logger.info("调度任务设置完成")

    def run(self):
        """运行调度器"""
        logger.info("=" * 60)
        logger.info("持续学习调度器启动")
        logger.info("=" * 60)

        self.setup_schedule()

        logger.info("\n调度器正在运行...")
        logger.info("按 Ctrl+C 停止\n")

        try:
            while True:
                schedule.run_pending()
                time.sleep(60)  # 每分钟检查一次

        except KeyboardInterrupt:
            logger.info("\n\n调度器已停止")

    def run_once(self, training_type='daily'):
        """
        立即执行一次训练（用于测试）

        参数:
            training_type: 'daily' 或 'weekly'
        """
        if training_type == 'daily':
            self.daily_training_job()
        elif training_type == 'weekly':
            self.weekly_full_training_job()
        else:
            logger.error(f"未知的训练类型: {training_type}")


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description='持续学习调度器')
    parser.add_argument('--data-path', type=str,
                       default=r"D:\BaiduNetdiskDownload\A股分时数据\A股_分时数据_沪深",
                       help='A股分时数据根目录')
    parser.add_argument('--mode', type=str, default='schedule',
                       choices=['schedule', 'once-daily', 'once-weekly'],
                       help='运行模式')

    args = parser.parse_args()

    # 创建调度器
    scheduler = ContinuousLearningScheduler(args.data_path)

    if args.mode == 'schedule':
        # 持续运行
        scheduler.run()
    elif args.mode == 'once-daily':
        # 执行一次每日训练
        scheduler.run_once('daily')
    elif args.mode == 'once-weekly':
        # 执行一次每周训练
        scheduler.run_once('weekly')


if __name__ == '__main__':
    main()
