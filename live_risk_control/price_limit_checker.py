"""
涨跌停检测器
检测股票是否处于涨跌停状态，防止无效下单
"""

import logging
from typing import Dict, Optional, Tuple
from datetime import datetime, date
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class PriceLimitStatus(Enum):
    """涨跌停状态"""
    NORMAL = "normal"           # 正常
    LIMIT_UP = "limit_up"       # 涨停
    LIMIT_DOWN = "limit_down"   # 跌停
    SUSPENDED = "suspended"     # 停牌
    UNKNOWN = "unknown"         # 未知


@dataclass
class PriceLimitInfo:
    """涨跌停信息"""
    symbol: str
    status: PriceLimitStatus
    current_price: float = 0
    limit_up_price: float = 0
    limit_down_price: float = 0
    pre_close: float = 0
    update_time: datetime = None

    @property
    def can_buy(self) -> bool:
        """是否可以买入"""
        return self.status not in [PriceLimitStatus.LIMIT_UP, PriceLimitStatus.SUSPENDED]

    @property
    def can_sell(self) -> bool:
        """是否可以卖出"""
        return self.status not in [PriceLimitStatus.LIMIT_DOWN, PriceLimitStatus.SUSPENDED]


class PriceLimitChecker:
    """
    涨跌停检测器

    功能：
    1. 计算涨跌停价格
    2. 检测当前是否涨跌停
    3. 验证委托价格是否有效
    4. 支持不同板块的涨跌幅限制
    """

    # 不同板块的涨跌幅限制
    LIMIT_RATIOS = {
        'main': 0.10,       # 主板 10%
        'gem': 0.20,        # 创业板 20%
        'star': 0.20,       # 科创板 20%
        'bse': 0.30,        # 北交所 30%
        'st': 0.05,         # ST股票 5%
        'etf': 0.10,        # ETF 10%
    }

    def __init__(self):
        """初始化涨跌停检测器"""
        # 价格缓存
        self._price_cache: Dict[str, PriceLimitInfo] = {}
        self._cache_date: date = None

        # 获取行情的回调函数
        self._quote_func = None

    def set_quote_function(self, func):
        """
        设置行情获取函数

        Args:
            func: 函数签名 func(symbol) -> dict
                  返回字典包含: current_price, pre_close
        """
        self._quote_func = func

    def _get_board_type(self, symbol: str) -> str:
        """
        根据代码判断板块类型

        Args:
            symbol: 证券代码

        Returns:
            板块类型
        """
        if not symbol:
            return 'main'

        # 去除可能的市场前缀
        code = symbol.replace('SH', '').replace('SZ', '').replace('.', '')

        # 科创板: 688xxx
        if code.startswith('688'):
            return 'star'

        # 创业板: 300xxx, 301xxx
        if code.startswith('300') or code.startswith('301'):
            return 'gem'

        # 北交所: 8xxxxx, 43xxxx, 83xxxx
        if code.startswith('8') or code.startswith('43') or code.startswith('83'):
            return 'bse'

        # ETF: 51xxxx, 15xxxx, 56xxxx, 58xxxx
        if code.startswith('51') or code.startswith('15') or code.startswith('56') or code.startswith('58'):
            return 'etf'

        # 默认主板
        return 'main'

    def _is_st_stock(self, name: str = None) -> bool:
        """判断是否为ST股票"""
        if name and ('ST' in name.upper() or '*ST' in name.upper()):
            return True
        return False

    def get_limit_ratio(self, symbol: str, name: str = None) -> float:
        """
        获取涨跌幅限制比例

        Args:
            symbol: 证券代码
            name: 证券名称（用于判断ST）

        Returns:
            涨跌幅限制比例
        """
        if self._is_st_stock(name):
            return self.LIMIT_RATIOS['st']

        board_type = self._get_board_type(symbol)
        return self.LIMIT_RATIOS.get(board_type, 0.10)

    def calculate_limit_prices(
        self,
        pre_close: float,
        symbol: str,
        name: str = None
    ) -> Tuple[float, float]:
        """
        计算涨跌停价格

        Args:
            pre_close: 昨收价
            symbol: 证券代码
            name: 证券名称

        Returns:
            (涨停价, 跌停价)
        """
        ratio = self.get_limit_ratio(symbol, name)

        # 涨停价 = 昨收 * (1 + 涨幅限制)，四舍五入到分
        limit_up = round(pre_close * (1 + ratio), 2)

        # 跌停价 = 昨收 * (1 - 跌幅限制)，四舍五入到分
        limit_down = round(pre_close * (1 - ratio), 2)

        return limit_up, limit_down

    def check_price_limit(
        self,
        symbol: str,
        current_price: float = None,
        pre_close: float = None,
        name: str = None
    ) -> PriceLimitInfo:
        """
        检测涨跌停状态

        Args:
            symbol: 证券代码
            current_price: 当前价格（可选）
            pre_close: 昨收价（可选）
            name: 证券名称（可选）

        Returns:
            涨跌停信息
        """
        # 检查缓存是否过期（跨日清除）
        today = date.today()
        if self._cache_date != today:
            self._price_cache.clear()
            self._cache_date = today

        # 如果没有提供价格，尝试从回调获取
        if (current_price is None or pre_close is None) and self._quote_func:
            try:
                quote = self._quote_func(symbol)
                if quote:
                    current_price = current_price or quote.get('current_price')
                    pre_close = pre_close or quote.get('pre_close')
            except Exception as e:
                logger.warning(f"获取行情失败: {symbol} {e}")

        # 如果仍然没有价格数据
        if current_price is None or pre_close is None:
            return PriceLimitInfo(
                symbol=symbol,
                status=PriceLimitStatus.UNKNOWN,
                update_time=datetime.now()
            )

        # 计算涨跌停价
        limit_up, limit_down = self.calculate_limit_prices(pre_close, symbol, name)

        # 判断状态
        # 使用小的容差来比较浮点数
        tolerance = 0.001

        if current_price >= limit_up - tolerance:
            status = PriceLimitStatus.LIMIT_UP
        elif current_price <= limit_down + tolerance:
            status = PriceLimitStatus.LIMIT_DOWN
        else:
            status = PriceLimitStatus.NORMAL

        info = PriceLimitInfo(
            symbol=symbol,
            status=status,
            current_price=current_price,
            limit_up_price=limit_up,
            limit_down_price=limit_down,
            pre_close=pre_close,
            update_time=datetime.now()
        )

        # 更新缓存
        self._price_cache[symbol] = info

        return info

    def validate_order_price(
        self,
        symbol: str,
        price: float,
        side: str,
        pre_close: float = None,
        name: str = None
    ) -> Tuple[bool, str]:
        """
        验证委托价格是否有效

        Args:
            symbol: 证券代码
            price: 委托价格
            side: 买卖方向 ('buy' / 'sell')
            pre_close: 昨收价
            name: 证券名称

        Returns:
            (is_valid, reason): 是否有效，无效原因
        """
        if pre_close is None:
            # 尝试从缓存或回调获取
            if symbol in self._price_cache:
                pre_close = self._price_cache[symbol].pre_close
            elif self._quote_func:
                try:
                    quote = self._quote_func(symbol)
                    pre_close = quote.get('pre_close') if quote else None
                except:
                    pass

        if pre_close is None:
            return True, ""  # 无法验证，放行

        limit_up, limit_down = self.calculate_limit_prices(pre_close, symbol, name)

        # 检查价格是否在有效范围内
        if price > limit_up:
            return False, f"委托价格{price}超过涨停价{limit_up}"

        if price < limit_down:
            return False, f"委托价格{price}低于跌停价{limit_down}"

        # 检查涨跌停时的买卖限制
        info = self.check_price_limit(symbol, price, pre_close, name)

        if side == 'buy' and info.status == PriceLimitStatus.LIMIT_UP:
            # 涨停时买入，价格必须等于涨停价
            if abs(price - limit_up) > 0.001:
                return False, f"涨停状态下买入价格必须为涨停价{limit_up}"

        if side == 'sell' and info.status == PriceLimitStatus.LIMIT_DOWN:
            # 跌停时卖出，价格必须等于跌停价
            if abs(price - limit_down) > 0.001:
                return False, f"跌停状态下卖出价格必须为跌停价{limit_down}"

        return True, ""

    def can_trade(
        self,
        symbol: str,
        side: str,
        current_price: float = None,
        pre_close: float = None
    ) -> Tuple[bool, str]:
        """
        检查是否可以交易

        Args:
            symbol: 证券代码
            side: 买卖方向
            current_price: 当前价格
            pre_close: 昨收价

        Returns:
            (can_trade, reason): 是否可以交易，不可交易原因
        """
        info = self.check_price_limit(symbol, current_price, pre_close)

        if info.status == PriceLimitStatus.SUSPENDED:
            return False, f"{symbol}已停牌"

        if side == 'buy' and info.status == PriceLimitStatus.LIMIT_UP:
            return False, f"{symbol}已涨停，买入可能无法成交"

        if side == 'sell' and info.status == PriceLimitStatus.LIMIT_DOWN:
            return False, f"{symbol}已跌停，卖出可能无法成交"

        return True, ""

    def get_cached_info(self, symbol: str) -> Optional[PriceLimitInfo]:
        """获取缓存的涨跌停信息"""
        return self._price_cache.get(symbol)

    def clear_cache(self):
        """清除缓存"""
        self._price_cache.clear()

    def get_statistics(self) -> Dict:
        """获取统计信息"""
        limit_up_count = sum(
            1 for info in self._price_cache.values()
            if info.status == PriceLimitStatus.LIMIT_UP
        )
        limit_down_count = sum(
            1 for info in self._price_cache.values()
            if info.status == PriceLimitStatus.LIMIT_DOWN
        )

        return {
            'cached_symbols': len(self._price_cache),
            'limit_up_count': limit_up_count,
            'limit_down_count': limit_down_count,
            'cache_date': self._cache_date.isoformat() if self._cache_date else None
        }
