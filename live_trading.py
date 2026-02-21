"""
量化交易系统 - 实盘适配模块
功能：
1. 对接通达信/同花顺/QMT API
2. 实时监控：持仓、盈亏、可用资金
3. 生成交易日志
4. 风险预警弹窗
5. 订单状态跟踪和撤单
6. 实盘风控（频率限制、资金校验、涨跌停检测）
7. 断线重连机制

安装依赖：
pip install easytrader  # EasyTrader券商
pip install xtquant     # QMT券商（可选）

配置说明：
1. 在config.py中配置BROKER_API或QMT_CONFIG参数
2. 创建券商配置文件（如ths.json或tdx.json）
"""

import pandas as pd
import numpy as np
from datetime import datetime, time
import logging
import os
import time as time_module
import threading
import config
from data_get import get_stock_data
from strategy import MACrossStrategy
from risk_control import RiskController

# 导入券商接口层
from brokers import BrokerInterface, BrokerType, ConnectionStatus
from brokers import EasyTraderBroker
try:
    from brokers import QMTBroker
    QMT_AVAILABLE = True
except ImportError:
    QMT_AVAILABLE = False

# 导入订单管理模块
from order_management import Order, OrderStatus, OrderSide, OrderType
from order_management import OrderTracker, OrderPersistence

# 导入实盘风控模块
from live_risk_control import FrequencyLimiter, CapitalValidator, PriceLimitChecker

# 导入easytrader（向后兼容）
try:
    import easytrader
    EASYTRADER_AVAILABLE = True
except ImportError:
    EASYTRADER_AVAILABLE = False
    logger_temp = logging.getLogger(__name__)
    logger_temp.warning("easytrader未安装，EasyTrader实盘交易功能不可用。安装命令: pip install easytrader")

# 导入通知系统
if config.ENABLE_NOTIFICATIONS:
    from notifier import NotificationManager
    if 'wechat' in config.NOTIFICATION_CHANNELS:
        from wechat_notifier import WeChatNotifier
    if 'email' in config.NOTIFICATION_CHANNELS:
        from email_notifier import EmailNotifier

