"""
EasyTrader券商接口实现
增强版EasyTrader封装，支持订单状态跟踪、撤单和部分成交处理
"""

import logging
import time
import threading
from typing import Dict, List, Optional, Any
from datetime import datetime

from .base_broker import (
    BrokerInterface, BrokerType, ConnectionStatus,
    AccountInfo, Position, OrderResult, OrderSide, OrderType
)

logger = logging.getLogger(__name__)

# 尝试导入easytrader
try:
    import easytrader
    EASYTRADER_AVAILABLE = True
except ImportError:
    EASYTRADER_AVAILABLE = False
    logger.warning("easytrader未安装，EasyTraderBroker不可用")


class EasyTraderBroker(BrokerInterface):
    """
    EasyTrader券商接口实现

    支持的券商类型：
    - tdx: 通达信
    - ths: 同花顺
    - ht: 华泰
    - xq: 雪球
    """

    # 字段映射（不同券商返回的字段名可能不同）
    BALANCE_FIELD_MAP = {
        'total_assets': ['总资产', '资产', 'total_asset', 'asset'],
        'available_cash': ['可用金额', '可用余额', '可用资金', 'available', 'enable_balance'],
        'frozen_cash': ['冻结金额', '冻结资金', 'frozen'],
        'market_value': ['股票市值', '证券市值', '市值', 'market_value'],
    }

    POSITION_FIELD_MAP = {
        'symbol': ['证券代码', '股票代码', 'stock_code', 'code'],
        'name': ['证券名称', '股票名称', 'stock_name', 'name'],
        'quantity': ['股票余额', '证券数量', '持仓数量', '当前持仓', 'current_amount', 'amount'],
        'available': ['可卖余额', '可用余额', '可卖数量', 'enable_amount', 'available'],
        'cost_price': ['成本价', '买入均价', '参考成本价', 'cost_price', 'buy_price'],
        'current_price': ['当前价', '市价', '最新价', 'current_price', 'last_price'],
        'market_value': ['市值', '证券市值', 'market_value'],
        'profit_loss': ['盈亏', '浮动盈亏', 'profit', 'income_balance'],
        'profit_loss_pct': ['盈亏比例', '盈亏比', 'profit_rate'],
    }

    ORDER_STATUS_MAP = {
        '已成': 'filled',
        '全部成交': 'filled',
        '已撤': 'canceled',
        '已撤单': 'canceled',
        '部成': 'partial_filled',
        '部分成交': 'partial_filled',
        '已报': 'submitted',
        '已申报': 'submitted',
        '待报': 'pending',
        '废单': 'rejected',
        '已拒绝': 'rejected',
    }

    def __init__(self, broker_type: BrokerType = BrokerType.EASYTRADER_THS):
        super().__init__(broker_type)
        self._client = None
        self._config: Dict[str, Any] = {}
        self._poll_thread: Optional[threading.Thread] = None
        self._polling = False

    def connect(self, config: Dict[str, Any]) -> bool:
        """
        连接券商

        Args:
            config: 配置字典，包含：
                - broker_type: 券商类型 (tdx/ths/ht/xq)
                - config_file: 配置文件路径（JSON格式）
                - exe_path: 客户端路径（可选）

        Returns:
            是否连接成功
        """
        if not EASYTRADER_AVAILABLE:
            logger.error("easytrader未安装，无法连接")
            return False

        self._config = config
        self.connection_status = ConnectionStatus.CONNECTING

        try:
            broker_type = config.get('broker_type', 'ths')
            config_file = config.get('config_file')
            exe_path = config.get('exe_path')

            logger.info(f"正在连接券商: {broker_type}")

            # 创建easytrader客户端
            self._client = easytrader.use(broker_type)

            # 设置客户端路径
            if exe_path:
                self._client.exe_path = exe_path

            # 加载配置并连接
            if config_file:
                self._client.prepare(config_file)
            else:
                raise ValueError("缺少配置文件路径")

            # 验证连接（尝试获取余额）
            balance = self._client.balance
            if balance:
                self.connection_status = ConnectionStatus.CONNECTED
                self._reconnect_attempts = 0
                logger.info(f"券商连接成功: {broker_type}")
                return True
            else:
                raise Exception("无法获取账户余额")

        except Exception as e:
            logger.error(f"券商连接失败: {e}")
            self.connection_status = ConnectionStatus.ERROR
            self._client = None
            return False

    def disconnect(self) -> bool:
        """断开连接"""
        self._polling = False
        if self._poll_thread and self._poll_thread.is_alive():
            self._poll_thread.join(timeout=5)

        self._client = None
        self.connection_status = ConnectionStatus.DISCONNECTED
        logger.info("券商连接已断开")
        return True

    def is_connected(self) -> bool:
        """检查是否已连接"""
        if self._client is None:
            return False

        try:
            # 尝试获取余额来验证连接
            balance = self._client.balance
            return balance is not None
        except Exception:
            return False

    def reconnect(self) -> bool:
        """重新连接"""
        if self._reconnect_attempts >= self._max_reconnect_attempts:
            logger.error(f"重连次数已达上限: {self._max_reconnect_attempts}")
            return False

        self._reconnect_attempts += 1
        self.connection_status = ConnectionStatus.RECONNECTING
        logger.info(f"尝试重连 ({self._reconnect_attempts}/{self._max_reconnect_attempts})")

        time.sleep(self._reconnect_interval)
        return self.connect(self._config)

    def _get_field_value(self, data: Dict, field_map: List[str], default=None):
        """从数据中获取字段值（支持多种字段名）"""
        for field in field_map:
            if field in data:
                return data[field]
        return default

    def get_account_info(self) -> Optional[AccountInfo]:
        """获取账户信息"""
        if not self.is_connected():
            logger.warning("未连接券商")
            return None

        try:
            balance = self._client.balance
            if not balance:
                return None

            # 处理返回列表的情况
            if isinstance(balance, list) and len(balance) > 0:
                balance = balance[0]

            total = self._get_field_value(balance, self.BALANCE_FIELD_MAP['total_assets'], 0)
            available = self._get_field_value(balance, self.BALANCE_FIELD_MAP['available_cash'], 0)
            frozen = self._get_field_value(balance, self.BALANCE_FIELD_MAP['frozen_cash'], 0)
            market_val = self._get_field_value(balance, self.BALANCE_FIELD_MAP['market_value'], 0)

            profit_loss = total - available - frozen - market_val if total else 0
            profit_loss_pct = (profit_loss / (total - profit_loss) * 100) if total and total != profit_loss else 0

            return AccountInfo(
                total_assets=float(total),
                available_cash=float(available),
                frozen_cash=float(frozen),
                market_value=float(market_val),
                profit_loss=float(profit_loss),
                profit_loss_pct=float(profit_loss_pct),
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
            positions_data = self._client.position
            if not positions_data:
                return []

            positions = []
            for pos in positions_data:
                symbol = str(self._get_field_value(pos, self.POSITION_FIELD_MAP['symbol'], ''))
                quantity = int(self._get_field_value(pos, self.POSITION_FIELD_MAP['quantity'], 0))

                if not symbol or quantity <= 0:
                    continue

                name = self._get_field_value(pos, self.POSITION_FIELD_MAP['name'], '')
                available = int(self._get_field_value(pos, self.POSITION_FIELD_MAP['available'], quantity))
                cost_price = float(self._get_field_value(pos, self.POSITION_FIELD_MAP['cost_price'], 0))
                current_price = float(self._get_field_value(pos, self.POSITION_FIELD_MAP['current_price'], cost_price))
                market_value = float(self._get_field_value(pos, self.POSITION_FIELD_MAP['market_value'], quantity * current_price))
                profit_loss = float(self._get_field_value(pos, self.POSITION_FIELD_MAP['profit_loss'], 0))
                profit_loss_pct = float(self._get_field_value(pos, self.POSITION_FIELD_MAP['profit_loss_pct'], 0))

                positions.append(Position(
                    symbol=symbol,
                    name=name,
                    quantity=quantity,
                    available_quantity=available,
                    cost_price=cost_price,
                    current_price=current_price,
                    market_value=market_value,
                    profit_loss=profit_loss,
                    profit_loss_pct=profit_loss_pct
                ))

            return positions

        except Exception as e:
            logger.error(f"获取持仓失败: {e}")
            return []

    def get_position(self, symbol: str) -> Optional[Position]:
        """获取指定标的持仓"""
        positions = self.get_positions()
        for pos in positions:
            if pos.symbol == symbol:
                return pos
        return None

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
                message="未连接券商"
            )

        try:
            import uuid
            order_id = str(uuid.uuid4())

            logger.info(f"下单: {side.value} {symbol} {quantity}股 @ {price}")

            if side == OrderSide.BUY:
                if order_type == OrderType.MARKET:
                    result = self._client.market_buy(symbol, quantity)
                else:
                    result = self._client.buy(symbol, price, quantity)
            else:
                if order_type == OrderType.MARKET:
                    result = self._client.market_sell(symbol, quantity)
                else:
                    result = self._client.sell(symbol, price, quantity)

            # 解析返回结果
            entrust_no = ""
            if isinstance(result, dict):
                entrust_no = str(result.get('entrust_no', result.get('委托编号', '')))
            elif isinstance(result, (str, int)):
                entrust_no = str(result)

            if entrust_no:
                logger.info(f"下单成功: {order_id}, 委托编号: {entrust_no}")
                return OrderResult(
                    success=True,
                    order_id=order_id,
                    entrust_no=entrust_no,
                    message="下单成功"
                )
            else:
                return OrderResult(
                    success=False,
                    order_id=order_id,
                    message=f"下单失败: {result}"
                )

        except Exception as e:
            logger.error(f"下单异常: {e}")
            return OrderResult(
                success=False,
                order_id="",
                message=str(e)
            )

    def cancel_order(self, order_id: str, entrust_no: str = "") -> bool:
        """撤单"""
        if not self.is_connected():
            logger.warning("未连接券商，无法撤单")
            return False

        try:
            # easytrader使用委托编号撤单
            cancel_no = entrust_no or order_id
            logger.info(f"撤单: {cancel_no}")

            result = self._client.cancel_entrust(cancel_no)
            logger.info(f"撤单结果: {result}")
            return True

        except Exception as e:
            logger.error(f"撤单失败: {e}")
            return False

    def get_today_orders(self) -> List[Dict]:
        """获取当日委托"""
        if not self.is_connected():
            return []

        try:
            orders = self._client.today_entrusts
            return orders if orders else []
        except Exception as e:
            logger.error(f"获取当日委托失败: {e}")
            return []

    def get_today_trades(self) -> List[Dict]:
        """获取当日成交"""
        if not self.is_connected():
            return []

        try:
            trades = self._client.today_trades
            return trades if trades else []
        except Exception as e:
            logger.error(f"获取当日成交失败: {e}")
            return []

    def query_order_status(self, order_id: str, entrust_no: str = "") -> Optional[Dict]:
        """查询订单状态"""
        if not self.is_connected():
            return None

        try:
            orders = self.get_today_orders()
            search_no = entrust_no or order_id

            for order in orders:
                order_entrust = str(order.get('委托编号', order.get('entrust_no', '')))
                if order_entrust == search_no:
                    # 解析状态
                    status_str = order.get('委托状态', order.get('status', ''))
                    status = self.ORDER_STATUS_MAP.get(status_str, 'unknown')

                    return {
                        'entrust_no': order_entrust,
                        'status': status,
                        'status_text': status_str,
                        'symbol': order.get('证券代码', order.get('stock_code', '')),
                        'side': 'buy' if '买' in order.get('操作', order.get('bs', '')) else 'sell',
                        'quantity': order.get('委托数量', order.get('entrust_amount', 0)),
                        'price': order.get('委托价格', order.get('entrust_price', 0)),
                        'filled_quantity': order.get('成交数量', order.get('business_amount', 0)),
                        'filled_price': order.get('成交均价', order.get('business_price', 0)),
                        'raw': order
                    }

            return None

        except Exception as e:
            logger.error(f"查询订单状态失败: {e}")
            return None

    def wait_order_finish(
        self,
        order_id: str,
        entrust_no: str,
        timeout: int = 60,
        poll_interval: float = 3.0,
        callback=None
    ) -> Optional[Dict]:
        """
        等待订单完成

        Args:
            order_id: 订单ID
            entrust_no: 委托编号
            timeout: 超时时间（秒）
            poll_interval: 轮询间隔（秒）
            callback: 状态变化回调函数

        Returns:
            最终订单状态
        """
        start_time = time.time()
        last_status = None

        while time.time() - start_time < timeout:
            status = self.query_order_status(order_id, entrust_no)

            if status:
                current_status = status.get('status')

                # 状态变化时触发回调
                if callback and current_status != last_status:
                    callback(status)
                    last_status = current_status

                # 检查是否完成
                if current_status in ['filled', 'canceled', 'rejected']:
                    logger.info(f"订单完成: {entrust_no} -> {current_status}")
                    return status

            time.sleep(poll_interval)

        logger.warning(f"订单等待超时: {entrust_no}")
        return self.query_order_status(order_id, entrust_no)

    def start_order_polling(
        self,
        poll_interval: float = 3.0,
        on_order_update=None,
        on_trade=None
    ):
        """
        启动订单状态轮询

        Args:
            poll_interval: 轮询间隔
            on_order_update: 订单更新回调
            on_trade: 成交回调
        """
        if self._polling:
            logger.warning("轮询已在运行")
            return

        self._polling = True
        self._poll_thread = threading.Thread(
            target=self._poll_loop,
            args=(poll_interval, on_order_update, on_trade),
            daemon=True
        )
        self._poll_thread.start()
        logger.info("订单轮询已启动")

    def stop_order_polling(self):
        """停止订单状态轮询"""
        self._polling = False
        if self._poll_thread:
            self._poll_thread.join(timeout=5)
        logger.info("订单轮询已停止")

    def _poll_loop(self, interval: float, on_order_update, on_trade):
        """轮询循环"""
        last_orders = {}
        last_trades = set()

        while self._polling:
            try:
                # 检查订单变化
                current_orders = {
                    str(o.get('委托编号', o.get('entrust_no', ''))): o
                    for o in self.get_today_orders()
                }

                for entrust_no, order in current_orders.items():
                    if entrust_no not in last_orders:
                        # 新订单
                        if on_order_update:
                            on_order_update(order, 'new')
                    elif order != last_orders.get(entrust_no):
                        # 订单更新
                        if on_order_update:
                            on_order_update(order, 'update')

                last_orders = current_orders

                # 检查成交
                current_trades = self.get_today_trades()
                for trade in current_trades:
                    trade_id = f"{trade.get('成交编号', trade.get('business_id', ''))}_{trade.get('成交时间', '')}"
                    if trade_id not in last_trades:
                        last_trades.add(trade_id)
                        if on_trade:
                            on_trade(trade)

            except Exception as e:
                logger.error(f"轮询异常: {e}")

            time.sleep(interval)
