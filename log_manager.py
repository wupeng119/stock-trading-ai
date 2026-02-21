"""
量化交易系统 - 日志管理模块
提供日志轮转、压缩、清理等功能
"""

import os
import time
import logging
import gzip
import shutil
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, List
import config


class CompressedRotatingFileHandler(RotatingFileHandler):
    """
    支持压缩的轮转文件处理器
    当日志文件达到大小限制时，自动轮转并压缩旧文件
    """

    def __init__(self, filename, mode='a', maxBytes=0, backupCount=0,
                 encoding=None, delay=False, compress=True):
        """
        初始化压缩轮转处理器

        参数:
            filename: 日志文件名
            mode: 文件打开模式
            maxBytes: 最大文件大小（字节）
            backupCount: 保留的备份数量
            encoding: 文件编码
            delay: 是否延迟打开文件
            compress: 是否压缩旧日志
        """
        super().__init__(filename, mode, maxBytes, backupCount, encoding, delay)
        self.compress = compress

    def doRollover(self):
        """执行日志轮转"""
        if self.stream:
            self.stream.close()
            self.stream = None

        # 轮转文件
        if self.backupCount > 0:
            for i in range(self.backupCount - 1, 0, -1):
                sfn = self.rotation_filename(f"{self.baseFilename}.{i}")
                dfn = self.rotation_filename(f"{self.baseFilename}.{i + 1}")

                if os.path.exists(sfn):
                    if os.path.exists(dfn):
                        os.remove(dfn)
                    os.rename(sfn, dfn)

            dfn = self.rotation_filename(f"{self.baseFilename}.1")
            if os.path.exists(dfn):
                os.remove(dfn)

            # 重命名当前文件
            self.rotate(self.baseFilename, dfn)

            # 压缩旧文件
            if self.compress:
                self._compress_file(dfn)

        # 打开新文件
        if not self.delay:
            self.stream = self._open()

    def _compress_file(self, filename: str):
        """
        压缩文件

        参数:
            filename: 要压缩的文件名
        """
        try:
            compressed_filename = f"{filename}.gz"

            with open(filename, 'rb') as f_in:
                with gzip.open(compressed_filename, 'wb') as f_out:
                    shutil.copyfileobj(f_in, f_out)

            # 删除原文件
            os.remove(filename)

            logging.info(f"日志文件已压缩: {compressed_filename}")

        except Exception as e:
            logging.error(f"压缩日志文件失败 {filename}: {e}")


class CompressedTimedRotatingFileHandler(TimedRotatingFileHandler):
    """
    支持压缩的定时轮转文件处理器
    按时间间隔轮转日志文件并压缩旧文件
    """

    def __init__(self, filename, when='h', interval=1, backupCount=0,
                 encoding=None, delay=False, utc=False, atTime=None,
                 compress=True):
        """
        初始化定时轮转处理器

        参数:
            filename: 日志文件名
            when: 轮转时间单位 ('S'=秒, 'M'=分, 'H'=时, 'D'=天, 'W'=周)
            interval: 轮转间隔
            backupCount: 保留的备份数量
            encoding: 文件编码
            delay: 是否延迟打开文件
            utc: 是否使用UTC时间
            atTime: 指定轮转时间
            compress: 是否压缩旧日志
        """
        super().__init__(filename, when, interval, backupCount,
                        encoding, delay, utc, atTime)
        self.compress = compress

    def doRollover(self):
        """执行日志轮转"""
        if self.stream:
            self.stream.close()
            self.stream = None

        # 获取当前时间
        currentTime = int(self.rolloverAt - self.interval)
        timeTuple = self.converter(currentTime)

        # 生成备份文件名
        dfn = self.rotation_filename(
            f"{self.baseFilename}.{time.strftime(self.suffix, timeTuple)}"
        )

        # 轮转文件
        if os.path.exists(self.baseFilename):
            if os.path.exists(dfn):
                os.remove(dfn)
            self.rotate(self.baseFilename, dfn)

            # 压缩旧文件
            if self.compress:
                self._compress_file(dfn)

        # 删除过期的备份
        if self.backupCount > 0:
            self._delete_old_backups()

        # 打开新文件
        if not self.delay:
            self.stream = self._open()

        # 计算下次轮转时间
        self.rolloverAt = self.computeRollover(currentTime)

    def _compress_file(self, filename: str):
        """压缩文件"""
        try:
            compressed_filename = f"{filename}.gz"

            with open(filename, 'rb') as f_in:
                with gzip.open(compressed_filename, 'wb') as f_out:
                    shutil.copyfileobj(f_in, f_out)

            os.remove(filename)
            logging.info(f"日志文件已压缩: {compressed_filename}")

        except Exception as e:
            logging.error(f"压缩日志文件失败 {filename}: {e}")

    def _delete_old_backups(self):
        """删除过期的备份文件"""
        try:
            dir_name, base_name = os.path.split(self.baseFilename)
            file_names = os.listdir(dir_name)

            # 查找所有备份文件
            result = []
            prefix = base_name + "."
            plen = len(prefix)

            for fileName in file_names:
                if fileName[:plen] == prefix:
                    suffix = fileName[plen:]
                    # 移除 .gz 后缀
                    if suffix.endswith('.gz'):
                        suffix = suffix[:-3]
                    if self.extMatch.match(suffix):
                        result.append(os.path.join(dir_name, fileName))

            # 按时间排序
            result.sort()

            # 删除超过保留数量的文件
            if len(result) > self.backupCount:
                for s in result[:len(result) - self.backupCount]:
                    os.remove(s)
                    logging.info(f"删除过期日志: {s}")

        except Exception as e:
            logging.error(f"删除过期日志失败: {e}")