# 配置日志
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format=config.LOG_FORMAT,
    datefmt=config.LOG_DATE_FORMAT,
    handlers=[
        logging.FileHandler(config.LOG_FILE, encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class LiveTradingEngine:
    """实盘交易引擎类"""

    def __init__(self, mode='simulation', broker_type=None):
        """
        初始化实盘交易引擎

        参数:
            mode: 交易模式 ('simulation'=模拟, 'live'=实盘)
            broker_type: 券商类型 ('easytrader', 'qmt')，None则自动选择
        """
        self.mode = mode
        self.broker_api = None
        self.broker: BrokerInterface = None  # 新券商接口
        self.broker_type = broker_type
        self.risk_controller = RiskController()
        self.positions = {}  # 持仓信息
        self.account_info = {
            'cash': config.INITIAL_CASH,
            'total_value': config.INITIAL_CASH,
            'positions': {}
        }
        self.trade_log = []  # 交易日志
        self.is_running = False

        # 初始化订单管理
        self.order_tracker = OrderTracker(
            poll_interval=config.LIVE_RISK_CONTROL.get('order_poll_interval', 3.0),
            order_timeout=config.LIVE_RISK_CONTROL.get('order_timeout', 300)
        )
        self.order_persistence = OrderPersistence()

        # 初始化实盘风控
        self.frequency_limiter = FrequencyLimiter()
        self.capital_validator = CapitalValidator(
            reserve_ratio=config.LIVE_RISK_CONTROL.get('reserve_ratio', 0.05),
            max_single_order_ratio=config.LIVE_RISK_CONTROL.get('max_single_order_ratio', 0.30),
            max_position_ratio=config.LIVE_RISK_CONTROL.get('max_position_ratio', 0.80),
            min_reserve_amount=config.LIVE_RISK_CONTROL.get('min_reserve_amount', 1000)
        )
        self.price_limit_checker = PriceLimitChecker()

        # 断线重连配置
        self._reconnect_enabled = config.RECONNECT_CONFIG.get('enabled', True)
        self._reconnect_thread = None
        self._connection_lock = threading.Lock()

        # 初始化通知系统
        self.notification_manager = None
        if config.ENABLE_NOTIFICATIONS:
            self.notification_manager = NotificationManager()

            # 添加微信通知器
            if 'wechat' in config.NOTIFICATION_CHANNELS:
                wechat_notifier = WeChatNotifier()
                self.notification_manager.add_notifier(wechat_notifier)
                logger.info("微信通知器已添加")

            # 添加邮件通知器
            if 'email' in config.NOTIFICATION_CHANNELS:
                email_notifier = EmailNotifier()
                self.notification_manager.add_notifier(email_notifier)
                logger.info("邮件通知器已添加")

        # 设置订单回调
        self._setup_order_callbacks()

        logger.info(f"实盘交易引擎初始化: {mode}模式")

    def _setup_order_callbacks(self):
        """设置订单状态回调"""
        def on_fill(order: Order):
            logger.info(f"订单成交: {order}")
            self._log_trade(order)
            if self.notification_manager:
                self.notification_manager.send(
                    f"订单成交: {order.symbol} {order.side.value} "
                    f"{order.filled_quantity}股 @ {order.filled_price:.2f}"
                )

        def on_cancel(order: Order):
            logger.info(f"订单已撤: {order}")

        def on_reject(order: Order):
            logger.warning(f"订单被拒: {order} - {order.message}")
            if self.notification_manager:
                self.notification_manager.send(f"订单被拒: {order.symbol} - {order.message}")

        self.order_tracker.set_callbacks(
            on_fill=on_fill,
            on_cancel=on_cancel,
            on_reject=on_reject
        )

    def _log_trade(self, order: Order):
        """记录成交到交易日志"""
        trade_record = {
            'time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'order_id': order.order_id,
            'symbol': order.symbol,
            'action': order.side.value,
            'quantity': order.filled_quantity,
            'price': order.filled_price,
            'amount': order.filled_amount,
            'status': order.status.value
        }
        self.trade_log.append(trade_record)
        self.order_persistence.save_order(order)

    def connect_broker(self):
        """
        连接券商API

        支持的券商：
        - tdx: 通达信 (EasyTrader)
        - ths: 同花顺 (EasyTrader)
        - xq: 雪球 (EasyTrader)
        - ht: 华泰 (EasyTrader)
        - qmt: QMT/MiniQMT (XtQuant)
        """
        if self.mode == 'simulation':
            logger.info("模拟模式：无需连接券商API")
            return True

        # 确定使用哪种券商接口
        broker_type = self.broker_type or config.BROKER_API.get('type', 'ths')

        # 优先使用QMT
        if broker_type == 'qmt' or config.QMT_CONFIG.get('enabled', False):
            return self._connect_qmt()

        # 使用EasyTrader
        return self._connect_easytrader(broker_type)

    def _connect_qmt(self) -> bool:
        """连接QMT券商"""
        if not QMT_AVAILABLE:
            logger.error("xtquant未安装，无法使用QMT。安装命令: pip install xtquant")
            return False

        try:
            logger.info("正在连接QMT...")
            self.broker = QMTBroker()

            qmt_config = {
                'path': config.QMT_CONFIG.get('path', ''),
                'account_id': config.QMT_CONFIG.get('account_id', ''),
                'account_type': config.QMT_CONFIG.get('account_type', 'STOCK'),
            }

            if not qmt_config['path'] or not qmt_config['account_id']:
                logger.error("QMT配置不完整，请检查config.py中的QMT_CONFIG")
                return False

            success = self.broker.connect(qmt_config)
            if success:
                # 设置订单查询函数
                self.order_tracker.set_query_function(self.broker.query_order_status)
                # 设置断线回调
                self.broker.set_disconnect_callback(self._on_disconnect)
                # 启动订单轮询
                self.order_tracker.start_polling()
                logger.info("QMT连接成功")
            return success

        except Exception as e:
            logger.error(f"QMT连接失败: {e}")
            return False

    def _connect_easytrader(self, broker_type: str) -> bool:
        """连接EasyTrader券商"""
        if not EASYTRADER_AVAILABLE:
            logger.error("easytrader未安装，无法使用实盘交易功能")
            logger.error("请运行: pip install easytrader")
            return False

        try:
            logger.info(f"正在连接券商: {broker_type}")

            # 使用新的EasyTraderBroker封装
            broker_type_enum = {
                'tdx': BrokerType.EASYTRADER_TDX,
                'ths': BrokerType.EASYTRADER_THS,
                'ht': BrokerType.EASYTRADER_HT,
                'xq': BrokerType.EASYTRADER_XQ,
            }.get(broker_type, BrokerType.EASYTRADER_THS)

            self.broker = EasyTraderBroker(broker_type_enum)

            config_file = config.BROKER_API.get('config_file', f'{broker_type}.json')
            if not os.path.exists(config_file):
                logger.error(f"券商配置文件不存在: {config_file}")
                return False

            broker_config = {
                'broker_type': broker_type,
                'config_file': config_file,
            }

            success = self.broker.connect(broker_config)
            if success:
                # 设置订单查询函数
                self.order_tracker.set_query_function(self.broker.query_order_status)
                # 设置断线回调
                self.broker.set_disconnect_callback(self._on_disconnect)
                # 启动订单轮询
                self.order_tracker.start_polling()
                # 保留旧API兼容
                self.broker_api = self.broker._client
                logger.info(f"券商连接成功: {broker_type}")
            return success

        except Exception as e:
            logger.error(f"券商连接失败: {e}")
            return False

    def _on_disconnect(self):
        """断线回调处理"""
        logger.warning("检测到券商连接断开")
        if self.notification_manager:
            self.notification_manager.send("警告：券商连接已断开，正在尝试重连...")

        if self._reconnect_enabled:
            self._start_reconnect()

    def _start_reconnect(self):
        """启动断线重连"""
        with self._connection_lock:
            if self._reconnect_thread and self._reconnect_thread.is_alive():
                return  # 已有重连线程在运行

            self._reconnect_thread = threading.Thread(
                target=self._reconnect_loop,
                daemon=True
            )
            self._reconnect_thread.start()

    def _reconnect_loop(self):
        """重连循环"""
        max_attempts = config.RECONNECT_CONFIG.get('max_attempts', 5)
        interval = config.RECONNECT_CONFIG.get('interval', 5)
        backoff = config.RECONNECT_CONFIG.get('backoff_multiplier', 1.5)

        for attempt in range(1, max_attempts + 1):
            logger.info(f"尝试重连 ({attempt}/{max_attempts})...")

            if self.broker and self.broker.reconnect():
                logger.info("重连成功")
                if self.notification_manager:
                    self.notification_manager.send("券商重连成功")
                # 恢复订单跟踪
                self._restore_orders()
                return

            wait_time = interval * (backoff ** (attempt - 1))
            logger.warning(f"重连失败，{wait_time:.1f}秒后重试...")
            time_module.sleep(wait_time)

        logger.error(f"重连失败，已达最大尝试次数: {max_attempts}")
        if self.notification_manager:
            self.notification_manager.send(f"严重警告：券商重连失败，请手动检查！")

    def _restore_orders(self):
        """恢复活跃订单状态"""
        try:
            active_orders = self.order_persistence.load_active_orders()
            for order in active_orders:
                self.order_tracker.add_order(order)
            logger.info(f"已恢复 {len(active_orders)} 个活跃订单")
        except Exception as e:
            logger.error(f"恢复订单失败: {e}")

    def get_account_info(self):
        """
        获取账户信息

        返回:
            dict: 账户信息
                - cash: 可用资金
                - total_value: 总资产
                - market_value: 持仓市值
        """
        if self.mode == 'simulation':
            # 模拟模式：返回模拟账户信息
            return self.account_info

        # 实盘模式：优先使用新券商接口
        try:
            if self.broker and self.broker.is_connected():
                account = self.broker.get_account_info()
                if account:
                    self.account_info = {
                        'cash': account.available_cash,
                        'total_value': account.total_assets,
                        'market_value': account.market_value,
                        'frozen_cash': account.frozen_cash,
                        'profit_loss': account.profit_loss,
                        'profit_loss_pct': account.profit_loss_pct,
                    }
                    # 更新资金校验器缓存
                    self.capital_validator.update_account_info(self.account_info)
                    logger.debug(f"账户信息更新: 总资产={account.total_assets:.2f}, 可用={account.available_cash:.2f}")
                    return self.account_info

            # 回退到旧API
            if self.broker_api:
                balance = self.broker_api.balance
                if balance and len(balance) > 0:
                    account_data = balance[0]
                    cash = float(account_data.get('可用金额', 0) or
                                account_data.get('available_amount', 0) or 0)
                    total_value = float(account_data.get('总资产', 0) or
                                       account_data.get('asset_balance', 0) or 0)
                    market_value = float(account_data.get('持仓市值', 0) or
                                        account_data.get('market_value', 0) or 0)

                    self.account_info = {
                        'cash': cash,
                        'total_value': total_value,
                        'market_value': market_value,
                        'raw_data': account_data
                    }
                    self.capital_validator.update_account_info(self.account_info)
                    return self.account_info

            logger.warning("无法获取账户信息")
            return self.account_info

        except Exception as e:
            logger.error(f"获取账户信息失败: {e}")
            return self.account_info

    def get_positions(self):
        """
        获取持仓信息

        返回:
            dict: 持仓信息
                key: 股票代码
                value: {
                    'quantity': 持仓数量,
                    'cost': 成本,
                    'current_price': 当前价格,
                    'market_value': 市值
                }
        """
        if self.mode == 'simulation':
            return self.positions

        # 实盘模式：优先使用新券商接口
        try:
            if self.broker and self.broker.is_connected():
                position_list = self.broker.get_positions()
                positions = {}
                for pos in position_list:
                    positions[pos.symbol] = {
                        'quantity': pos.quantity,
                        'available_quantity': pos.available_quantity,
                        'cost': pos.cost_price * pos.quantity,
                        'cost_price': pos.cost_price,
                        'current_price': pos.current_price,
                        'market_value': pos.market_value,
                        'profit_loss': pos.profit_loss,
                        'profit_loss_pct': pos.profit_loss_pct,
                        'name': pos.name,
                    }
                self.positions = positions
                logger.debug(f"持仓信息更新: {len(positions)}只股票")
                return positions

            # 回退到旧API
            if self.broker_api:
                position_data = self.broker_api.position
                if not position_data:
                    logger.info("当前无持仓")
                    return {}

                positions = {}
                for pos in position_data:
                    symbol = pos.get('证券代码', '') or pos.get('stock_code', '')
                    if not symbol:
                        continue

                    quantity = int(pos.get('股票余额', 0) or
                                  pos.get('可用余额', 0) or
                                  pos.get('current_amount', 0) or 0)
                    cost_price = float(pos.get('成本价', 0) or
                                      pos.get('cost_price', 0) or 0)
                    current_price = float(pos.get('当前价', 0) or
                                         pos.get('current_price', 0) or 0)
                    market_value = float(pos.get('市值', 0) or
                                        pos.get('market_value', 0) or
                                        quantity * current_price)

                    positions[symbol] = {
                        'quantity': quantity,
                        'cost': cost_price * quantity,
                        'cost_price': cost_price,
                        'current_price': current_price,
                        'market_value': market_value,
                        'raw_data': pos
                    }

                self.positions = positions
                return positions

            return self.positions

        except Exception as e:
            logger.error(f"获取持仓信息失败: {e}")
            return self.positions

    def place_order(self, symbol, action, quantity, price=None):
        """
        下单（增强版，支持实盘风控）

        参数:
            symbol: 股票代码
            action: 操作类型 ('buy' 或 'sell')
            quantity: 数量
            price: 价格（None表示市价单）

        返回:
            dict: 订单信息
        """
        order_time = datetime.now()

        # 转换为OrderSide枚举
        side = OrderSide.BUY if action == 'buy' else OrderSide.SELL

        # 获取当前价格（如果未指定）
        if price is None:
            try:
                from datetime import timedelta
                data = get_stock_data(symbol,
                                     start_date=(datetime.now() - timedelta(days=5)).strftime('%Y-%m-%d'),
                                     end_date=datetime.now().strftime('%Y-%m-%d'))
                price = data['close'].iloc[-1]
                logger.info(f"使用最新收盘价: {price:.2f}")
            except Exception as e:
                logger.error(f"无法获取当前价格: {e}")
                return {'status': 'rejected', 'reason': '无法获取当前价格'}

        # 创建订单对象
        order = Order(
            symbol=symbol,
            side=side,
            quantity=quantity,
            price=price,
            order_type=OrderType.LIMIT
        )

        logger.info(f"下单: {action} {symbol} {quantity}份 @ {price:.2f}")

        # ===== 实盘风控检查 =====
        if self.mode == 'live':
            # 1. 频率限制检查
            can_order, reason = self.frequency_limiter.can_place_order(symbol)
            if not can_order:
                logger.warning(f"下单被拒: {reason}")
                order.update_status(OrderStatus.REJECTED, reason)
                return order.to_dict()

            # 2. 涨跌停检查
            price_check = self.price_limit_checker.validate_order_price(
                symbol, price, action == 'buy'
            )
            if not price_check[0]:
                logger.warning(f"下单被拒: {price_check[1]}")
                order.update_status(OrderStatus.REJECTED, price_check[1])
                return order.to_dict()

            # 3. 资金/持仓校验
            if action == 'buy':
                capital_check = self.capital_validator.check_buy_order(
                    price, quantity, symbol, self.account_info
                )
                if not capital_check.passed:
                    logger.warning(f"下单被拒: {capital_check.reason}")
                    order.update_status(OrderStatus.REJECTED, capital_check.reason)
                    return order.to_dict()
            else:
                capital_check = self.capital_validator.check_sell_order(
                    symbol, quantity, self.positions
                )
                if not capital_check.passed:
                    logger.warning(f"下单被拒: {capital_check.reason}")
                    order.update_status(OrderStatus.REJECTED, capital_check.reason)
                    return order.to_dict()

        # ===== 执行下单 =====
        if self.mode == 'simulation':
            return self._execute_simulation_order(order, action, symbol, quantity, price)
        else:
            return self._execute_live_order(order, action, symbol, quantity, price)

    def _execute_simulation_order(self, order: Order, action, symbol, quantity, price):
        """执行模拟订单"""
        if action == 'buy':
            cost = quantity * price * (1 + config.COMMISSION_RATE + config.SLIPPAGE_RATE)
            if self.account_info['cash'] >= cost:
                self.account_info['cash'] -= cost
                if symbol not in self.positions:
                    self.positions[symbol] = {'quantity': 0, 'cost': 0}
                self.positions[symbol]['quantity'] += quantity
                self.positions[symbol]['cost'] += cost
                order.update_fill(quantity, price)
                logger.info(f"买入成交: {quantity}份 @ {price:.2f}, 成本: {cost:.2f}")

                if config.NOTIFY_ON_TRADE and self.notification_manager:
                    self._send_trade_notification('买入', symbol, quantity, price, cost)
            else:
                order.update_status(OrderStatus.REJECTED, "资金不足")
                logger.error(f"买入失败: 资金不足")

        elif action == 'sell':
            if symbol in self.positions and self.positions[symbol]['quantity'] >= quantity:
                revenue = quantity * price * (1 - config.COMMISSION_RATE - config.SLIPPAGE_RATE)
                self.account_info['cash'] += revenue
                self.positions[symbol]['quantity'] -= quantity
                if self.positions[symbol]['quantity'] == 0:
                    del self.positions[symbol]
                order.update_fill(quantity, price)
                logger.info(f"卖出成交: {quantity}份 @ {price:.2f}, 收入: {revenue:.2f}")

                if config.NOTIFY_ON_TRADE and self.notification_manager:
                    self._send_trade_notification('卖出', symbol, quantity, price, revenue)
            else:
                order.update_status(OrderStatus.REJECTED, "持仓不足")
                logger.error(f"卖出失败: 持仓不足")

        self._update_total_value()
        self.trade_log.append(order.to_dict())
        return order.to_dict()

    def _execute_live_order(self, order: Order, action, symbol, quantity, price):
        """执行实盘订单"""
        try:
            # 记录下单频率
            self.frequency_limiter.record_order(symbol)

            # 优先使用新券商接口
            if self.broker and self.broker.is_connected():
                from brokers.base_broker import OrderSide as BrokerOrderSide
                broker_side = BrokerOrderSide.BUY if action == 'buy' else BrokerOrderSide.SELL

                result = self.broker.place_order(
                    symbol=symbol,
                    side=broker_side,
                    quantity=quantity,
                    price=price
                )

                if result.success:
                    order.entrust_no = result.entrust_no
                    order.update_status(OrderStatus.SUBMITTED)
                    order.submit_time = datetime.now()

                    # 添加到订单跟踪器
                    self.order_tracker.add_order(order)
                    self.order_persistence.save_order(order)

                    logger.info(f"下单成功: {result.order_id}, 委托号: {result.entrust_no}")

                    if config.NOTIFY_ON_TRADE and self.notification_manager:
                        self._send_trade_notification(
                            '买入' if action == 'buy' else '卖出',
                            symbol, quantity, price, quantity * price
                        )
                else:
                    order.update_status(OrderStatus.REJECTED, result.message)
                    logger.error(f"下单失败: {result.message}")

            # 回退到旧API
            elif self.broker_api:
                if action == 'buy':
                    result = self.broker_api.buy(symbol, price=price, amount=quantity)
                else:
                    result = self.broker_api.sell(symbol, price=price, amount=quantity)

                if result:
                    order.entrust_no = result.get('entrust_no', '')
                    order.update_status(OrderStatus.SUBMITTED)
                    self.order_tracker.add_order(order)
                    logger.info(f"下单成功: {result}")
                else:
                    order.update_status(OrderStatus.REJECTED, "券商拒绝订单")

            else:
                order.update_status(OrderStatus.REJECTED, "券商未连接")
                logger.error("券商API未连接")

        except Exception as e:
            logger.error(f"实盘下单失败: {e}")
            order.update_status(OrderStatus.FAILED, str(e))

            if self.notification_manager:
                self.notification_manager.send(
                    title='交易错误',
                    message=f"下单失败: {symbol} {action}\n错误: {e}",
                    level='ERROR'
                )

        self.trade_log.append(order.to_dict())
        return order.to_dict()

    def cancel_order(self, order_id: str) -> bool:
        """
        撤单

        参数:
            order_id: 订单ID

        返回:
            是否撤单成功
        """
        if self.mode == 'simulation':
            logger.info(f"模拟模式撤单: {order_id}")
            return True

        # 频率检查
        can_cancel, reason = self.frequency_limiter.can_cancel_order()
        if not can_cancel:
            logger.warning(f"撤单被拒: {reason}")
            return False

        # 获取订单
        order = self.order_tracker.get_order(order_id)
        if not order:
            logger.warning(f"订单不存在: {order_id}")
            return False

        if not order.is_active:
            logger.warning(f"订单已完结，无法撤单: {order_id}")
            return False

        try:
            # 更新状态为撤单中
            order.update_status(OrderStatus.CANCELING)

            # 执行撤单
            if self.broker and self.broker.is_connected():
                success = self.broker.cancel_order(order_id, order.entrust_no)
            elif self.broker_api:
                self.broker_api.cancel_entrust(order.entrust_no)
                success = True
            else:
                logger.error("券商未连接")
                return False

            if success:
                self.frequency_limiter.record_cancel()
                order.update_status(OrderStatus.CANCELED)
                self.order_persistence.save_order(order)
                logger.info(f"撤单成功: {order_id}")
                return True
            else:
                order.update_status(OrderStatus.SUBMITTED, "撤单失败")
                return False

        except Exception as e:
            logger.error(f"撤单失败: {e}")
            return False

    def get_order_status(self, order_id: str) -> dict:
        """
        查询订单状态

        参数:
            order_id: 订单ID

        返回:
            订单状态信息
        """
        order = self.order_tracker.get_order(order_id)
        if order:
            return order.to_dict()
        return {'error': '订单不存在'}

    def get_active_orders(self) -> list:
        """获取所有活跃订单"""
        return [o.to_dict() for o in self.order_tracker.get_active_orders()]

    def _update_total_value(self):
        """更新总资产"""
        total_value = self.account_info['cash']

        # 获取最新价格
        for symbol, position in self.positions.items():
            try:
                data = get_stock_data(symbol,
                                     start_date=(datetime.now() - pd.Timedelta(days=5)).strftime('%Y-%m-%d'),
                                     end_date=datetime.now().strftime('%Y-%m-%d'))
                current_price = data['close'].iloc[-1]
                total_value += position['quantity'] * current_price
            except:
                logger.error(f"无法获取{symbol}的最新价格")

        self.account_info['total_value'] = total_value

    def monitor(self, interval=config.MONITOR_INTERVAL):
        """
        实时监控

        参数:
            interval: 监控间隔（秒）
        """
        logger.info(f"开始实时监控，间隔: {interval}秒")
        self.is_running = True

        while self.is_running:
            try:
                # 检查是否在交易时间
                if not self._is_trading_time():
                    logger.info("非交易时间，等待...")
                    time_module.sleep(60)
                    continue

                # 更新账户信息
                self._update_total_value()
                account = self.get_account_info()

                # 打印监控信息
                logger.info("=" * 60)
                logger.info(f"监控时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                logger.info(f"总资产: {account['total_value']:,.2f}元")
                logger.info(f"可用资金: {account['cash']:,.2f}元")

                # 持仓信息
                positions = self.get_positions()
                if positions:
                    logger.info("持仓信息:")
                    for symbol, pos in positions.items():
                        # 获取当前价格
                        data = get_stock_data(symbol,
                                             start_date=(datetime.now() - pd.Timedelta(days=5)).strftime('%Y-%m-%d'),
                                             end_date=datetime.now().strftime('%Y-%m-%d'))
                        current_price = data['close'].iloc[-1]
                        position_value = pos['quantity'] * current_price
                        profit_loss = position_value - pos['cost']
                        profit_loss_pct = (profit_loss / pos['cost']) * 100

                        logger.info(f"  {symbol}: {pos['quantity']}份, "
                                  f"市值: {position_value:.2f}元, "
                                  f"盈亏: {profit_loss:.2f}元 ({profit_loss_pct:.2f}%)")

                        # 风控检查
                        # 创建模拟的broker和data对象用于风控检查
                        class MockBroker:
                            def getvalue(self):
                                return account['total_value']
                            def getcash(self):
                                return account['cash']
                            def getposition(self, data):
                                class MockPosition:
                                    def __init__(self, quantity, cost):
                                        self.size = quantity
                                        self.price = cost / quantity if quantity > 0 else 0
                                return MockPosition(pos['quantity'], pos['cost'])

                        class MockData:
                            def __init__(self, price):
                                self.close = [price]

                        mock_broker = MockBroker()
                        mock_data = MockData(current_price)
                        mock_position = mock_broker.getposition(mock_data)

                        risk_signal = self.risk_controller.check_during_trade(
                            mock_broker, mock_data, mock_position
                        )

                        if risk_signal['action'] == 'close':
                            logger.warning(f"风控信号: {risk_signal['reason']}")
                            self._show_alert(f"风控预警: {symbol}\n{risk_signal['reason']}", level='WARNING')
                            # 执行平仓
                            self.place_order(symbol, 'sell', pos['quantity'])

                        elif risk_signal['action'] == 'close_all':
                            logger.critical(f"风控信号: {risk_signal['reason']}")
                            self._show_alert(f"严重风控预警!\n{risk_signal['reason']}\n即将清仓所有持仓", level='CRITICAL')
                            # 清仓所有持仓
                            for sym, p in positions.items():
                                self.place_order(sym, 'sell', p['quantity'])
                            break

                else:
                    logger.info("当前无持仓")

                logger.info("=" * 60)

                # 等待下一次监控
                time_module.sleep(interval)

            except KeyboardInterrupt:
                logger.info("用户中断监控")
                break
            except Exception as e:
                logger.error(f"监控出错: {e}")
                time_module.sleep(interval)

        self.is_running = False
        logger.info("监控已停止")

    def _is_trading_time(self):
        """
        检查是否在交易时间

        返回:
            bool: 是否在交易时间
        """
        now = datetime.now()

        # 检查是否是工作日（周一到周五）
        if now.weekday() >= 5:
            return False

        # 检查是否在交易时段
        current_time = now.time()

        morning_start = time.fromisoformat(config.TRADING_HOURS['morning_start'])
        morning_end = time.fromisoformat(config.TRADING_HOURS['morning_end'])
        afternoon_start = time.fromisoformat(config.TRADING_HOURS['afternoon_start'])
        afternoon_end = time.fromisoformat(config.TRADING_HOURS['afternoon_end'])

        in_morning = morning_start <= current_time <= morning_end
        in_afternoon = afternoon_start <= current_time <= afternoon_end

        return in_morning or in_afternoon

    def _show_alert(self, message, level='WARNING'):
        """
        显示预警弹窗

        参数:
            message: 预警消息
            level: 预警级别 ('INFO', 'WARNING', 'ERROR', 'CRITICAL')
        """
        logger.warning(f"预警: {message}")

        # 在控制台显示预警
        print("\n" + "!" * 60)
        print("风险预警".center(60))
        print("!" * 60)
        print(message)
        print("!" * 60 + "\n")

        # 发送通知
        if self.notification_manager:
            if (level == 'WARNING' and config.NOTIFY_ON_RISK_WARNING) or \
               (level in ['ERROR', 'CRITICAL'] and config.NOTIFY_ON_RISK_CRITICAL):
                self.notification_manager.send(
                    title='量化交易风险预警',
                    message=message,
                    level=level
                )

        # 可选：使用tkinter显示GUI弹窗
        try:
            if level in ['ERROR', 'CRITICAL']:
                import tkinter as tk
                from tkinter import messagebox

                root = tk.Tk()
                root.withdraw()  # 隐藏主窗口

                if level == 'CRITICAL':
                    messagebox.showerror("严重风险预警", message)
                else:
                    messagebox.showwarning("风险预警", message)

                root.destroy()
        except ImportError:
            # tkinter未安装，跳过GUI弹窗
            pass
        except Exception as e:
            logger.debug(f"GUI弹窗显示失败: {e}")

    def _send_trade_notification(self, action, symbol, quantity, price, amount):
        """
        发送交易通知

        参数:
            action: 操作类型（'买入' 或 '卖出'）
            symbol: 股票代码
            quantity: 数量
            price: 价格
            amount: 金额
        """
        if not self.notification_manager:
            return

        # 构造通知消息
        message = f"""
**交易类型**: {action}
**股票代码**: {symbol}
**交易数量**: {quantity}份
**成交价格**: ¥{price:.2f}
**交易金额**: ¥{amount:.2f}
**交易时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

**账户状态**:
- 总资产: ¥{self.account_info['total_value']:,.2f}
- 可用资金: ¥{self.account_info['cash']:,.2f}
"""

        self.notification_manager.send(
            title=f'交易通知 - {action}{symbol}',
            message=message,
            level='INFO'
        )

    def export_trade_log(self, filename=None):
        """
        导出交易日志

        参数:
            filename: 文件名（可选）
        """
        if not self.trade_log:
            logger.warning("暂无交易记录")
            return

        df = pd.DataFrame(self.trade_log)

        if filename is None:
            filename = f'trade_log_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'

        filepath = os.path.join(config.LOGS_DIR, filename)
        df.to_csv(filepath, index=False, encoding='utf-8-sig')
        logger.info(f"交易日志已导出至: {filepath}")

        return filepath

    def stop(self):
        """停止监控"""
        self.is_running = False
        logger.info("正在停止监控...")


# ==================== 便捷函数 ====================
def start_live_trading(mode='simulation'):
    """
    便捷函数：启动实盘交易

    参数:
        mode: 交易模式

    返回:
        LiveTradingEngine: 交易引擎实例
    """
    engine = LiveTradingEngine(mode)

    # 连接券商
    if not engine.connect_broker():
        logger.error("券商连接失败")
        return None

    # 开始监控
    try:
        engine.monitor()
    except KeyboardInterrupt:
        logger.info("用户中断")
    finally:
        # 导出交易日志
        engine.export_trade_log()

    return engine


# ==================== 测试代码 ====================
if __name__ == '__main__':
    print("=" * 60)
    print("实盘适配模块测试")
    print("=" * 60)

    print("\n注意：实盘交易功能需要对接券商API")
    print("当前为模拟模式测试\n")

    # 创建交易引擎
    engine = LiveTradingEngine(mode='simulation')

    # 连接券商
    engine.connect_broker()

    # 测试下单
    print("\n测试模拟下单...")
    order1 = engine.place_order(config.SYMBOL, 'buy', 1000, 4.5)
    print(f"订单1: {order1}")

    # 查看账户信息
    print("\n账户信息:")
    account = engine.get_account_info()
    print(f"总资产: {account['total_value']:,.2f}元")
    print(f"可用资金: {account['cash']:,.2f}元")

    # 查看持仓
    print("\n持仓信息:")
    positions = engine.get_positions()
    for symbol, pos in positions.items():
        print(f"{symbol}: {pos['quantity']}份, 成本: {pos['cost']:.2f}元")

    # 测试卖出
    print("\n测试卖出...")
    order2 = engine.place_order(config.SYMBOL, 'sell', 500, 4.6)
    print(f"订单2: {order2}")

    # 导出交易日志
    print("\n导出交易日志...")
    engine.export_trade_log()

    print("\n✓ 实盘适配模块测试完成")
    print("\n提示：要启动实时监控，请运行: python live_trading.py")
    print("按Ctrl+C可以停止监控")
