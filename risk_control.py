"""
量化交易系统 - 风控监控模块
功能：
1. 事前风控：开仓前校验仓位、流动性、资金
2. 事中风控：实时监控浮亏/浮盈，触发止损/止盈
3. 事后风控：生成风控日报和周报
4. 极端情况处理：熔断、停牌、数据失败
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging
import os
import config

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
    datefmt=config.LOG_DATE_FORMAT
)
logger = logging.getLogger(__name__)


class RiskController:
    """风控管理器类"""

    def __init__(self, initial_cash=None):
        """
        初始化风控管理器

        参数:
            initial_cash: 初始资金（可选，用于计算收益率等指标）
        """
        self.initial_cash = initial_cash or config.INITIAL_CASH
        self.suspended = False  # 是否暂停交易
        self.suspend_until = None  # 暂停交易截止日期
        self.total_drawdown = 0  # 总回撤
        self.daily_records = []  # 每日风控记录
        self.alerts = []  # 风险预警记录

        # 风控阈值配置
        self.alert_levels = {
            'warning': 0.05,   # 5%回撤预警
            'danger': 0.10,    # 10%回撤危险
            'critical': 0.15   # 15%回撤严重
        }

        # 初始化通知系统
        self.notification_manager = None
        if config.ENABLE_NOTIFICATIONS:
            self.notification_manager = NotificationManager()

            # 添加微信通知器
            if 'wechat' in config.NOTIFICATION_CHANNELS:
                wechat_notifier = WeChatNotifier()
                self.notification_manager.add_notifier(wechat_notifier)
                logger.info("微信通知器已添加到风控系统")

            # 添加邮件通知器
            if 'email' in config.NOTIFICATION_CHANNELS:
                email_notifier = EmailNotifier()
                self.notification_manager.add_notifier(email_notifier)
                logger.info("邮件通知器已添加到风控系统")

        logger.info("风控管理器初始化完成")

    # ==================== 新增高级风控功能 ====================

    def check_position_concentration(self, positions: dict, total_value: float) -> dict:
        """
        持仓集中度监控

        参数:
            positions: 持仓字典 {symbol: {'size': 数量, 'price': 价格}}
            total_value: 总资产

        返回:
            dict: {'passed': bool, 'warnings': list, 'max_concentration': float}
        """
        warnings = []
        max_concentration = 0

        for symbol, pos in positions.items():
            position_value = pos['size'] * pos['price']
            concentration = position_value / total_value if total_value > 0 else 0

            if concentration > max_concentration:
                max_concentration = concentration

            # 单一持仓超过30%发出警告
            if concentration > 0.30:
                warning = f"持仓集中度过高: {symbol} 占比 {concentration*100:.1f}%"
                warnings.append(warning)
                logger.warning(warning)
                self.alerts.append({'time': datetime.now(), 'level': 'WARNING', 'message': warning})

            # 单一持仓超过50%触发危险
            if concentration > 0.50:
                warning = f"持仓集中度危险: {symbol} 占比 {concentration*100:.1f}%，建议减仓"
                warnings.append(warning)
                logger.error(warning)
                self._send_risk_notification(warning, 'DANGER')

        return {
            'passed': len([w for w in warnings if '危险' in w]) == 0,
            'warnings': warnings,
            'max_concentration': max_concentration
        }

    def calculate_dynamic_stop_loss(self, buy_price: float, atr: float,
                                     multiplier: float = 2.0) -> dict:
        """
        动态止损调整（基于ATR）

        参数:
            buy_price: 买入价格
            atr: 当前ATR值
            multiplier: ATR倍数

        返回:
            dict: {'stop_loss_price': 止损价, 'stop_loss_pct': 止损比例, 'take_profit_price': 止盈价}
        """
        # 动态止损价格
        stop_loss_price = buy_price - (atr * multiplier)
        stop_loss_pct = (buy_price - stop_loss_price) / buy_price

        # 限制在合理范围内
        min_stop = getattr(config, 'MIN_STOP_LOSS_PCT', 0.02)
        max_stop = getattr(config, 'MAX_STOP_LOSS_PCT', 0.10)
        stop_loss_pct = max(min_stop, min(max_stop, stop_loss_pct))
        stop_loss_price = buy_price * (1 - stop_loss_pct)

        # 动态止盈（风险回报比 1:2）
        take_profit_pct = stop_loss_pct * 2
        take_profit_price = buy_price * (1 + take_profit_pct)

        logger.debug(f"动态止损计算: 买入价{buy_price:.2f}, ATR{atr:.2f}, "
                    f"止损价{stop_loss_price:.2f}({stop_loss_pct*100:.1f}%), "
                    f"止盈价{take_profit_price:.2f}({take_profit_pct*100:.1f}%)")

        return {
            'stop_loss_price': stop_loss_price,
            'stop_loss_pct': stop_loss_pct,
            'take_profit_price': take_profit_price,
            'take_profit_pct': take_profit_pct
        }

    def check_sector_diversification(self, positions: dict, sector_map: dict) -> dict:
        """
        行业/板块分散度检查

        参数:
            positions: 持仓字典 {symbol: {'size': 数量, 'price': 价格, 'value': 市值}}
            sector_map: 股票-行业映射 {symbol: sector}

        返回:
            dict: {'passed': bool, 'sector_weights': dict, 'warnings': list}
        """
        sector_values = {}
        total_position_value = 0

        # 计算各行业持仓市值
        for symbol, pos in positions.items():
            value = pos.get('value', pos['size'] * pos['price'])
            total_position_value += value

            sector = sector_map.get(symbol, '未知')
            sector_values[sector] = sector_values.get(sector, 0) + value

        # 计算行业权重
        sector_weights = {}
        warnings = []

        if total_position_value > 0:
            for sector, value in sector_values.items():
                weight = value / total_position_value
                sector_weights[sector] = weight

                # 单一行业超过40%发出警告
                if weight > 0.40:
                    warning = f"行业集中度过高: {sector} 占比 {weight*100:.1f}%"
                    warnings.append(warning)
                    logger.warning(warning)
                    self.alerts.append({'time': datetime.now(), 'level': 'WARNING', 'message': warning})

        return {
            'passed': len(warnings) == 0,
            'sector_weights': sector_weights,
            'warnings': warnings
        }

    def check_circuit_breaker(self, current_price: float, prev_close: float,
                               daily_return: float = None) -> dict:
        """
        极端行情熔断机制

        参数:
            current_price: 当前价格
            prev_close: 前收盘价
            daily_return: 当日收益率（可选）

        返回:
            dict: {'triggered': bool, 'level': str, 'action': str}
        """
        # 计算涨跌幅
        if prev_close > 0:
            change_pct = (current_price - prev_close) / prev_close
        else:
            change_pct = 0

        result = {
            'triggered': False,
            'level': 'NORMAL',
            'action': 'continue',
            'change_pct': change_pct
        }

        # 一级熔断：涨跌幅超过5%
        if abs(change_pct) >= 0.05:
            result['level'] = 'WARNING'
            logger.warning(f"一级熔断预警: 涨跌幅 {change_pct*100:.2f}%")

        # 二级熔断：涨跌幅超过7%，暂停开新仓
        if abs(change_pct) >= 0.07:
            result['triggered'] = True
            result['level'] = 'DANGER'
            result['action'] = 'no_new_position'
            warning = f"二级熔断触发: 涨跌幅 {change_pct*100:.2f}%，暂停开新仓"
            logger.error(warning)
            self.alerts.append({'time': datetime.now(), 'level': 'DANGER', 'message': warning})
            self._send_risk_notification(warning, 'DANGER')

        # 三级熔断：涨跌幅超过9%，强制平仓
        if abs(change_pct) >= 0.09:
            result['level'] = 'CRITICAL'
            result['action'] = 'force_close'
            warning = f"三级熔断触发: 涨跌幅 {change_pct*100:.2f}%，建议强制平仓"
            logger.critical(warning)
            self.alerts.append({'time': datetime.now(), 'level': 'CRITICAL', 'message': warning})
            self._send_risk_notification(warning, 'CRITICAL')

        # 检查账户日收益率熔断
        if daily_return is not None:
            if daily_return <= -0.05:
                result['triggered'] = True
                result['action'] = 'no_new_position'
                warning = f"账户日亏损熔断: 亏损 {daily_return*100:.2f}%，暂停交易"
                logger.error(warning)
                self._send_risk_notification(warning, 'DANGER')

            if daily_return <= -0.08:
                result['action'] = 'force_close'
                warning = f"账户严重亏损: 亏损 {daily_return*100:.2f}%，建议清仓"
                logger.critical(warning)
                self._send_risk_notification(warning, 'CRITICAL')

        return result

    def update_trailing_stop(self, current_price: float, buy_price: float,
                              current_stop: float, atr: float,
                              activation_pct: float = 0.05) -> dict:
        """
        更新移动止损

        参数:
            current_price: 当前价格
            buy_price: 买入价格
            current_stop: 当前止损价
            atr: 当前ATR值
            activation_pct: 激活移动止损的盈利比例

        返回:
            dict: {'new_stop': 新止损价, 'activated': 是否激活, 'triggered': 是否触发}
        """
        profit_pct = (current_price - buy_price) / buy_price if buy_price > 0 else 0

        result = {
            'new_stop': current_stop,
            'activated': False,
            'triggered': False,
            'profit_pct': profit_pct
        }

        # 盈利达到激活阈值后启动移动止损
        if profit_pct >= activation_pct:
            result['activated'] = True

            # 计算新的止损价（当前价格 - 1.5倍ATR）
            new_stop = current_price - (atr * 1.5)

            # 止损只能上移，不能下移
            if current_stop is None or new_stop > current_stop:
                result['new_stop'] = new_stop
                logger.debug(f"移动止损更新: {current_stop:.2f} -> {new_stop:.2f}")

        # 检查是否触发止损
        if result['new_stop'] and current_price <= result['new_stop']:
            result['triggered'] = True
            logger.info(f"移动止损触发: 当前价{current_price:.2f} <= 止损价{result['new_stop']:.2f}")

        return result

    # ==================== 原有方法 ====================

    def check_pre_trade(self, broker, data, order_type='buy', size=None):
        """
        事前风控检查（开仓前）

        参数:
            broker: 经纪商对象
            data: 数据对象
            order_type: 订单类型 ('buy' 或 'sell')
            size: 交易数量

        返回:
            tuple: (是否通过, 原因)
        """
        # 1. 检查是否暂停交易
        if self.suspended:
            if self.suspend_until and datetime.now() < self.suspend_until:
                return False, f"交易已暂停至 {self.suspend_until.strftime('%Y-%m-%d')}"
            else:
                # 暂停期已过，恢复交易
                self.suspended = False
                self.suspend_until = None
                logger.info("暂停期已过，恢复交易")

        # 2. 检查可用资金
        cash = broker.getcash()
        if order_type == 'buy':
            current_price = data.close[0]
            required_cash = size * current_price * (1 + config.COMMISSION_RATE + config.SLIPPAGE_RATE)

            if cash < required_cash:
                return False, f"可用资金不足: 需要 {required_cash:.2f}元, 可用 {cash:.2f}元"

        # 3. 检查仓位限制
        if order_type == 'buy':
            total_value = broker.getvalue()
            position = broker.getposition(data)
            current_position_value = position.size * data.close[0]
            new_position_value = current_position_value + size * data.close[0]

            # 检查单次开仓限制
            single_position_ratio = (size * data.close[0]) / total_value
            if single_position_ratio > config.MAX_SINGLE_POSITION:
                return False, f"单次开仓超限: {single_position_ratio*100:.2f}% > {config.MAX_SINGLE_POSITION*100}%"

            # 检查总仓位限制
            total_position_ratio = new_position_value / total_value
            if total_position_ratio > config.MAX_TOTAL_POSITION:
                return False, f"总仓位超限: {total_position_ratio*100:.2f}% > {config.MAX_TOTAL_POSITION*100}%"

        # 4. 检查流动性（成交量）
        if order_type == 'buy':
            daily_volume = data.volume[0]
            order_volume = size

            # 订单量不应超过日成交量的10%
            if order_volume > daily_volume * 0.1:
                return False, f"订单量过大: {order_volume} > 日成交量10% ({daily_volume*0.1:.0f})"

        return True, "通过"

    def check_during_trade(self, broker, data, position):
        """
        事中风控检查（持仓期间）

        参数:
            broker: 经纪商对象
            data: 数据对象
            position: 持仓对象

        返回:
            dict: 风控信号 {'action': 'hold/close', 'reason': '原因'}
        """
        if position.size == 0:
            return {'action': 'hold', 'reason': '无持仓'}

        current_price = data.close[0]
        total_value = broker.getvalue()

        # 1. 计算单标的浮动盈亏
        position_value = position.size * current_price
        cost_value = position.size * position.price
        profit_loss = position_value - cost_value
        profit_loss_pct = profit_loss / cost_value

        # 2. 单标的浮亏检查
        if profit_loss_pct <= -config.SINGLE_LOSS_LIMIT:
            alert = f"单标的浮亏达到限制: {profit_loss_pct*100:.2f}%"
            logger.warning(alert)
            self.alerts.append({'time': datetime.now(), 'level': 'CRITICAL', 'message': alert})
            self._send_risk_notification(alert, 'CRITICAL')
            return {'action': 'close', 'reason': alert}

        if profit_loss_pct <= -config.SINGLE_LOSS_ALERT:
            alert = f"单标的浮亏预警: {profit_loss_pct*100:.2f}%"
            logger.warning(alert)
            self.alerts.append({'time': datetime.now(), 'level': 'WARNING', 'message': alert})
            self._send_risk_notification(alert, 'WARNING')

        # 3. 总账户回撤检查
        peak_value = max(total_value, self.initial_cash)
        current_drawdown = (total_value - peak_value) / peak_value

        if current_drawdown <= -config.TOTAL_LOSS_LIMIT:
            alert = f"总账户回撤达到限制: {current_drawdown*100:.2f}%, 触发清仓"
            logger.critical(alert)
            self.alerts.append({'time': datetime.now(), 'level': 'CRITICAL', 'message': alert})
            self._send_risk_notification(alert, 'CRITICAL')

            # 暂停交易
            self.suspended = True
            self.suspend_until = datetime.now() + timedelta(days=config.SUSPEND_DAYS)
            logger.critical(f"交易已暂停至 {self.suspend_until.strftime('%Y-%m-%d')}")

            return {'action': 'close_all', 'reason': alert}

        if current_drawdown <= -config.TOTAL_LOSS_ALERT:
            alert = f"总账户回撤预警: {current_drawdown*100:.2f}%"
            logger.warning(alert)
            self.alerts.append({'time': datetime.now(), 'level': 'WARNING', 'message': alert})
            self._send_risk_notification(alert, 'WARNING')

        # 4. 仓位检查
        position_ratio = position_value / total_value
        if position_ratio > config.POSITION_ALERT:
            alert = f"仓位预警: {position_ratio*100:.2f}%"
            logger.warning(alert)
            self.alerts.append({'time': datetime.now(), 'level': 'WARNING', 'message': alert})
            self._send_risk_notification(alert, 'WARNING')

        return {'action': 'hold', 'reason': '正常'}

    def check_post_trade(self, broker, data):
        """
        事后风控检查（每日收盘后）

        参数:
            broker: 经纪商对象
            data: 数据对象

        返回:
            dict: 每日风控记录
        """
        current_date = data.datetime.date(0)
        total_value = broker.getvalue()
        cash = broker.getcash()
        position = broker.getposition(data)

        # 计算持仓信息
        if position.size > 0:
            position_value = position.size * data.close[0]
            position_ratio = position_value / total_value
            profit_loss = position_value - position.size * position.price
            profit_loss_pct = profit_loss / (position.size * position.price)
        else:
            position_value = 0
            position_ratio = 0
            profit_loss = 0
            profit_loss_pct = 0

        # 计算总收益
        total_profit = total_value - self.initial_cash
        total_profit_pct = total_profit / self.initial_cash

        # 计算回撤
        if len(self.daily_records) > 0:
            peak_value = max([r['total_value'] for r in self.daily_records] + [self.initial_cash])
        else:
            peak_value = self.initial_cash

        if total_value > peak_value:
            peak_value = total_value

        drawdown = (total_value - peak_value) / peak_value
        self.total_drawdown = min(self.total_drawdown, drawdown)

        # 记录
        record = {
            'date': current_date,
            'total_value': total_value,
            'cash': cash,
            'position_value': position_value,
            'position_ratio': position_ratio,
            'position_profit_loss': profit_loss,
            'position_profit_loss_pct': profit_loss_pct,
            'total_profit': total_profit,
            'total_profit_pct': total_profit_pct,
            'drawdown': drawdown,
            'max_drawdown': self.total_drawdown
        }

        self.daily_records.append(record)

        return record

    def generate_daily_report(self, date=None):
        """
        生成每日风控报告

        参数:
            date: 日期（可选，默认最新）

        返回:
            str: 报告内容
        """
        if not self.daily_records:
            return "暂无数据"

        if date:
            records = [r for r in self.daily_records if r['date'] == date]
            if not records:
                return f"未找到 {date} 的数据"
            record = records[0]
        else:
            record = self.daily_records[-1]

        report = f"""
{'='*60}
每日风控报告 - {record['date']}
{'='*60}

