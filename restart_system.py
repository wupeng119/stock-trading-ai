"""
重启交易系统
"""
import psutil
import time
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def restart_system():
    """查找并重启交易系统进程"""
    killed = False

    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            cmdline = proc.info['cmdline']
            if cmdline and 'automated_trading_system.py' in ' '.join(cmdline):
                logger.info(f"找到交易系统进程: PID {proc.info['pid']}")
                proc.terminate()
                proc.wait(timeout=5)
                logger.info(f"已停止进程 {proc.info['pid']}")
                killed = True
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.TimeoutExpired):
            pass

    if killed:
        logger.info("等待守护进程自动重启...")
        time.sleep(3)
        logger.info("系统将在几秒内自动重启")
    else:
        logger.warning("未找到运行中的交易系统进程")

if __name__ == '__main__':
    restart_system()