class LogManager:
    """日志管理器"""

    def __init__(self, log_dir: Optional[str] = None):
        """
        初始化日志管理器

        参数:
            log_dir: 日志目录（默认使用config.LOGS_DIR）
        """
        self.log_dir = Path(log_dir or config.LOGS_DIR)
        self.log_dir.mkdir(parents=True, exist_ok=True)

    def setup_logger(
        self,
        name: str,
        log_file: Optional[str] = None,
        level: str = 'INFO',
        rotation_type: str = 'size',
        max_bytes: int = 10 * 1024 * 1024,  # 10MB
        backup_count: int = 5,
        when: str = 'midnight',
        compress: bool = True
    ) -> logging.Logger:
        """
        设置日志记录器

        参数:
            name: 日志记录器名称
            log_file: 日志文件名（None则使用name）
            level: 日志级别
            rotation_type: 轮转类型 ('size'=按大小, 'time'=按时间)
            max_bytes: 最大文件大小（仅size类型）
            backup_count: 保留的备份数量
            when: 轮转时间（仅time类型）
            compress: 是否压缩旧日志

        返回:
            logging.Logger: 配置好的日志记录器
        """
        logger = logging.getLogger(name)
        logger.setLevel(getattr(logging, level.upper()))

        # 避免重复添加处理器
        if logger.handlers:
            return logger

        # 日志文件路径
        if log_file is None:
            log_file = f"{name}.log"
        log_path = self.log_dir / log_file

        # 创建处理器
        if rotation_type == 'size':
            handler = CompressedRotatingFileHandler(
                str(log_path),
                maxBytes=max_bytes,
                backupCount=backup_count,
                encoding='utf-8',
                compress=compress
            )
        elif rotation_type == 'time':
            handler = CompressedTimedRotatingFileHandler(
                str(log_path),
                when=when,
                interval=1,
                backupCount=backup_count,
                encoding='utf-8',
                compress=compress
            )
        else:
            raise ValueError(f"不支持的轮转类型: {rotation_type}")

        # 设置格式
        formatter = logging.Formatter(
            config.LOG_FORMAT,
            datefmt=config.LOG_DATE_FORMAT
        )
        handler.setFormatter(formatter)

        # 添加处理器
        logger.addHandler(handler)

        # 添加控制台处理器（可选）
        if config.DEBUG_MODE:
            console_handler = logging.StreamHandler()
            console_handler.setFormatter(formatter)
            logger.addHandler(console_handler)

        return logger

    def clean_old_logs(self, days: int = 30, pattern: str = "*.log*"):
        """
        清理旧日志文件

        参数:
            days: 保留天数
            pattern: 文件匹配模式
        """
        cutoff_time = datetime.now() - timedelta(days=days)
        deleted_count = 0
        deleted_size = 0

        try:
            for log_file in self.log_dir.glob(pattern):
                if log_file.is_file():
                    file_time = datetime.fromtimestamp(log_file.stat().st_mtime)

                    if file_time < cutoff_time:
                        file_size = log_file.stat().st_size
                        log_file.unlink()
                        deleted_count += 1
                        deleted_size += file_size

            logging.info(
                f"清理完成: 删除 {deleted_count} 个文件, "
                f"释放 {deleted_size / 1024 / 1024:.2f} MB"
            )

        except Exception as e:
            logging.error(f"清理日志失败: {e}")

    def get_log_stats(self) -> dict:
        """
        获取日志统计信息

        返回:
            dict: 日志统计信息
        """
        stats = {
            'total_files': 0,
            'total_size': 0,
            'compressed_files': 0,
            'compressed_size': 0,
            'uncompressed_files': 0,
            'uncompressed_size': 0,
            'oldest_file': None,
            'newest_file': None
        }

        try:
            log_files = list(self.log_dir.glob("*.log*"))
            stats['total_files'] = len(log_files)

            if not log_files:
                return stats

            for log_file in log_files:
                if log_file.is_file():
                    size = log_file.stat().st_size
                    stats['total_size'] += size

                    if log_file.suffix == '.gz':
                        stats['compressed_files'] += 1
                        stats['compressed_size'] += size
                    else:
                        stats['uncompressed_files'] += 1
                        stats['uncompressed_size'] += size

            # 找出最旧和最新的文件
            log_files_sorted = sorted(
                log_files,
                key=lambda x: x.stat().st_mtime
            )
            stats['oldest_file'] = log_files_sorted[0].name
            stats['newest_file'] = log_files_sorted[-1].name

        except Exception as e:
            logging.error(f"获取日志统计失败: {e}")

        return stats

    def compress_all_logs(self, pattern: str = "*.log"):
        """
        压缩所有未压缩的日志文件

        参数:
            pattern: 文件匹配模式
        """
        compressed_count = 0

        try:
            for log_file in self.log_dir.glob(pattern):
                if log_file.is_file() and log_file.suffix != '.gz':
                    # 跳过当前正在使用的日志文件
                    if self._is_file_in_use(log_file):
                        continue

                    compressed_file = Path(str(log_file) + '.gz')

                    with open(log_file, 'rb') as f_in:
                        with gzip.open(compressed_file, 'wb') as f_out:
                            shutil.copyfileobj(f_in, f_out)

                    log_file.unlink()
                    compressed_count += 1

            logging.info(f"压缩完成: {compressed_count} 个文件")

        except Exception as e:
            logging.error(f"压缩日志失败: {e}")

    def _is_file_in_use(self, file_path: Path) -> bool:
        """
        检查文件是否正在使用

        参数:
            file_path: 文件路径

        返回:
            bool: 是否正在使用
        """
        try:
            # 尝试以独占模式打开文件
            with open(file_path, 'a'):
                return False
        except IOError:
            return True


