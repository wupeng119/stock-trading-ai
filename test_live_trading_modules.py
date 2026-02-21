"""
实盘交易模块单元测试
测试新创建的券商接口、订单管理和实盘风控模块
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import unittest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch


class TestOrderModule(unittest.TestCase):
    """订单模块测试"""

    def test_order_creation(self):
        """测试订单创建"""
        from order_management import Order, OrderStatus, OrderSide, OrderType

        order = Order(
            symbol='510300',
            side=OrderSide.BUY,
            quantity=1000,
            price=4.5
        )

        self.assertEqual(order.symbol, '510300')
        self.assertEqual(order.side, OrderSide.BUY)
        self.assertEqual(order.quantity, 1000)
        self.assertEqual(order.price, 4.5)
        self.assertEqual(order.status, OrderStatus.PENDING)
        self.assertTrue(order.is_active)
        self.assertFalse(order.is_finished)

    def test_order_status_update(self):
        """测试订单状态更新"""
        from order_management import Order, OrderStatus, OrderSide

        order = Order(symbol='510300', side=OrderSide.BUY, quantity=1000, price=4.5)
        order.update_status(OrderStatus.SUBMITTED, "已提交")

        self.assertEqual(order.status, OrderStatus.SUBMITTED)
        self.assertEqual(order.message, "已提交")
        self.assertIsNotNone(order.update_time)

    def test_order_fill(self):
        """测试订单成交"""
        from order_management import Order, OrderStatus, OrderSide

        order = Order(symbol='510300', side=OrderSide.BUY, quantity=1000, price=4.5)
        order.update_fill(1000, 4.48)

        self.assertEqual(order.status, OrderStatus.FILLED)
        self.assertEqual(order.filled_quantity, 1000)
        self.assertEqual(order.filled_price, 4.48)
        self.assertEqual(order.filled_amount, 4480)
        self.assertTrue(order.is_finished)

    def test_order_partial_fill(self):
        """测试部分成交"""
        from order_management import Order, OrderStatus, OrderSide

        order = Order(symbol='510300', side=OrderSide.BUY, quantity=1000, price=4.5)
        order.update_fill(500, 4.48)

        self.assertEqual(order.status, OrderStatus.PARTIAL_FILLED)
        self.assertEqual(order.filled_quantity, 500)
        self.assertEqual(order.unfilled_quantity, 500)

    def test_order_serialization(self):
        """测试订单序列化"""
        from order_management import Order, OrderSide

        order = Order(symbol='510300', side=OrderSide.BUY, quantity=1000, price=4.5)
        order_dict = order.to_dict()

        self.assertEqual(order_dict['symbol'], '510300')
        self.assertEqual(order_dict['side'], 'buy')
        self.assertEqual(order_dict['quantity'], 1000)

        # 反序列化
        restored = Order.from_dict(order_dict)
        self.assertEqual(restored.symbol, order.symbol)
        self.assertEqual(restored.side, order.side)


class TestOrderTracker(unittest.TestCase):
    """订单跟踪器测试"""

    def test_add_order(self):
        """测试添加订单"""
        from order_management import OrderTracker, Order, OrderSide

        tracker = OrderTracker()
        order = Order(symbol='510300', side=OrderSide.BUY, quantity=1000, price=4.5)

        result = tracker.add_order(order)
        self.assertTrue(result)

        retrieved = tracker.get_order(order.order_id)
        self.assertEqual(retrieved.symbol, '510300')

    def test_active_orders(self):
        """测试活跃订单列表"""
        from order_management import OrderTracker, Order, OrderSide, OrderStatus

        tracker = OrderTracker()

        order1 = Order(symbol='510300', side=OrderSide.BUY, quantity=1000, price=4.5)
        order2 = Order(symbol='510050', side=OrderSide.SELL, quantity=500, price=3.2)

        tracker.add_order(order1)
        tracker.add_order(order2)

        active = tracker.get_active_orders()
        self.assertEqual(len(active), 2)

        # 完成一个订单
        tracker.update_order_status(order1.order_id, OrderStatus.FILLED, 1000, 4.5)
        active = tracker.get_active_orders()
        self.assertEqual(len(active), 1)


class TestFrequencyLimiter(unittest.TestCase):
    """频率限制器测试"""

    def test_order_frequency(self):
        """测试下单频率限制"""
        from live_risk_control import FrequencyLimiter

        limiter = FrequencyLimiter()

        # 第一次下单应该通过
        can_order, reason = limiter.can_place_order('510300')
        self.assertTrue(can_order)
        limiter.record_order('510300')

        # 第二次下单应该通过
        can_order, reason = limiter.can_place_order('510300')
        self.assertTrue(can_order)
        limiter.record_order('510300')

        # 第三次下单应该被限制（每秒最多2次）
        can_order, reason = limiter.can_place_order('510300')
        self.assertFalse(can_order)
        self.assertIn('频率限制', reason)

    def test_cancel_frequency(self):
        """测试撤单频率限制"""
        from live_risk_control import FrequencyLimiter

        limiter = FrequencyLimiter()

        # 连续撤单
        for i in range(10):
            can_cancel, _ = limiter.can_cancel_order()
            self.assertTrue(can_cancel)
            limiter.record_cancel()

        # 第11次应该被限制
        can_cancel, reason = limiter.can_cancel_order()
        self.assertFalse(can_cancel)

    def test_statistics(self):
        """测试统计信息"""
        from live_risk_control import FrequencyLimiter

        limiter = FrequencyLimiter()
        limiter.can_place_order()
        limiter.record_order()

        stats = limiter.get_stats()
        self.assertIn('total_checks', stats)
        self.assertIn('blocked_count', stats)


class TestCapitalValidator(unittest.TestCase):
    """资金校验器测试"""

    def test_buy_order_sufficient_funds(self):
        """测试资金充足的买入"""
        from live_risk_control import CapitalValidator

        validator = CapitalValidator(
            reserve_ratio=0.05,
            max_single_order_ratio=0.3,
            max_position_ratio=0.8
        )

        account_info = {
            'total_assets': 100000,
            'available_cash': 50000,
            'market_value': 50000
        }

        result = validator.check_buy_order(
            price=4.5,
            quantity=1000,
            account_info=account_info
        )

        self.assertTrue(result.passed)

    def test_buy_order_insufficient_funds(self):
        """测试资金不足的买入"""
        from live_risk_control import CapitalValidator

        validator = CapitalValidator()

        account_info = {
            'total_assets': 100000,
            'available_cash': 1000,
            'market_value': 99000
        }

        result = validator.check_buy_order(
            price=4.5,
            quantity=1000,
            account_info=account_info
        )

        self.assertFalse(result.passed)
        self.assertIn('资金不足', result.reason)

    def test_single_order_limit(self):
        """测试单笔金额限制"""
        from live_risk_control import CapitalValidator

        validator = CapitalValidator(max_single_order_ratio=0.1)

        account_info = {
            'total_assets': 100000,
            'available_cash': 80000,
            'market_value': 20000
        }

        # 尝试买入超过10%的金额
        result = validator.check_buy_order(
            price=50,
            quantity=300,  # 15000元，超过10%
            account_info=account_info
        )

        self.assertFalse(result.passed)
        self.assertIn('单笔金额超限', result.reason)

    def test_sell_order_check(self):
        """测试卖出订单检查"""
        from live_risk_control import CapitalValidator

        validator = CapitalValidator()

        positions = {
            '510300': {
                'quantity': 1000,
                'available_quantity': 800
            }
        }

        # 卖出可用数量内
        result = validator.check_sell_order('510300', 500, positions)
        self.assertTrue(result.passed)

        # 卖出超过可用数量
        result = validator.check_sell_order('510300', 900, positions)
        self.assertFalse(result.passed)


class TestPriceLimitChecker(unittest.TestCase):
    """涨跌停检测器测试"""

    def test_calculate_limit_prices(self):
        """测试涨跌停价格计算"""
        from live_risk_control import PriceLimitChecker

        checker = PriceLimitChecker()

        # 主板股票 10%
        limit_up, limit_down = checker.calculate_limit_prices(10.0, '600000')
        self.assertEqual(limit_up, 11.0)
        self.assertEqual(limit_down, 9.0)

        # 创业板 20%
        limit_up, limit_down = checker.calculate_limit_prices(10.0, '300001')
        self.assertEqual(limit_up, 12.0)
        self.assertEqual(limit_down, 8.0)

        # 科创板 20%
        limit_up, limit_down = checker.calculate_limit_prices(10.0, '688001')
        self.assertEqual(limit_up, 12.0)
        self.assertEqual(limit_down, 8.0)

    def test_price_limit_status(self):
        """测试涨跌停状态检测"""
        from live_risk_control import PriceLimitChecker
        from live_risk_control.price_limit_checker import PriceLimitStatus

        checker = PriceLimitChecker()

        # 涨停
        info = checker.check_price_limit('600000', current_price=11.0, pre_close=10.0)
        self.assertEqual(info.status, PriceLimitStatus.LIMIT_UP)
        self.assertFalse(info.can_buy)
        self.assertTrue(info.can_sell)

        # 跌停
        info = checker.check_price_limit('600000', current_price=9.0, pre_close=10.0)
        self.assertEqual(info.status, PriceLimitStatus.LIMIT_DOWN)
        self.assertTrue(info.can_buy)
        self.assertFalse(info.can_sell)

        # 正常
        info = checker.check_price_limit('600000', current_price=10.5, pre_close=10.0)
        self.assertEqual(info.status, PriceLimitStatus.NORMAL)

    def test_order_price_validation(self):
        """测试委托价格验证"""
        from live_risk_control import PriceLimitChecker

        checker = PriceLimitChecker()

        # 有效价格
        valid, msg = checker.validate_order_price('600000', 10.5, side='buy', pre_close=10.0)
        self.assertTrue(valid)

        # 超过涨停价
        valid, msg = checker.validate_order_price('600000', 12.0, side='buy', pre_close=10.0)
        self.assertFalse(valid)
        self.assertIn('涨停价', msg)

        # 低于跌停价
        valid, msg = checker.validate_order_price('600000', 8.0, side='sell', pre_close=10.0)
        self.assertFalse(valid)
        self.assertIn('跌停价', msg)


class TestBrokerInterface(unittest.TestCase):
    """券商接口测试"""

    def test_broker_type_enum(self):
        """测试券商类型枚举"""
        from brokers import BrokerType

        self.assertEqual(BrokerType.EASYTRADER_THS.value, 'ths')
        self.assertEqual(BrokerType.EASYTRADER_TDX.value, 'tdx')
        self.assertEqual(BrokerType.QMT.value, 'qmt')

    def test_connection_status_enum(self):
        """测试连接状态枚举"""
        from brokers import ConnectionStatus

        self.assertEqual(ConnectionStatus.DISCONNECTED.value, 'disconnected')
        self.assertEqual(ConnectionStatus.CONNECTED.value, 'connected')


class TestIntegration(unittest.TestCase):
    """集成测试"""

    def test_import_all_modules(self):
        """测试所有模块导入"""
        try:
            from brokers import BrokerInterface, BrokerType, ConnectionStatus
            from brokers import EasyTraderBroker
            from order_management import Order, OrderStatus, OrderSide, OrderType
            from order_management import OrderTracker, OrderPersistence
            from live_risk_control import FrequencyLimiter, CapitalValidator, PriceLimitChecker
            success = True
        except ImportError as e:
            success = False
            print(f"Import error: {e}")

        self.assertTrue(success)

    def test_config_has_new_settings(self):
        """测试配置文件包含新设置"""
        import config

        self.assertTrue(hasattr(config, 'QMT_CONFIG'))
        self.assertTrue(hasattr(config, 'LIVE_RISK_CONTROL'))
        self.assertTrue(hasattr(config, 'RECONNECT_CONFIG'))

        self.assertIn('order_per_second', config.LIVE_RISK_CONTROL)
        self.assertIn('reserve_ratio', config.LIVE_RISK_CONTROL)


if __name__ == '__main__':
    print("=" * 60)
    print("实盘交易模块单元测试")
    print("=" * 60)

    # 运行测试
    unittest.main(verbosity=2)
