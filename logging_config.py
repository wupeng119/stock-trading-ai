"""
生产级日志配置
支持日志轮转、分级输出、结构化日志
"""

import logging
import os
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler
from datetime import datetime


def setup_logging(
    log_dir: str = 'logs',
    level: str = 'INFO',
    env: str = 'production',
    max_bytes: int = 100 * 1024 * 1024,
    backup_count: int = 10
):
    """
    配置生产级日志系统

    Args:
        log_dir: 日志目录
        level: 日志级别
        env: 环境（production/development）
        max_bytes: 单个日志文件最大字节数
        backup_count: 保留的备份文件数
    """
    os.makedirs(log_dir, exist_ok=True)

    # 根logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, level))

    # 清除已有处理器
    root_logger.handlers.clear()

    # 格式化器
    detailed_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - '
        '[%(filename)s:%(lineno)d] - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    simple_formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # 1. 主日志（按大小轮转）
    main_handler = RotatingFileHandler(
        os.path.join(log_dir, 'trading.log'),
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding='utf-8'
    )
    main_handler.setLevel(logging.INFO)
    main_handler.setFormatter(detailed_formatter)
    root_logger.addHandler(main_handler)

    # 2. 错误日志（按天轮转）
    error_handler = TimedRotatingFileHandler(
        os.path.join(log_dir, 'error.log'),
        when='midnight',
        interval=1,
        backupCount=30,
        encoding='utf-8'
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(detailed_formatter)
    error_handler.suffix = '%Y%m%d'
    root_logger.addHandler(error_handler)

    # 3. 交易日志（独立记录）
    trade_logger = logging.getLogger('trades')
    trade_handler = RotatingFileHandler(
        os.path.join(log_dir, 'trades.log'),
        maxBytes=50 * 1024 * 1024,
        backupCount=20,
        encoding='utf-8'
    )
    trade_handler.setLevel(logging.INFO)
    trade_handler.setFormatter(simple_formatter)
    trade_logger.addHandler(trade_handler)
    trade_logger.propagate = False

    # 4. 控制台输出
    if env == 'development':
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.DEBUG)
        console_handler.setFormatter(detailed_formatter)
        root_logger.addHandler(console_handler)
    else:
        # 生产环境只输出WARNING以上
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.WARNING)
        console_handler.setFormatter(simple_formatter)
        root_logger.addHandler(console_handler)

    logging.info(f"日志系统初始化完成: level={level}, env={env}, dir={log_dir}")
    return root_logger


class TradeLogger:
    """交易专用日志记录器"""

    def __init__(self):
        self.logger = logging.getLogger('trades')

    def log_order(self, order_id: str, symbol: str, side: str, quantity: int, price: float, status: str):
        """记录订单"""
        self.logger.info(
            f"ORDER|{order_id}|{symbol}|{side}|{quantity}|{price:.2f}|{status}"
        )

    def log_trade(self, order_id: str, symbol: str, side: str, quantity: int, price: float, amount: float):
        """记录成交"""
        self.logger.info(
            f"TRADE|{order_id}|{symbol}|{side}|{quantity}|{price:.2f}|{amount:.2f}"
        )

    def log_position(self, symbol: str, quantity: int, cost: float, market_value: float, pnl: float):
        """记录持仓"""
        self.logger.info(
            f"POSITION|{symbol}|{quantity}|{cost:.2f}|{market_value:.2f}|{pnl:.2f}"
        )

    def log_account(self, total_value: float, cash: float, market_value: float):
        """记录账户"""
        self.logger.info(
            f"ACCOUNT|{total_value:.2f}|{cash:.2f}|{market_value:.2f}"
        )


# 全局交易日志实例
trade_logger = TradeLogger()
