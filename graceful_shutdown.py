"""
优雅关闭管理器
处理系统信号，确保安全关闭
"""

import signal
import logging
import sys
import json
import threading
import time
from datetime import datetime
from typing import Optional, Callable, List

logger = logging.getLogger(__name__)


class GracefulShutdown:
    """
    优雅关闭管理器

    功能：
    1. 捕获系统信号（SIGTERM, SIGINT）
    2. 等待活跃订单完成
    3. 保存系统状态
    4. 导出交易日志
    5. 安全关闭连接
    """

    def __init__(self, engine=None):
        self.engine = engine
        self.shutdown_requested = False
        self._shutdown_callbacks: List[Callable] = []
        self._lock = threading.Lock()

        # 注册信号处理器
        signal.signal(signal.SIGTERM, self._handle_signal)
        signal.signal(signal.SIGINT, self._handle_signal)

        logger.info("优雅关闭管理器已初始化")

    def set_engine(self, engine):
        """设置交易引擎"""
        self.engine = engine

    def add_callback(self, callback: Callable):
        """添加关闭回调"""
        self._shutdown_callbacks.append(callback)

    def _handle_signal(self, signum, frame):
        """处理系统信号"""
        signal_name = signal.Signals(signum).name
        logger.info(f"收到信号 {signal_name}，准备优雅关闭...")

        with self._lock:
            if self.shutdown_requested:
                logger.warning("关闭已在进行中，强制退出")
                sys.exit(1)
            self.shutdown_requested = True

        # 在新线程中执行关闭，避免阻塞信号处理
        shutdown_thread = threading.Thread(target=self.shutdown)
        shutdown_thread.start()

    def shutdown(self, timeout: int = 30):
        """
        执行优雅关闭

        Args:
            timeout: 等待超时时间（秒）
        """
        logger.info("=" * 50)
        logger.info("开始优雅关闭序列")
        logger.info("=" * 50)

        start_time = time.time()

        try:
            # 1. 停止接收新订单
            self._stop_trading()

            # 2. 等待活跃订单完成
            self._wait_for_orders(timeout=min(timeout, 30))

            # 3. 停止订单轮询
            self._stop_polling()

            # 4. 导出交易日志
            self._export_logs()

            # 5. 保存系统状态
            self._save_state()

            # 6. 执行自定义回调
            self._run_callbacks()

            # 7. 关闭券商连接
            self._close_connections()

            elapsed = time.time() - start_time
            logger.info(f"优雅关闭完成，耗时 {elapsed:.2f} 秒")
            logger.info("=" * 50)

            sys.exit(0)

        except Exception as e:
            logger.error(f"关闭过程中发生错误: {e}", exc_info=True)
            sys.exit(1)

    def _stop_trading(self):
        """停止交易"""
        logger.info("[1/7] 停止接收新订单...")
        if self.engine:
            self.engine.is_running = False

    def _wait_for_orders(self, timeout: int = 30):
        """等待活跃订单完成"""
        logger.info("[2/7] 等待活跃订单完成...")

        if not self.engine or not hasattr(self.engine, 'get_active_orders'):
            return

        start_time = time.time()
        while time.time() - start_time < timeout:
            try:
                active_orders = self.engine.get_active_orders()
                if not active_orders:
                    logger.info("所有订单已完成")
                    return

                logger.info(f"等待 {len(active_orders)} 个活跃订单...")
                time.sleep(2)

            except Exception as e:
                logger.warning(f"检查订单状态失败: {e}")
                break

        logger.warning(f"等待超时（{timeout}秒），继续关闭")

    def _stop_polling(self):
        """停止订单轮询"""
        logger.info("[3/7] 停止订单轮询...")
        if self.engine and hasattr(self.engine, 'order_tracker'):
            try:
                self.engine.order_tracker.stop_polling()
            except Exception as e:
                logger.warning(f"停止轮询失败: {e}")

    def _export_logs(self):
        """导出交易日志"""
        logger.info("[4/7] 导出交易日志...")
        if self.engine and hasattr(self.engine, 'export_trade_log'):
            try:
                filepath = self.engine.export_trade_log()
                if filepath:
                    logger.info(f"交易日志已导出: {filepath}")
            except Exception as e:
                logger.warning(f"导出日志失败: {e}")

    def _save_state(self):
        """保存系统状态"""
        logger.info("[5/7] 保存系统状态...")

        if not self.engine:
            return

        try:
            import os
            os.makedirs('data', exist_ok=True)

            state = {
                'shutdown_time': datetime.now().isoformat(),
                'mode': self.engine.mode,
                'account_info': self.engine.account_info,
                'positions': self.engine.positions,
                'trade_count': len(self.engine.trade_log),
                'is_running': self.engine.is_running,
            }

            # 保存订单持久化缓冲
            if hasattr(self.engine, 'order_persistence'):
                self.engine.order_persistence.flush()

            with open('data/shutdown_state.json', 'w', encoding='utf-8') as f:
                json.dump(state, f, ensure_ascii=False, indent=2, default=str)

            logger.info("系统状态已保存")

        except Exception as e:
            logger.warning(f"保存状态失败: {e}")

    def _run_callbacks(self):
        """执行自定义回调"""
        logger.info("[6/7] 执行关闭回调...")
        for i, callback in enumerate(self._shutdown_callbacks):
            try:
                callback()
                logger.debug(f"回调 {i+1} 执行成功")
            except Exception as e:
                logger.warning(f"回调 {i+1} 执行失败: {e}")

    def _close_connections(self):
        """关闭连接"""
        logger.info("[7/7] 关闭券商连接...")
        if self.engine and self.engine.broker:
            try:
                self.engine.broker.disconnect()
                logger.info("券商连接已关闭")
            except Exception as e:
                logger.warning(f"关闭连接失败: {e}")


class StateRecovery:
    """状态恢复管理器"""

    def __init__(self, state_file: str = 'data/shutdown_state.json'):
        self.state_file = state_file

    def has_saved_state(self) -> bool:
        """检查是否有保存的状态"""
        import os
        return os.path.exists(self.state_file)

    def load_state(self) -> Optional[dict]:
        """加载保存的状态"""
        try:
            with open(self.state_file, 'r', encoding='utf-8') as f:
                state = json.load(f)
            logger.info(f"已加载保存的状态: {state.get('shutdown_time')}")
            return state
        except Exception as e:
            logger.warning(f"加载状态失败: {e}")
            return None

    def clear_state(self):
        """清除保存的状态"""
        import os
        try:
            if os.path.exists(self.state_file):
                os.remove(self.state_file)
                logger.info("已清除保存的状态")
        except Exception as e:
            logger.warning(f"清除状态失败: {e}")

    def recover(self, engine) -> bool:
        """
        恢复系统状态

        Args:
            engine: 交易引擎实例

        Returns:
            是否成功恢复
        """
        if not self.has_saved_state():
            return False

        state = self.load_state()
        if not state:
            return False

        try:
            # 恢复账户信息
            if 'account_info' in state:
                engine.account_info.update(state['account_info'])

            # 恢复持仓
            if 'positions' in state:
                engine.positions.update(state['positions'])

            logger.info("系统状态已恢复")

            # 清除状态文件
            self.clear_state()

            return True

        except Exception as e:
            logger.error(f"恢复状态失败: {e}")
            return False


# 全局实例
graceful_shutdown = GracefulShutdown()
state_recovery = StateRecovery()
