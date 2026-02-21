"""
QMT/XtQuant券商接口实现
支持MiniQMT和XtQuant两种接入方式
"""

import logging
import time
import threading
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime
from enum import Enum

from .base_broker import (
    BrokerInterface, BrokerType, ConnectionStatus,
    AccountInfo, Position, OrderResult, OrderSide, OrderType
)

logger = logging.getLogger(__name__)

# 尝试导入xtquant
try:
    from xtquant import xttrader
    from xtquant import xtdata
    from xtquant.xttrader import XtQuantTrader
    from xtquant.xttype import StockAccount
    XTQUANT_AVAILABLE = True
except ImportError:
    XTQUANT_AVAILABLE = False
    logger.warning("xtquant未安装，QMTBroker不可用。安装命令: pip install xtquant")


class QMTOrderType(Enum):
    """QMT订单类型"""
    LIMIT = 11              # 限价单
    MARKET_SH_5 = 42        # 上海最优五档即时成交
    MARKET_SZ_5 = 43        # 深圳最优五档即时成交
    MARKET_SH_BEST = 44     # 上海最优价
    MARKET_SZ_BEST = 45     # 深圳最优价


class QMTBroker(BrokerInterface):
    """
    QMT/XtQuant券商接口实现

    支持功能：
    - 连接MiniQMT或XtQuant
    - 账户查询、持仓查询
    - 下单、撤单
    - 订单回调处理
    - 断线重连
    """

    # QMT订单状态映射
    ORDER_STATUS_MAP = {
        48: 'pending',          # 未报
        49: 'pending',          # 待报
        50: 'submitted',        # 已报
        51: 'submitted',        # 已报待撤
        52: 'partial_filled',   # 部成待撤
        53: 'partial_filled',   # 部分成交
        54: 'canceled',         # 已撤
        55: 'canceled',         # 部撤
        56: 'filled',           # 已成
        57: 'rejected',         # 废单
    }

    def __init__(self):
        super().__init__(BrokerType.QMT)
        self._trader: Optional['XtQuantTrader'] = None
        self._account: Optional['StockAccount'] = None
        self._config: Dict[str, Any] = {}
        self._callback_handler = None
        self._connected_event = threading.Event()
        self._order_callbacks: Dict[int, Callable] = {}  # order_id -> callback

    def connect(self, config: Dict[str, Any]) -> bool:
        """
        连接QMT

        Args:
            config: 配置字典，包含：
                - path: MiniQMT路径或XtQuant连接路径
                - account_id: 资金账号
                - account_type: 账户类型 (STOCK/CREDIT)
                - session_id: 会话ID（可选）

        Returns:
            是否连接成功
        """
        if not XTQUANT_AVAILABLE:
            logger.error("xtquant未安装，无法连接QMT")
            return False

        self._config = config
        self.connection_status = ConnectionStatus.CONNECTING

        try:
            path = config.get('path', '')
            account_id = config.get('account_id', '')
            session_id = config.get('session_id', int(time.time()))

            if not path or not account_id:
                raise ValueError("缺少必要配置: path 或 account_id")

            logger.info(f"正在连接QMT: {path}")

            # 创建交易对象
            self._trader = XtQuantTrader(path, session_id)

            # 创建账户对象
            account_type = config.get('account_type', 'STOCK')
            self._account = StockAccount(account_id, account_type)

            # 设置回调
            self._setup_callbacks()

            # 启动交易线程
            self._trader.start()

            # 连接服务器
            connect_result = self._trader.connect()
            if connect_result != 0:
                raise Exception(f"连接失败，错误码: {connect_result}")

            # 等待连接完成
            if not self._connected_event.wait(timeout=10):
                raise Exception("连接超时")

            # 订阅账户
            subscribe_result = self._trader.subscribe(self._account)
            if subscribe_result != 0:
                raise Exception(f"订阅账户失败，错误码: {subscribe_result}")

            self.connection_status = ConnectionStatus.CONNECTED
            self._reconnect_attempts = 0
            logger.info("QMT连接成功")
            return True

        except Exception as e:
            logger.error(f"QMT连接失败: {e}")
            self.connection_status = ConnectionStatus.ERROR
            self._cleanup()
            return False

    def _setup_callbacks(self):
        """设置QMT回调"""
        if not self._trader:
            return

        class CallbackHandler:
            def __init__(self, broker: 'QMTBroker'):
                self.broker = broker

            def on_connected(self):
                logger.info("QMT已连接")
                self.broker._connected_event.set()
                self.broker.connection_status = ConnectionStatus.CONNECTED

            def on_disconnected(self):
                logger.warning("QMT连接断开")
                self.broker._connected_event.clear()
                self.broker.connection_status = ConnectionStatus.DISCONNECTED
                if self.broker._on_disconnect_callback:
                    self.broker._on_disconnect_callback()
                # 尝试重连
                self.broker._auto_reconnect()

            def on_stock_order(self, order):
                """订单状态回调"""
                logger.info(f"订单回调: {order.order_id} 状态={order.order_status}")
                if self.broker._on_order_callback:
                    self.broker._on_order_callback(self.broker._convert_order(order))

            def on_stock_trade(self, trade):
                """成交回调"""
                logger.info(f"成交回调: {trade.order_id} 成交={trade.traded_volume}@{trade.traded_price}")
                if self.broker._on_trade_callback:
                    self.broker._on_trade_callback(self.broker._convert_trade(trade))

            def on_order_error(self, order, error_msg):
                """订单错误回调"""
                logger.error(f"订单错误: {order.order_id} {error_msg}")

            def on_cancel_error(self, order, error_msg):
                """撤单错误回调"""
                logger.error(f"撤单错误: {order.order_id} {error_msg}")

        self._callback_handler = CallbackHandler(self)
        self._trader.register_callback(self._callback_handler)

    def _cleanup(self):
        """清理资源"""
        if self._trader:
            try:
                self._trader.stop()
            except:
                pass
        self._trader = None
        self._account = None
        self._connected_event.clear()

    def _auto_reconnect(self):
        """自动重连"""
        if self._reconnect_attempts >= self._max_reconnect_attempts:
            logger.error("QMT重连次数已达上限")
            return

        def reconnect_task():
            time.sleep(self._reconnect_interval)
            self.reconnect()

        threading.Thread(target=reconnect_task, daemon=True).start()

    def disconnect(self) -> bool:
        """断开连接"""
        try:
            if self._trader:
                self._trader.stop()
            self._cleanup()
            self.connection_status = ConnectionStatus.DISCONNECTED
            logger.info("QMT连接已断开")
            return True
        except Exception as e:
            logger.error(f"断开连接失败: {e}")
            return False

    def is_connected(self) -> bool:
        """检查是否已连接"""
        return (
            self._trader is not None and
            self._connected_event.is_set() and
            self.connection_status == ConnectionStatus.CONNECTED
        )

    def reconnect(self) -> bool:
        """重新连接"""
        if self._reconnect_attempts >= self._max_reconnect_attempts:
            logger.error(f"重连次数已达上限: {self._max_reconnect_attempts}")
            return False

        self._reconnect_attempts += 1
        self.connection_status = ConnectionStatus.RECONNECTING
        logger.info(f"QMT尝试重连 ({self._reconnect_attempts}/{self._max_reconnect_attempts})")

        self._cleanup()
        time.sleep(self._reconnect_interval)
        return self.connect(self._config)

    def get_account_info(self) -> Optional[AccountInfo]:
        """获取账户信息"""
        if not self.is_connected():
            logger.warning("QMT未连接")
            return None

        try:
            asset = self._trader.query_stock_asset(self._account)
            if not asset:
                return None

            return AccountInfo(
                total_assets=asset.total_asset,
                available_cash=asset.cash,
                frozen_cash=asset.frozen_cash,
                market_value=asset.market_value,
                profit_loss=asset.total_asset - asset.total_cost if hasattr(asset, 'total_cost') else 0,
                profit_loss_pct=0,  # 需要计算
                update_time=datetime.now()
            )

        except Exception as e:
            logger.error(f"获取账户信息失败: {e}")
            return None

    def get_positions(self) -> List[Position]:
        """获取持仓列表"""
        if not self.is_connected():
            return []

        try:
            positions = self._trader.query_stock_positions(self._account)
            if not positions:
                return []

            result = []
            for pos in positions:
                if pos.volume > 0:  # 只返回有持仓的
                    result.append(Position(
                        symbol=pos.stock_code,
                        name=self._get_stock_name(pos.stock_code),
                        quantity=pos.volume,
                        available_quantity=pos.can_use_volume,
                        cost_price=pos.avg_price,
                        current_price=pos.market_value / pos.volume if pos.volume > 0 else 0,
                        market_value=pos.market_value,
                        profit_loss=pos.market_value - pos.avg_price * pos.volume,
                        profit_loss_pct=(pos.market_value / (pos.avg_price * pos.volume) - 1) * 100 if pos.avg_price > 0 else 0
                    ))

            return result

        except Exception as e:
            logger.error(f"获取持仓失败: {e}")
            return []

    def get_position(self, symbol: str) -> Optional[Position]:
        """获取指定标的持仓"""
        positions = self.get_positions()
        for pos in positions:
            if pos.symbol == symbol or pos.symbol.endswith(symbol):
                return pos
        return None

    def _get_stock_name(self, stock_code: str) -> str:
        """获取股票名称"""
        try:
            if XTQUANT_AVAILABLE:
                info = xtdata.get_instrument_detail(stock_code)
                if info:
                    return info.get('InstrumentName', stock_code)
        except:
            pass
        return stock_code

    def _format_stock_code(self, symbol: str) -> str:
        """格式化股票代码为QMT格式"""
        # QMT格式: 600000.SH, 000001.SZ
        if '.' in symbol:
            return symbol

        if symbol.startswith('6'):
            return f"{symbol}.SH"
        elif symbol.startswith(('0', '3')):
            return f"{symbol}.SZ"
        elif symbol.startswith('5'):  # ETF
            return f"{symbol}.SH"
        elif symbol.startswith('1'):  # 深圳ETF
            return f"{symbol}.SZ"
        else:
            return symbol

    def place_order(
        self,
        symbol: str,
        side: OrderSide,
        quantity: int,
        price: float,
        order_type: OrderType = OrderType.LIMIT
    ) -> OrderResult:
        """下单"""
        if not self.is_connected():
            return OrderResult(
                success=False,
                order_id="",
                message="QMT未连接"
            )

        try:
            stock_code = self._format_stock_code(symbol)

            # 确定买卖方向
            if side == OrderSide.BUY:
                direction = xttrader.STOCK_BUY
            else:
                direction = xttrader.STOCK_SELL

            # 确定订单类型
            if order_type == OrderType.MARKET:
                # 根据市场选择市价单类型
                if stock_code.endswith('.SH'):
                    price_type = QMTOrderType.MARKET_SH_5.value
                else:
                    price_type = QMTOrderType.MARKET_SZ_5.value
            else:
                price_type = QMTOrderType.LIMIT.value

            logger.info(f"QMT下单: {stock_code} {side.value} {quantity}股 @ {price}")

            # 下单
            order_id = self._trader.order_stock(
                self._account,
                stock_code,
                direction,
                quantity,
                price_type,
                price
            )

            if order_id > 0:
                return OrderResult(
                    success=True,
                    order_id=str(order_id),
                    message="下单成功",
                    entrust_no=str(order_id)
                )
            else:
                return OrderResult(
                    success=False,
                    order_id="",
                    message=f"下单失败，错误码: {order_id}"
                )

        except Exception as e:
            logger.error(f"QMT下单异常: {e}")
            return OrderResult(
                success=False,
                order_id="",
                message=str(e)
            )

    def cancel_order(self, order_id: str, entrust_no: str = "") -> bool:
        """撤单"""
        if not self.is_connected():
            logger.warning("QMT未连接")
            return False

        try:
            oid = int(entrust_no or order_id)
            result = self._trader.cancel_order_stock(self._account, oid)
            success = result == 0
            if success:
                logger.info(f"撤单成功: {oid}")
            else:
                logger.warning(f"撤单失败: {oid}, 错误码: {result}")
            return success

        except Exception as e:
            logger.error(f"撤单异常: {e}")
            return False

    def get_today_orders(self) -> List[Dict]:
        """获取当日委托"""
        if not self.is_connected():
            return []

        try:
            orders = self._trader.query_stock_orders(self._account)
            if not orders:
                return []

            result = []
            for order in orders:
                result.append(self._convert_order(order))

            return result

        except Exception as e:
            logger.error(f"获取当日委托失败: {e}")
            return []

    def get_today_trades(self) -> List[Dict]:
        """获取当日成交"""
        if not self.is_connected():
            return []

        try:
            trades = self._trader.query_stock_trades(self._account)
            if not trades:
                return []

            result = []
            for trade in trades:
                result.append(self._convert_trade(trade))

            return result

        except Exception as e:
            logger.error(f"获取当日成交失败: {e}")
            return []

    def query_order_status(self, order_id: str, entrust_no: str = "") -> Optional[Dict]:
        """查询订单状态"""
        orders = self.get_today_orders()
        target_id = entrust_no or order_id

        for order in orders:
            if str(order.get('entrust_no')) == target_id or str(order.get('order_id')) == target_id:
                return order

        return None

    def _convert_order(self, order) -> Dict:
        """转换QMT订单对象为字典"""
        status_code = getattr(order, 'order_status', 0)
        status = self.ORDER_STATUS_MAP.get(status_code, 'unknown')

        return {
            'order_id': str(order.order_id),
            'entrust_no': str(order.order_id),
            'symbol': order.stock_code,
            'side': 'buy' if order.order_type == xttrader.STOCK_BUY else 'sell',
            'quantity': order.order_volume,
            'price': order.price,
            'status': status,
            'filled_quantity': order.traded_volume,
            'filled_price': order.traded_price,
            'create_time': datetime.now().isoformat(),
            'message': getattr(order, 'status_msg', '')
        }

    def _convert_trade(self, trade) -> Dict:
        """转换QMT成交对象为字典"""
        return {
            'trade_id': str(trade.traded_id),
            'order_id': str(trade.order_id),
            'symbol': trade.stock_code,
            'side': 'buy' if trade.order_type == xttrader.STOCK_BUY else 'sell',
            'quantity': trade.traded_volume,
            'price': trade.traded_price,
            'amount': trade.traded_volume * trade.traded_price,
            'trade_time': datetime.now().isoformat()
        }

    # 额外的QMT特有方法
    def query_credit_detail(self) -> Optional[Dict]:
        """查询信用账户详情（融资融券）"""
        if not self.is_connected():
            return None

        try:
            if hasattr(self._trader, 'query_credit_detail'):
                return self._trader.query_credit_detail(self._account)
        except Exception as e:
            logger.error(f"查询信用账户失败: {e}")

        return None

    def get_quote(self, symbol: str) -> Optional[Dict]:
        """获取实时行情"""
        try:
            if XTQUANT_AVAILABLE:
                stock_code = self._format_stock_code(symbol)
                data = xtdata.get_full_tick([stock_code])
                if data and stock_code in data:
                    tick = data[stock_code]
                    return {
                        'symbol': symbol,
                        'last_price': tick.get('lastPrice', 0),
                        'open': tick.get('open', 0),
                        'high': tick.get('high', 0),
                        'low': tick.get('low', 0),
                        'volume': tick.get('volume', 0),
                        'amount': tick.get('amount', 0),
                        'bid_price': tick.get('bidPrice', [0])[0] if tick.get('bidPrice') else 0,
                        'ask_price': tick.get('askPrice', [0])[0] if tick.get('askPrice') else 0,
                    }
        except Exception as e:
            logger.error(f"获取行情失败: {e}")

        return None
