"""
清理无效的BAT文件
"""
import os
from pathlib import Path
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 定义无效/过时的BAT文件
# 这些文件要么功能重复，要么已被新系统替代
INVALID_BAT_FILES = [
    # 旧的服务启动脚本（已被新系统替代）
    'start_ml_service.bat',
    'stop_ml_service.bat',
    'restart_ml_service.bat',
    'check_ml_service.bat',

    # 旧的学习服务脚本（已被持续学习系统替代）
    'start_learning_service.bat',
    'stop_learning_service.bat',
    'check_learning_status.bat',

    # 旧的实时系统脚本（已整合）
    'start_realtime_collector.bat',
    'stop_realtime_collector.bat',
    'start_realtime_learning.bat',
    'stop_realtime_learning.bat',

    # 旧的定时任务脚本（已被自动化系统替代）
    'setup_schedule.bat',
    'remove_schedule.bat',
    'setup_daily_task.bat',
    'setup_afternoon_task.bat',
    'run_morning.bat',
    'run_afternoon.bat',

    # 旧的自动启动脚本（已被新系统替代）
    'setup_autostart.bat',
    'remove_autostart.bat',
    'setup_stable_downloader_autostart.bat',

    # 旧的测试脚本（功能已整合）
    'run_tests.bat',
    'test_stable_downloader.bat',
    'test_and_run_system.bat',

    # 旧的启动脚本（已被新系统替代）
    'start_background_service.bat',
    'start_trading_service.bat',
    'start_stable_downloader.bat',

    # 旧的指南脚本（已有新文档）
    'run_guide.bat',
    'run_guide_en.bat',

    # 旧的系统检查脚本（功能重复）
    'check_system.bat',
    'check_security.bat',
    'check_integrated_status.bat',

    # 旧的持仓管理脚本（功能已整合）
    'add_position_example.bat',
    'push_holdings.bat',
    '查看持仓.bat',
    '推送持仓.bat',
    '手动更新持仓.bat',
    '更新4只股票.bat',

    # 旧的训练脚本（已被持续学习替代）
    'download_and_train.bat',
    'train_dl_405_stocks.bat',

    # 旧的市场查看脚本
    'view_market.bat',

    # 旧的小时推送脚本
    'start_hourly_push.bat',
]

# 保留的有效BAT文件
VALID_BAT_FILES = [
    # 当前使用的主要启动脚本
    'start_automated_system.bat',  # 自动化系统启动
    'start_automated_system_daemon.bat',  # 守护进程启动
    'start_watchdog.bat',  # 守护进程
    'start_integrated_system.bat',  # 整合系统
    'start_integrated_service.bat',  # 整合服务
    'start_deep_learning.bat',  # 深度学习
    'start_system_with_dl.bat',  # 带深度学习的系统

    # 自动启动配置
    'setup_integrated_autostart.bat',  # 整合系统自动启动
    'setup_auto_deep_learning.bat',  # 深度学习自动启动
]


def cleanup_bat_files():
    """清理无效的BAT文件"""
    logger.info("=" * 80)
    logger.info("开始清理无效的BAT文件")
    logger.info("=" * 80)

    base_dir = Path('.')

    # 统计
    deleted_count = 0
    kept_count = 0
    not_found_count = 0

    # 删除无效文件
    logger.info("\n删除无效的BAT文件:")
    for bat_file in INVALID_BAT_FILES:
        file_path = base_dir / bat_file
        if file_path.exists():
            try:
                os.remove(file_path)
                logger.info(f"  ✓ 已删除: {bat_file}")
                deleted_count += 1
            except Exception as e:
                logger.error(f"  ✗ 删除失败: {bat_file} - {e}")
        else:
            logger.debug(f"  - 不存在: {bat_file}")
            not_found_count += 1

    # 列出保留的文件
    logger.info("\n保留的有效BAT文件:")
    for bat_file in VALID_BAT_FILES:
        file_path = base_dir / bat_file
        if file_path.exists():
            logger.info(f"  ✓ 保留: {bat_file}")
            kept_count += 1
        else:
            logger.warning(f"  ⚠ 不存在: {bat_file}")

    # 总结
    logger.info("=" * 80)
    logger.info("清理完成")
    logger.info("=" * 80)
    logger.info(f"已删除: {deleted_count} 个文件")
    logger.info(f"已保留: {kept_count} 个文件")
    logger.info(f"未找到: {not_found_count} 个文件")

    return deleted_count


if __name__ == '__main__':
    deleted = cleanup_bat_files()

    if deleted > 0:
        logger.info("\n✓ BAT文件清理成功！")
        logger.info("系统文件夹更加整洁了")
    else:
        logger.info("\n没有需要删除的文件")
