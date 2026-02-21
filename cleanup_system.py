"""
系统清理脚本 - 删除无用的代码、文档、缓存和模拟数据
在稳定、可靠、安全的前提下清理系统
"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import os
import shutil
from pathlib import Path
import logging
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class SystemCleaner:
    """系统清理器"""

    def __init__(self, dry_run=True):
        """
        初始化

        Args:
            dry_run: 是否为模拟运行（不实际删除）
        """
        self.dry_run = dry_run
        self.base_dir = Path('.')
        self.deleted_files = []
        self.deleted_size = 0
        self.backup_dir = Path('cleanup_backup') / datetime.now().strftime('%Y%m%d_%H%M%S')

    def delete_file(self, file_path, reason=""):
        """删除文件"""
        try:
            file_path = Path(file_path)
            if not file_path.exists():
                return

            size = file_path.stat().st_size

            if self.dry_run:
                logger.info(f"[模拟] 删除: {file_path} ({size/1024:.1f}KB) - {reason}")
            else:
                # 备份重要文件
                if file_path.suffix in ['.py', '.bat']:
                    backup_path = self.backup_dir / file_path.name
                    self.backup_dir.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(file_path, backup_path)
                    logger.info(f"  已备份到: {backup_path}")

                file_path.unlink()
                logger.info(f"✓ 删除: {file_path} ({size/1024:.1f}KB) - {reason}")

            self.deleted_files.append(str(file_path))
            self.deleted_size += size

        except Exception as e:
            logger.error(f"删除失败 {file_path}: {e}")

    def delete_directory(self, dir_path, reason=""):
        """删除目录"""
        try:
            dir_path = Path(dir_path)
            if not dir_path.exists():
                return

            # 计算目录大小
            size = sum(f.stat().st_size for f in dir_path.rglob('*') if f.is_file())

            if self.dry_run:
                logger.info(f"[模拟] 删除目录: {dir_path} ({size/1024/1024:.1f}MB) - {reason}")
            else:
                shutil.rmtree(dir_path)
                logger.info(f"✓ 删除目录: {dir_path} ({size/1024/1024:.1f}MB) - {reason}")

            self.deleted_size += size

        except Exception as e:
            logger.error(f"删除目录失败 {dir_path}: {e}")

    def clean_test_files(self):
        """清理测试文件"""
        logger.info("=" * 80)
        logger.info("清理测试文件")
        logger.info("=" * 80)

        test_files = [
            # 基础测试文件
            'test_system.py', 'test_async.py', 'test_tushare.py', 'test_ml_system.py',
            'test_integration.py', 'test_integration_simple.py',
            'test_local_data_models.py', 'test_network_enhancements.py',
            'test_wechat_notification.py', 'test_scheduled_notification.py',
            'comprehensive_test.py', 'simple_test.py',

            # 每日测试文件
            'test_day1.py', 'test_day2.py', 'test_day3.py', 'test_day4.py',
            'test_day5_6.py', 'test_day7.py', 'test_day8.py',

            # 功能测试文件
            'test_backtest.py', 'test_data_fetcher.py', 'test_dl_fix.py',
            'test_email.py', 'test_enhanced_learning.py', 'test_fast_loader.py',
            'test_financial_data.py', 'test_integrated_system.py',
            'test_learning_service.py', 'test_ml_learning.py',
            'test_monitor.py', 'test_notifier.py', 'test_realtime.py',
            'test_selector.py', 'test_stock_recommendation.py',
            'test_strategy.py', 'test_trading_service.py',

            # 其他测试文件
            'test_*.py',  # 通配符匹配所有test_开头的文件
        ]

        for pattern in test_files:
            if '*' in pattern:
                for file in self.base_dir.glob(pattern):
                    self.delete_file(file, "测试文件")
            else:
                self.delete_file(self.base_dir / pattern, "测试文件")

    def clean_verification_scripts(self):
        """清理验证脚本"""
        logger.info("=" * 80)
        logger.info("清理验证和检查脚本")
        logger.info("=" * 80)

        verify_files = [
            # 验证脚本
            'verify_parameters.py', 'verify_dynamic_stop_loss.py', 'verify_sz300502.py',
            'validate_optimization.py', 'validate_stocks.py', 'verify_security.py',
            'run_verification_backtest.py', 'run_comparison_test.py',
            'quick_verification.py', 'compare_verifications.py',

            # 检查脚本
            'check_learning_fix.py', 'check_local_data_usage.py', 'check_money_flow.py',
            'check_positions.py', 'check_service_status.py', 'check_system_status.py',
            'check_training.py',
        ]

        for file in verify_files:
            self.delete_file(self.base_dir / file, "验证/检查脚本")

    def clean_temporary_code(self):
        """清理临时生成的代码"""
        logger.info("=" * 80)
        logger.info("清理临时生成的代码")
        logger.info("=" * 80)

        # 删除deepseek生成的临时代码
        for file in self.base_dir.glob('src/deepseek_python_*.py'):
            self.delete_file(file, "AI生成的临时代码")

        # 删除其他临时文件
        temp_files = [
            'force_restart_learning.py',
            'restart_learning.bat',
            'run_steps_2_3.py',
            'search_stock.py',
        ]

        for file in temp_files:
            self.delete_file(self.base_dir / file, "临时脚本")

    def clean_obsolete_bat_files(self):
        """清理过时的BAT文件"""
        logger.info("=" * 80)
        logger.info("清理过时的BAT文件")
        logger.info("=" * 80)

        obsolete_bats = [
            'start_system_with_dl.bat',  # 重复功能
            'start_automated_system_daemon.bat',  # 重复功能
        ]

        for file in obsolete_bats:
            self.delete_file(self.base_dir / file, "过时的BAT脚本")

    def clean_old_logs(self, keep_days=7):
        """清理旧日志文件"""
        logger.info("=" * 80)
        logger.info(f"清理{keep_days}天前的日志文件")
        logger.info("=" * 80)

        logs_dir = self.base_dir / 'logs'
        if not logs_dir.exists():
            return

        cutoff_time = datetime.now().timestamp() - (keep_days * 24 * 3600)

        for log_file in logs_dir.glob('*.log'):
            if log_file.stat().st_mtime < cutoff_time:
                self.delete_file(log_file, f"超过{keep_days}天的旧日志")

        # 清理备份日志
        for log_file in logs_dir.glob('*_backup_*.log'):
            self.delete_file(log_file, "备份日志")

    def clean_realtime_data_snapshots(self, keep_count=20):
        """清理实时数据快照"""
        logger.info("=" * 80)
        logger.info(f"清理实时数据快照（保留最新{keep_count}个）")
        logger.info("=" * 80)

        realtime_dir = self.base_dir / 'data' / 'realtime_data'
        if not realtime_dir.exists():
            return

        # 获取所有JSON文件并按时间排序
        json_files = sorted(realtime_dir.glob('*.json'), key=lambda x: x.stat().st_mtime, reverse=True)

        # 删除旧文件
        for file in json_files[keep_count:]:
            self.delete_file(file, "旧的实时数据快照")

    def clean_cache_files(self):
        """清理缓存文件"""
        logger.info("=" * 80)
        logger.info("清理缓存文件")
        logger.info("=" * 80)

        cache_files = [
            'data/cache/selection_progress.json',
            'data/cache/selection_results.json',
            'data/intraday_cache/15分钟_2023.pkl',
            'data/intraday_cache/60分钟_2023_2024.pkl',
        ]

        for file in cache_files:
            self.delete_file(self.base_dir / file, "缓存文件")

    def clean_obsolete_docs(self):
        """清理过时的文档"""
        logger.info("=" * 80)
        logger.info("清理过时的文档")
        logger.info("=" * 80)

        # 开发日志
        for i in range(1, 13):
            self.delete_file(self.base_dir / f'DAY{i}_COMPLETION_REPORT.md', "开发日志")

        # 阶段报告
        obsolete_docs = [
            'STAGE1_REPORT.md', 'STAGE2_PROGRESS_SUMMARY.md',
            'TRAINING_IN_PROGRESS.md', 'TRAINING_PROGRESS_LIVE.md',
            'OPTIMIZATION_HISTORY.md', 'OPTIMIZATION_PROGRESS.md',
            'LEARNING_STATUS_REPORT.md', 'BAT_CLEANUP_REPORT.md',
            'REAL_STOCK_RECOMMENDATION_REPORT.md',
            'DEEP_LEARNING_FIX_SUCCESS_REPORT.md',
        ]

        for doc in obsolete_docs:
            self.delete_file(self.base_dir / doc, "过时的报告文档")

    def clean_duplicate_models(self):
        """清理重复的模型文件"""
        logger.info("=" * 80)
        logger.info("清理重复的模型文件")
        logger.info("=" * 80)

        # 保留最新的模型，删除旧版本
        model_dirs = [
            'data/ml_models_31features',  # 旧版本31特征模型
            'data/ml_models_final',  # 旧版本最终模型
            'data/ml_models_optimized',  # 旧版本优化模型
        ]

        for dir_path in model_dirs:
            full_path = self.base_dir / dir_path
            if full_path.exists():
                self.delete_directory(full_path, "旧版本模型目录")

    def generate_report(self):
        """生成清理报告"""
        logger.info("=" * 80)
        logger.info("清理报告")
        logger.info("=" * 80)
        logger.info(f"删除文件数: {len(self.deleted_files)}")
        logger.info(f"释放空间: {self.deleted_size / 1024 / 1024:.2f} MB")

        if self.dry_run:
            logger.info("")
            logger.info("⚠️ 这是模拟运行，没有实际删除文件")
            logger.info("如需实际删除，请运行: python cleanup_system.py --execute")
        else:
            logger.info("")
            logger.info("✓ 清理完成！")
            if self.backup_dir.exists():
                logger.info(f"✓ 重要文件已备份到: {self.backup_dir}")

    def run(self):
        """执行清理"""
        logger.info("=" * 80)
        logger.info("系统清理工具")
        logger.info("=" * 80)
        logger.info(f"模式: {'模拟运行' if self.dry_run else '实际删除'}")
        logger.info("")

        # 执行各项清理
        self.clean_test_files()
        self.clean_verification_scripts()
        self.clean_temporary_code()
        self.clean_obsolete_bat_files()
        self.clean_old_logs(keep_days=7)
        self.clean_realtime_data_snapshots(keep_count=20)
        self.clean_cache_files()
        self.clean_obsolete_docs()
        self.clean_duplicate_models()

        # 生成报告
        self.generate_report()


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description='系统清理工具')
    parser.add_argument('--execute', action='store_true', help='实际执行删除（默认为模拟运行）')
    parser.add_argument('--keep-logs', type=int, default=7, help='保留最近N天的日志（默认7天）')
    parser.add_argument('--keep-snapshots', type=int, default=20, help='保留最新N个实时数据快照（默认20个）')

    args = parser.parse_args()

    # 创建清理器
    cleaner = SystemCleaner(dry_run=not args.execute)

    # 执行清理
    cleaner.run()


if __name__ == '__main__':
    main()