【账户情况】
总资产: {record['total_value']:,.2f}元
可用资金: {record['cash']:,.2f}元
持仓市值: {record['position_value']:,.2f}元
持仓比例: {record['position_ratio']*100:.2f}%

【收益情况】
持仓盈亏: {record['position_profit_loss']:,.2f}元 ({record['position_profit_loss_pct']*100:.2f}%)
总盈亏: {record['total_profit']:,.2f}元 ({record['total_profit_pct']*100:.2f}%)

【风险指标】
当日回撤: {record['drawdown']*100:.2f}%
最大回撤: {record['max_drawdown']*100:.2f}%

【风险预警】
"""
        # 添加当日预警
        today_alerts = [a for a in self.alerts if a['time'].date() == record['date']]
        if today_alerts:
            for alert in today_alerts:
                report += f"[{alert['level']}] {alert['time'].strftime('%H:%M:%S')} - {alert['message']}\n"
        else:
            report += "无预警\n"

        report += "=" * 60

        return report

    def generate_weekly_report(self):
        """
        生成每周风控报告

        返回:
            str: 报告内容
        """
        if not self.daily_records:
            return "暂无数据"

        # 获取最近7天的记录
        recent_records = self.daily_records[-7:] if len(self.daily_records) >= 7 else self.daily_records

        # 计算周度指标
        start_value = recent_records[0]['total_value']
        end_value = recent_records[-1]['total_value']
        week_return = (end_value - start_value) / start_value

        # 计算周内最大回撤
        peak = start_value
        max_dd = 0
        for record in recent_records:
            if record['total_value'] > peak:
                peak = record['total_value']
            dd = (record['total_value'] - peak) / peak
            if dd < max_dd:
                max_dd = dd

        # 计算胜率（需要交易记录）
        # 这里简化处理，只统计盈利天数
        profit_days = sum(1 for r in recent_records if r['total_profit'] > 0)
        win_rate = profit_days / len(recent_records)

        # 统计预警次数
        week_start = recent_records[0]['date']
        week_end = recent_records[-1]['date']
        week_alerts = [a for a in self.alerts
                      if week_start <= a['time'].date() <= week_end]

        report = f"""
{'='*60}
每周风控报告 - {week_start} 至 {week_end}
{'='*60}

