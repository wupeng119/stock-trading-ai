"""
系统健康监控和自动恢复脚本
"""
import psutil
import subprocess
import time
import logging
from datetime import datetime
from pathlib import Path

# 配置日志
log_dir = Path('logs')
log_dir.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_dir / f'watchdog_{datetime.now().strftime("%Y%m%d")}.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class SystemWatchdog:
    """系统守护进程"""

    def __init__(self):
        self.process = None
        self.restart_count = 0
        self.max_restarts_per_hour = 10
        self.restart_times = []

    def is_process_running(self):
        """检查进程是否运行"""
        if self.process is None:
            return False
        return self.process.poll() is None

    def start_system(self):
        """启动系统"""
        try:
            venv_python = Path('venv_ml/Scripts/python.exe')
            if venv_python.exists():
                cmd = [str(venv_python), 'automated_trading_system.py']
            else:
                cmd = ['python', 'automated_trading_system.py']

            self.process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=Path(__file__).parent
            )
            logger.info(f"系统已启动，PID: {self.process.pid}")
            return True
        except Exception as e:
            logger.error(f"启动系统失败: {e}")
            return False

    def should_restart(self):
        """检查是否应该重启"""
        now = time.time()
        # 清理1小时前的重启记录
        self.restart_times = [t for t in self.restart_times if now - t < 3600]

        if len(self.restart_times) >= self.max_restarts_per_hour:
            logger.warning(f"1小时内重启次数过多 ({len(self.restart_times)}次)，暂停10分钟")
            time.sleep(600)
            self.restart_times = []

        return True

    def monitor(self):
        """监控系统运行"""
        logger.info("守护进程启动")

        while True:
            try:
                if not self.is_process_running():
                    logger.warning("检测到系统未运行")

                    if self.should_restart():
                        logger.info("尝试重启系统...")
                        if self.start_system():
                            self.restart_times.append(time.time())
                            self.restart_count += 1
                            logger.info(f"系统重启成功 (总计: {self.restart_count}次)")
                        else:
                            logger.error("系统重启失败，等待30秒后重试")
                            time.sleep(30)
                else:
                    # 检查系统资源
                    cpu_percent = psutil.cpu_percent(interval=1)
                    memory = psutil.virtual_memory()

                    if cpu_percent > 90:
                        logger.warning(f"CPU使用率过高: {cpu_percent}%")

                    if memory.percent > 90:
                        logger.warning(f"内存使用率过高: {memory.percent}%")

                # 每30秒检查一次
                time.sleep(30)

            except KeyboardInterrupt:
                logger.info("收到停止信号")
                if self.process:
                    self.process.terminate()
                    self.process.wait()
                break
            except Exception as e:
                logger.error(f"监控过程出错: {e}")
                time.sleep(10)

if __name__ == '__main__':
    watchdog = SystemWatchdog()
    watchdog.monitor()
