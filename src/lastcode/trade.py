"""
实盘适配模块
对接通达信/同花顺API，实现实盘自动交易和监控
新手指南：使用前务必在模拟盘充分测试！
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import time
import warnings
from typing import Dict, List, Any, Optional, Tuple
import threading
import json
import schedule
from config import Config
from utils import logger, file_manager, data_processor
from strategy import StrategyEngine
from risk_control import RiskControlSystem

warnings.filterwarnings('ignore')

# ==================== 模拟交易类（用于测试） ====================
class MockBroker:
    """模拟券商接口（用于测试和模拟交易）"""
    
    def __init__(self, initial_capital: float = None):
        """初始化模拟券商"""
        self.initial_capital = initial_capital or Config.INITIAL_CAPITAL
        self.cash = self.initial_capital
        self.positions = {}  # symbol -> {'quantity': int, 'avg_price': float}
        self.orders = []
        self.trades = []
        self.account_data = {
            'total_assets': self.initial_capital,
            'market_value': 0,
            'available_cash': self.initial_capital,
            'frozen_cash': 0,
            'total_profit': 0,
            'today_profit': 0
        }
        
        logger.info(f"模拟券商初始化，初始资金: {self.cash:.2f}")
    
    def get_account_info(self) -> Dict:
        """获取账户信息"""
        # 计算持仓市值
        market_value = 0
        for symbol, pos in self.positions.items():
            # 获取最新价格（模拟）
            price = self.get_latest_price(symbol)
            market_value += price * pos['quantity']
        
        self.account_data['market_value'] = market_value
        self.account_data['total_assets'] = self.cash + market_value
        self.account_data['available_cash'] = self.cash
        
        return self.account_data
    
    def get_latest_price(self, symbol: str) -> float:
        """获取最新价格（模拟）"""
        # 这里应该调用实时数据接口
        # 模拟返回一个随机价格
        base_price = 3.5  # 沪深300ETF的基准价格
        return base_price * (1 + np.random.randn() * 0.01)
    
    def get_positions(self) -> List[Dict]:
        """获取持仓列表"""
        positions_list = []
        for symbol, pos in self.positions.items():
            price = self.get_latest_price(symbol)
            market_value = price * pos['quantity']
            profit = (price - pos['avg_price']) * pos['quantity']
            
            positions_list.append({
                'symbol': symbol,
                'quantity': pos['quantity'],
                'available_quantity': pos['quantity'],
                'avg_price': pos['avg_price'],
                'current_price': price,
                'market_value': market_value,
                'profit': profit,
                'profit_ratio': (price - pos['avg_price']) / pos['avg_price'] if pos['avg_price'] > 0 else 0
            })
        
        return positions_list
    
    def place_order(self, symbol: str, action: str, price: float, 
                   quantity: int, order_type: str = "limit") -> Tuple[bool, str, str]:
        """
        下单
        
        参数:
            symbol: 标的代码
            action: 操作类型 (buy/sell)
            price: 价格
            quantity: 数量
            order_type: 订单类型 (limit/market)
        
        返回:
            (是否成功, 订单ID, 错误信息)
        """
        try:
            order_id = f"order_{len(self.orders)+1}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
            
            # 模拟订单处理
            if action == "buy":
                # 检查资金
                required_cash = price * quantity
                if required_cash > self.cash:
                    return False, "", f"资金不足，需要{required_cash:.2f}，可用{self.cash:.2f}"
                
                # 模拟成交（假设全部成交）
                self.cash -= required_cash
                
                # 更新持仓
                if symbol in self.positions:
                    old_pos = self.positions[symbol]
                    total_quantity = old_pos['quantity'] + quantity
                    total_cost = old_pos['avg_price'] * old_pos['quantity'] + price * quantity
                    self.positions[symbol] = {
                        'quantity': total_quantity,
                        'avg_price': total_cost / total_quantity
                    }
                else:
                    self.positions[symbol] = {
                        'quantity': quantity,
                        'avg_price': price
                    }
                
                logger.info(f"买入成交: {symbol} {quantity}股 @ {price:.2f}")
                
            elif action == "sell":
                # 检查持仓
                if symbol not in self.positions:
                    return False, "", f"没有{symbol}的持仓"
                
                pos = self.positions[symbol]
                if quantity > pos['quantity']:
                    return False, "", f"卖出数量超过持仓，持仓{pos['quantity']}，卖出{quantity}"
                
                # 模拟成交
                proceeds = price * quantity
                self.cash += proceeds
                
                # 更新持仓
                if quantity == pos['quantity']:
                    del self.positions[symbol]
                else:
                    self.positions[symbol] = {
                        'quantity': pos['quantity'] - quantity,
                        'avg_price': pos['avg_price']  # 平均成本不变
                    }
                
                logger.info(f"卖出成交: {symbol} {quantity}股 @ {price:.2f}")
            
            # 记录订单
            order = {
                'order_id': order_id,
                'symbol': symbol,
                'action': action,
                'price': price,
                'quantity': quantity,
                'filled_quantity': quantity,
                'filled_price': price,
                'status': 'filled',
                'time': datetime.now(),
                'order_type': order_type
            }
            
            self.orders.append(order)
            
            # 记录交易
            trade = {
                'trade_id': f"trade_{len(self.trades)+1}",
                'order_id': order_id,
                'symbol': symbol,
                'action': action,
                'price': price,
                'quantity': quantity,
                'amount': price * quantity,
                'time': datetime.now(),
                'commission': price * quantity * Config.COMMISSION_RATE
            }
            self.trades.append(trade)
            
            return True, order_id, "成交成功"
            
        except Exception as e:
            logger.error(f"下单失败: {str(e)}")
            return False, "", str(e)
    
    def cancel_order(self, order_id: str) -> bool:
        """撤单"""
        # 模拟券商，简单返回成功
        logger.info(f"撤单: {order_id}")
        return True
    
    def get_order_status(self, order_id: str) -> Dict:
        """获取订单状态"""
        for order in self.orders:
            if order['order_id'] == order_id:
                return order
        
        return {'status': 'unknown', 'order_id': order_id}

# ==================== 真实券商接口框架 ====================
class TdxBroker:
    """通达信API接口（框架）"""
    
    def __init__(self):
        """初始化通达信接口"""
        self.connected = False
        self.account_info = {}
        
        logger.info("初始化通达信接口")
    
    def connect(self, account: str, password: str, server: str = None) -> bool:
        """
        连接通达信
        
        参数:
            account: 账号
            password: 密码
            server: 服务器地址
        
        返回:
            是否连接成功
        """
        try:
            # 实际对接时需要安装通达信API库并配置
            # 这里仅提供框架
            logger.info(f"尝试连接通达信账户: {account}")
            
            # 模拟连接成功
            self.connected = True
            self.account_info = {
                'account': account,
                'balance': 100000.0,
                'available': 100000.0
            }
            
            logger.info("通达信连接成功（模拟）")
            return True
            
        except Exception as e:
            logger.error(f"通达信连接失败: {str(e)}")
            return False
    
    def place_order(self, symbol: str, action: str, price: float, 
                   quantity: int, order_type: str = "limit") -> Tuple[bool, str, str]:
        """通达信下单"""
        if not self.connected:
            return False, "", "未连接"
        
        # 这里应该调用通达信API
        logger.info(f"通达信下单: {action} {symbol} {quantity}股 @ {price:.2f}")
        
        # 模拟返回
        order_id = f"tdx_{int(time.time())}"
        return True, order_id, "委托成功（模拟）"
    
    def disconnect(self):
        """断开连接"""
        self.connected = False
        logger.info("通达信连接已断开")

class ThsBroker:
    """同花顺API接口（框架）"""
    
    def __init__(self):
        """初始化同花顺接口"""
        self.connected = False
        logger.info("初始化同花顺接口")
    
    def connect(self, account: str, password: str) -> bool:
        """连接同花顺"""
        # 实际对接同花顺API
        logger.info(f"尝试连接同花顺账户: {account}")
        self.connected = True
        return True

# ==================== 交易引擎 ====================
class TradingEngine:
    """交易引擎"""
    
    def __init__(self, broker_type: str = "mock"):
        """
        初始化交易引擎
        
        参数:
            broker_type: 券商类型 ("mock", "tdx", "ths")
        """
        self.broker_type = broker_type
        self.broker = None
        self.risk_system = RiskControlSystem()
        self.strategy_engine = None
        self.is_running = False
        self.monitor_thread = None
        
        # 交易配置
        self.trading_config = Config.REAL_TRADE
        
        # 初始化券商
        self._init_broker()
        
        # 交易日志
        self.trade_log_path = Config.LOGS_DIR
        self.daily_trades = []
        
        logger.info(f"交易引擎初始化完成，券商类型: {broker_type}")
    
    def _init_broker(self):
        """初始化券商接口"""
        if self.broker_type == "mock":
            self.broker = MockBroker()
        elif self.broker_type == "tdx":
            self.broker = TdxBroker()
        elif self.broker_type == "ths":
            self.broker = ThsBroker()
        else:
            logger.warning(f"未知券商类型: {self.broker_type}，使用模拟券商")
            self.broker = MockBroker()
    
    def connect_broker(self, account: str = None, password: str = None, 
                      server: str = None) -> bool:
        """
        连接券商
        
        参数:
            account: 账号
            password: 密码
            server: 服务器地址
        
        返回:
            是否连接成功
        """
        try:
            if hasattr(self.broker, 'connect'):
                # 模拟连接参数
                if account is None:
                    account = "test_account"
                if password is None:
                    password = "test_password"
                
                connected = self.broker.connect(account, password, server)
                
                if connected:
                    logger.info("券商连接成功")
                    return True
                else:
                    logger.error("券商连接失败")
                    return False
            else:
                logger.info("模拟券商无需连接")
                return True
                
        except Exception as e:
            logger.error(f"连接券商失败: {str(e)}")
            return False
    
    def start_trading(self, strategy: StrategyEngine = None):
        """开始交易"""
        if not self.trading_config['enable']:
            logger.warning("实盘交易未启用，请在config.py中设置REAL_TRADE['enable'] = True")
            return
        
        if strategy:
            self.strategy_engine = strategy
        
        if self.strategy_engine is None:
            logger.error("未设置策略引擎")
            return
        
        self.is_running = True
        
        # 启动监控线程
        self.monitor_thread = threading.Thread(target=self._monitor_trading, daemon=True)
        self.monitor_thread.start()
        
        # 启动定时任务
        self._setup_schedule()
        
        logger.info("交易引擎启动")
    
    def stop_trading(self):
        """停止交易"""
        self.is_running = False
        
        if self.monitor_thread:
            self.monitor_thread.join(timeout=5)
        
        # 断开券商连接
        if hasattr(self.broker, 'disconnect'):
            self.broker.disconnect()
        
        logger.info("交易引擎停止")
    
    def _setup_schedule(self):
        """设置定时任务"""
        # 每10分钟刷新一次账户状态
        schedule.every(Config.REAL_TRADE['refresh_interval']).minutes.do(
            self._refresh_account_status
        )
        
        # 每天收盘后生成交易报告
        schedule.every().day.at("15:30").do(
            self._generate_daily_report
        )
        
        # 每周五收盘后生成周报
        schedule.every().friday.at("15:30").do(
            self._generate_weekly_report
        )
        
        logger.info("定时任务设置完成")
    
    def _monitor_trading(self):
        """监控交易主循环"""
        logger.info("交易监控开始")
        
        while self.is_running:
            try:
                # 执行定时任务
                schedule.run_pending()
                
                # 获取市场数据
                market_data = self._get_market_data()
                
                if market_data:
                    # 生成交易信号
                    signals = self._generate_signals(market_data)
                    
                    # 执行交易
                    for signal in signals:
                        self._execute_trade(signal)
                
                # 检查风控
                self._check_risk_control()
                
                # 休眠一段时间
                time.sleep(60)  # 每分钟检查一次
                
            except Exception as e:
                logger.error(f"交易监控异常: {str(e)}")
                time.sleep(300)  # 出错后休眠5分钟
    
    def _get_market_data(self) -> Optional[Dict]:
        """获取市场数据"""
        try:
            from data_get import DataFetcher
            
            fetcher = DataFetcher()
            
            # 获取实时数据
            realtime_data = fetcher.get_realtime_data()
            
            # 获取历史数据（用于技术分析）
            end_date = datetime.now().strftime('%Y-%m-%d')
            start_date = (datetime.now() - timedelta(days=60)).strftime('%Y-%m-%d')
            historical_data = fetcher.get_historical_data(start_date, end_date)
            
            if not historical_data.empty:
                # 计算技术指标
                historical_data = data_processor.calculate_technical_indicators(
                    historical_data, Config.STRATEGY_PARAMS
                )
            
            return {
                'realtime': realtime_data,
                'historical': historical_data,
                'timestamp': datetime.now()
            }
            
        except Exception as e:
            logger.error(f"获取市场数据失败: {str(e)}")
            return None
    
    def _generate_signals(self, market_data: Dict) -> List[Dict]:
        """生成交易信号"""
        signals = []
        
        try:
            historical_data = market_data.get('historical')
            realtime_data = market_data.get('realtime')
            
            if historical_data is None or historical_data.empty:
                return signals
            
            if realtime_data:
                symbol = realtime_data.get('symbol', Config.FULL_SYMBOL)
                latest_price = realtime_data.get('latest_price')
                
                if latest_price:
                    # 使用策略引擎生成信号
                    # 这里简化处理，实际应该使用完整的策略逻辑
                    
                    # 获取最新技术指标
                    last_row = historical_data.iloc[-1]
                    ma_fast = last_row.get('ma_fast', latest_price)
                    ma_slow = last_row.get('ma_slow', latest_price)
                    volume = realtime_data.get('volume', 0)
                    volume_ma = last_row.get('volume_ma', volume)
                    
                    # 简单信号生成逻辑
                    if ma_fast > ma_slow and volume > volume_ma * Config.STRATEGY_PARAMS['volume_ratio']:
                        signals.append({
                            'symbol': symbol,
                            'action': 'buy',
                            'price': latest_price,
                            'reason': '金叉且成交量放大'
                        })
                    elif ma_fast < ma_slow:
                        signals.append({
                            'symbol': symbol,
                            'action': 'sell',
                            'price': latest_price,
                            'reason': '死叉'
                        })
            
            return signals
            
        except Exception as e:
            logger.error(f"生成交易信号失败: {str(e)}")
            return signals
    
    def _execute_trade(self, signal: Dict):
        """执行交易"""
        try:
            symbol = signal.get('symbol')
            action = signal.get('action')
            price = signal.get('price')
            reason = signal.get('reason', '')
            
            if not all([symbol, action, price]):
                return
            
            # 计算交易数量
            if action == 'buy':
                # 使用策略引擎计算仓位
                if self.strategy_engine:
                    shares, _ = self.strategy_engine.calculate_position_size(price)
                else:
                    # 简单计算：使用总资金的5%
                    account_info = self.broker.get_account_info()
                    total_assets = account_info.get('total_assets', Config.INITIAL_CAPITAL)
                    max_trade_amount = total_assets * Config.RISK_CONTROL['max_position_per_trade']
                    shares = int(max_trade_amount / price / Config.MIN_TRADE_UNIT) * Config.MIN_TRADE_UNIT
            else:
                # 卖出：卖出全部持仓
                positions = self.broker.get_positions()
                for pos in positions:
                    if pos['symbol'] == symbol:
                        shares = pos['quantity']
                        break
                else:
                    shares = 0
            
            if shares <= 0:
                return
            
            # 事前风控检查
            passed, reason_check = self.risk_system.pre_trade_check(
                symbol, price, shares, action
            )
            
            if not passed:
                logger.warning(f"交易被风控阻止: {reason_check}")
                return
            
            # 下单
            success, order_id, msg = self.broker.place_order(
                symbol, action, price, shares
            )
            
            if success:
                # 记录交易
                trade_record = {
                    'symbol': symbol,
                    'action': action,
                    'price': price,
                    'quantity': shares,
                    'order_id': order_id,
                    'reason': reason,
                    'time': datetime.now(),
                    'status': 'filled'
                }
                
                self.daily_trades.append(trade_record)
                
                # 保存交易日志
                self._save_trade_log(trade_record)
                
                logger.info(f"交易执行成功: {action} {shares}股 {symbol} @ {price:.2f}, 原因: {reason}")
            else:
                logger.error(f"交易执行失败: {msg}")
                
        except Exception as e:
            logger.error(f"执行交易失败: {str(e)}")
    
    def _refresh_account_status(self):
        """刷新账户状态"""
        try:
            # 获取账户信息
            account_info = self.broker.get_account_info()
            positions = self.broker.get_positions()
            
            # 转换为风控系统需要的格式
            positions_dict = {}
            prices_dict = {}
            
            for pos in positions:
                symbol = pos['symbol']
                positions_dict[symbol] = {
                    'quantity': pos['quantity'],
                    'avg_price': pos['avg_price']
                }
                prices_dict[symbol] = pos['current_price']
            
            # 运行事中风控
            events = self.risk_system.during_trade_monitor(positions_dict, prices_dict)
            
            # 处理风控事件
            for event in events:
                self._handle_risk_event(event)
            
            # 记录账户状态
            self._log_account_status(account_info, positions)
            
            logger.info(f"账户状态刷新完成，总资产: {account_info.get('total_assets', 0):.2f}")
            
        except Exception as e:
            logger.error(f"刷新账户状态失败: {str(e)}")
    
    def _handle_risk_event(self, event: Dict):
        """处理风控事件"""
        event_type = event.get('type')
        
        if event_type == 'max_drawdown_reached':
            # 最大回撤触发，停止交易
            logger.critical("最大回撤触发，停止所有交易")
            self.stop_trading()
        
        elif event_type == 'single_position_stop_loss':
            # 单标的最大亏损，平仓
            symbol = event.get('symbol')
            price = event.get('current_price')
            
            if symbol and price:
                # 获取持仓数量
                positions = self.broker.get_positions()
                for pos in positions:
                    if pos['symbol'] == symbol:
                        # 平仓
                        self.broker.place_order(symbol, 'sell', price, pos['quantity'])
                        break
        
        elif event_type == 'account_floating_loss':
            # 账户浮亏，减仓
            logger.warning("账户浮亏超过10%，建议减仓")
        
        # 发送警报
        self._send_alert(event)
    
    def _send_alert(self, event: Dict):
        """发送警报"""
        alert_msg = f"风控警报: {event.get('type')} - {event.get('action')}"
        
        # 记录日志
        logger.warning(alert_msg)
        
        # 保存到文件
        alert_file = os.path.join(Config.LOGS_DIR, f"alerts_{datetime.now().strftime('%Y%m%d')}.txt")
        with open(alert_file, 'a', encoding='utf-8') as f:
            f.write(f"{datetime.now()} - {alert_msg}\n")
        
        # 桌面弹窗（Windows）
        try:
            import win32api
            win32api.MessageBox(0, alert_msg, "交易风控警报", 0x00001000)
        except:
            pass
    
    def _log_account_status(self, account_info: Dict, positions: List[Dict]):
        """记录账户状态"""
        log_entry = {
            'timestamp': datetime.now(),
            'account_info': account_info,
            'positions_count': len(positions),
            'total_positions_value': sum(p.get('market_value', 0) for p in positions)
        }
        
        # 保存到文件
        log_file = os.path.join(Config.LOGS_DIR, f"account_status_{datetime.now().strftime('%Y%m%d')}.json")
        
        # 读取现有日志
        logs = []
        try:
            with open(log_file, 'r', encoding='utf-8') as f:
                logs = json.load(f)
        except:
            pass
        
        # 添加新日志
        logs.append(log_entry)
        
        # 保存（只保留最近100条）
        if len(logs) > 100:
            logs = logs[-100:]
        
        with open(log_file, 'w', encoding='utf-8') as f:
            json.dump(logs, f, ensure_ascii=False, indent=2, default=str)
    
    def _save_trade_log(self, trade: Dict):
        """保存交易日志"""
        log_file = os.path.join(Config.LOGS_DIR, f"trades_{datetime.now().strftime('%Y%m%d')}.json")
        
        # 读取现有日志
        trades = []
        try:
            with open(log_file, 'r', encoding='utf-8') as f:
                trades = json.load(f)
        except:
            pass
        
        # 添加新交易
        trades.append(trade)
        
        # 保存
        with open(log_file, 'w', encoding='utf-8') as f:
            json.dump(trades, f, ensure_ascii=False, indent=2, default=str)
    
    def _generate_daily_report(self):
        """生成日报"""
        try:
            # 获取当日交易
            today = datetime.now().strftime('%Y-%m-%d')
            today_trades = [t for t in self.daily_trades 
                          if t.get('time', datetime.now()).strftime('%Y-%m-%d') == today]
            
            # 生成风控报告
            report = self.risk_system.post_trade_analysis(today_trades, daily=True)
            
            # 重置当日交易记录
            self.daily_trades = []
            
            logger.info("交易日报告已生成")
            
        except Exception as e:
            logger.error(f"生成日报失败: {str(e)}")
    
    def _generate_weekly_report(self):
        """生成周报"""
        try:
            # 获取本周交易（简化：使用当日交易）
            report = self.risk_system.post_trade_analysis(self.daily_trades, daily=False)
            logger.info("交易周报已生成")
            
        except Exception as e:
            logger.error(f"生成周报失败: {str(e)}")

# ==================== API配置指南 ====================
class APIConfigGuide:
    """API配置指南"""
    
    @staticmethod
    def get_tdx_config_guide():
        """获取通达信API配置指南"""
        guide = """
        ==================== 通达信API配置指南 ====================
        
        1. 安装通达信软件
           - 下载并安装最新版通达信软件
           - 申请模拟交易账号或实盘账号
        
        2. 开通交易权限
           - 联系券商开通程序化交易权限
           - 申请API接口权限
        
        3. 安装Python接口库
           - 方法一：使用第三方库（如pytdx）
             pip install pytdx
           
           - 方法二：使用官方DLL（需要C++环境）
             从通达信官网下载API开发包
        
        4. 配置连接参数
           account = "您的资金账号"
           password = "您的交易密码"
           server = "券商服务器地址"
           port = 7709  # 默认端口
        
        5. 测试连接
           broker = TdxBroker()
           broker.connect(account, password, server)
        
        注意：实盘交易前务必在模拟环境充分测试！
        """
        return guide
    
    @staticmethod
    def get_ths_config_guide():
        """获取同花顺API配置指南"""
        guide = """
        ==================== 同花顺API配置指南 ====================
        
        1. 安装同花顺软件
           - 下载并安装同花顺投资账本
           - 注册并登录账号
        
        2. 申请API权限
           - 进入个人中心 -> API管理
           - 申请开通交易API权限
           - 获取API Key和Secret
        
        3. 安装Python SDK
           - 从同花顺开发者平台下载SDK
           - 按照文档安装和配置
        
        4. 配置参数
           api_key = "您的API Key"
           api_secret = "您的API Secret"
           account = "您的资金账号"
        
        5. 初始化客户端
           from ths_client import ThsClient
           client = ThsClient(api_key, api_secret)
           client.login(account)
        
        注意：仔细阅读API文档和风险提示！
        """
        return guide

# 测试函数
def test_trading_engine():
    """测试交易引擎"""
    print("=" * 50)
    print("测试交易引擎")
    print("=" * 50)
    
    # 创建交易引擎（使用模拟券商）
    engine = TradingEngine(broker_type="mock")
    
    # 连接券商
    print("\n1. 连接券商...")
    connected = engine.connect_broker()
    print(f"连接结果: {connected}")
    
    # 获取账户信息
    print("\n2. 获取账户信息...")
    account_info = engine.broker.get_account_info()
    print(f"账户信息: {account_info}")
    
    # 测试下单
    print("\n3. 测试下单...")
    success, order_id, msg = engine.broker.place_order(
        symbol="510300.SH",
        action="buy",
        price=3.5,
        quantity=1000
    )
    print(f"下单结果: 成功={success}, 订单ID={order_id}, 消息={msg}")
    
    # 获取持仓
    print("\n4. 获取持仓...")
    positions = engine.broker.get_positions()
    print(f"持仓数量: {len(positions)}")
    for pos in positions:
        print(f"  - {pos['symbol']}: {pos['quantity']}股 @ {pos['avg_price']:.2f}")
    
    # 测试卖出
    if positions:
        print("\n5. 测试卖出...")
        pos = positions[0]
        success, order_id, msg = engine.broker.place_order(
            symbol=pos['symbol'],
            action="sell",
            price=pos['current_price'],
            quantity=pos['quantity']
        )
        print(f"卖出结果: 成功={success}, 订单ID={order_id}, 消息={msg}")
    
    # 查看API配置指南
    print("\n6. API配置指南:")
    print(APIConfigGuide.get_tdx_config_guide())
    
    print("\n交易引擎测试完成！")
    return engine

if __name__ == "__main__":
    # 直接运行此文件测试交易功能
    engine = test_trading_engine()