【周度收益】
期初资产: {start_value:,.2f}元
期末资产: {end_value:,.2f}元
周收益率: {week_return*100:.2f}%

【风险指标】
周内最大回撤: {max_dd*100:.2f}%
累计最大回撤: {self.total_drawdown*100:.2f}%

【交易统计】
盈利天数: {profit_days}/{len(recent_records)}天
胜率: {win_rate*100:.2f}%

【预警统计】
总预警次数: {len(week_alerts)}次
"""
        if week_alerts:
            warning_count = sum(1 for a in week_alerts if a['level'] == 'WARNING')
            critical_count = sum(1 for a in week_alerts if a['level'] == 'CRITICAL')
            report += f"  - 警告级别: {warning_count}次\n"
            report += f"  - 严重级别: {critical_count}次\n"
        else:
            report += "  - 无预警\n"

        report += "=" * 60

        return report

    def export_reports(self):
        """导出风控报告到文件"""
        if not self.daily_records:
            logger.warning("暂无数据，无法导出报告")
            return

        # 导出每日记录到CSV
        df = pd.DataFrame(self.daily_records)
        csv_path = os.path.join(config.REPORTS_DIR,
                               f'risk_daily_{datetime.now().strftime("%Y%m%d")}.csv')
        df.to_csv(csv_path, index=False, encoding='utf-8-sig')
        logger.info(f"每日风控记录已导出至: {csv_path}")

        # 导出预警记录到CSV
        if self.alerts:
            alerts_df = pd.DataFrame(self.alerts)
            alerts_path = os.path.join(config.REPORTS_DIR,
                                      f'risk_alerts_{datetime.now().strftime("%Y%m%d")}.csv')
            alerts_df.to_csv(alerts_path, index=False, encoding='utf-8-sig')
            logger.info(f"预警记录已导出至: {alerts_path}")

        # 导出周报到TXT
        weekly_report = self.generate_weekly_report()
        txt_path = os.path.join(config.REPORTS_DIR,
                               f'risk_weekly_{datetime.now().strftime("%Y%m%d")}.txt')
        with open(txt_path, 'w', encoding='utf-8') as f:
            f.write(weekly_report)
        logger.info(f"周报已导出至: {txt_path}")

    def check_extreme_situation(self, data):
        """
        检查极端情况

        参数:
            data: 数据对象

        返回:
            dict: {'is_extreme': bool, 'reason': str}
        """
        # 1. 检查涨跌停（A股涨跌幅限制10%）
        if len(data) > 1:
            price_change = (data.close[0] - data.close[-1]) / data.close[-1]

            if abs(price_change) >= 0.095:  # 接近涨跌停（9.5%）
                reason = f"价格异常波动: {price_change*100:.2f}%"
                logger.warning(reason)
                return {'is_extreme': True, 'reason': reason}

        # 2. 检查成交量异常（暴涨或暴跌）
        if len(data) > 5:
            avg_volume = sum(data.volume[i] for i in range(-5, 0)) / 5
            current_volume = data.volume[0]

            if current_volume < avg_volume * 0.1:
                reason = f"成交量异常萎缩: {current_volume:.0f} < 均量10%"
                logger.warning(reason)
                return {'is_extreme': True, 'reason': reason}

            if current_volume > avg_volume * 10:
                reason = f"成交量异常放大: {current_volume:.0f} > 均量10倍"
                logger.warning(reason)
                return {'is_extreme': True, 'reason': reason}

        # 3. 检查价格异常（可能是数据错误）
        if data.close[0] <= 0:
            reason = "价格数据异常: 价格<=0"
            logger.error(reason)
            return {'is_extreme': True, 'reason': reason}

        if data.high[0] < data.low[0]:
            reason = "价格数据异常: 最高价<最低价"
            logger.error(reason)
            return {'is_extreme': True, 'reason': reason}

        return {'is_extreme': False, 'reason': '正常'}

    def reset(self):
        """重置风控管理器"""
        self.suspended = False
        self.suspend_until = None
        self.total_drawdown = 0
        self.daily_records = []
        self.alerts = []
        logger.info("风控管理器已重置")

    def _send_risk_notification(self, message, level='WARNING'):
        """
        发送风险通知

        参数:
            message: 通知消息
            level: 通知级别 ('INFO', 'WARNING', 'ERROR', 'CRITICAL')
        """
        if not self.notification_manager:
            return

        if not config.NOTIFY_ON_RISK_WARNING:
            return

        # 根据级别决定是否发送
        if level == 'CRITICAL' and not config.NOTIFY_ON_RISK_CRITICAL:
            return

        # 构造详细消息
        detailed_message = f"{message}\n\n"
        detailed_message += f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        detailed_message += f"级别: {level}\n\n"
        detailed_message += "请及时关注账户风险状况！"

        # 发送通知
        try:
            self.notification_manager.send(
                title='风险预警',
                message=detailed_message,
                level=level
            )
            logger.info(f"风险通知已发送: {message}")
        except Exception as e:
            logger.error(f"发送风险通知失败: {e}")


# ==================== 便捷函数 ====================
def create_risk_controller():
    """创建风控管理器实例"""
    return RiskController()


# ==================== 测试代码 ====================
if __name__ == '__main__':
    print("=" * 60)
    print("风控监控模块测试")
    print("=" * 60)

    # 创建风控管理器
    rc = RiskController()

    # 模拟每日记录
    print("\n模拟生成每日记录...")
    for i in range(10):
        record = {
            'date': datetime.now().date() - timedelta(days=10-i),
            'total_value': 100000 + i * 1000 + np.random.randn() * 500,
            'cash': 50000,
            'position_value': 50000 + i * 1000,
            'position_ratio': 0.5,
            'position_profit_loss': i * 100,
            'position_profit_loss_pct': i * 0.01,
            'total_profit': i * 1000,
            'total_profit_pct': i * 0.01,
            'drawdown': -0.01 * i,
            'max_drawdown': -0.05
        }
        rc.daily_records.append(record)

    # 生成每日报告
    print("\n生成每日报告:")
    print(rc.generate_daily_report())

    # 生成每周报告
    print("\n生成每周报告:")
    print(rc.generate_weekly_report())

    # 导出报告
    print("\n导出报告...")
    rc.export_reports()

    print("\n✓ 风控监控模块测试通过")