# 全局日志管理器实例
_log_manager = None


def get_log_manager() -> LogManager:
    """获取全局日志管理器"""
    global _log_manager
    if _log_manager is None:
        _log_manager = LogManager()
    return _log_manager


def setup_rotating_logger(
    name: str,
    log_file: Optional[str] = None,
    max_bytes: int = 10 * 1024 * 1024,
    backup_count: int = 5
) -> logging.Logger:
    """
    便捷函数：设置按大小轮转的日志记录器

    参数:
        name: 日志记录器名称
        log_file: 日志文件名
        max_bytes: 最大文件大小
        backup_count: 保留的备份数量

    返回:
        logging.Logger: 日志记录器
    """
    manager = get_log_manager()
    return manager.setup_logger(
        name=name,
        log_file=log_file,
        rotation_type='size',
        max_bytes=max_bytes,
        backup_count=backup_count
    )


def setup_daily_logger(
    name: str,
    log_file: Optional[str] = None,
    backup_count: int = 30
) -> logging.Logger:
    """
    便捷函数：设置按天轮转的日志记录器

    参数:
        name: 日志记录器名称
        log_file: 日志文件名
        backup_count: 保留的备份数量

    返回:
        logging.Logger: 日志记录器
    """
    manager = get_log_manager()
    return manager.setup_logger(
        name=name,
        log_file=log_file,
        rotation_type='time',
        when='midnight',
        backup_count=backup_count
    )


if __name__ == '__main__':
    import sys
    import time

    # 设置UTF-8编码
    if sys.platform == 'win32':
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

    print("=" * 60)
    print("日志管理模块测试")
    print("=" * 60)

    # 测试1: 按大小轮转
    print("\n[测试1] 按大小轮转日志")
    logger1 = setup_rotating_logger(
        'test_size',
        max_bytes=1024,  # 1KB
        backup_count=3
    )

    for i in range(100):
        logger1.info(f"测试消息 {i} - " + "x" * 100)

    print("  [OK] 按大小轮转测试完成")

    # 测试2: 按时间轮转
    print("\n[测试2] 按时间轮转日志")
    logger2 = setup_daily_logger('test_time', backup_count=7)
    logger2.info("测试按时间轮转")
    print("  [OK] 按时间轮转测试完成")

    # 测试3: 日志统计
    print("\n[测试3] 日志统计")
    manager = get_log_manager()
    stats = manager.get_log_stats()

    print(f"  总文件数: {stats['total_files']}")
    print(f"  总大小: {stats['total_size'] / 1024:.2f} KB")
    print(f"  压缩文件: {stats['compressed_files']}")
    print(f"  未压缩文件: {stats['uncompressed_files']}")

    print("\n[OK] 测试完成")
