"""
持仓管理系统
功能：管理当前持仓，提供买卖建议和持仓优化

升级内容：
1. 持仓跟踪和盈亏计算
2. 基于ML和技术指标的买卖建议
3. 持仓优化建议
4. 风险控制
"""

import pandas as pd
import numpy as np
from datetime import datetime
import logging
import json
from pathlib import Path

import config

logger = logging.getLogger(__name__)


class PositionManager:
    """持仓管理器"""

    def __init__(self, total_capital=1200000):
        """
        初始化持仓管理器

        参数:
            total_capital: 总资金（元）
        """
        self.total_capital = total_capital
        self.positions = {}  # {股票代码: {'名称': xxx, '数量': xxx, '成本': xxx}}
        self.available_cash = total_capital
        self.position_file = Path(config.DATA_DIR) / 'positions.json'

        # 尝试加载已保存的持仓
        self.load_positions()

        logger.info(f"持仓管理器初始化: 总资金={total_capital:,.2f}元")

    def load_positions(self):
        """从文件加载持仓"""
        if self.position_file.exists():
            try:
                with open(self.position_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.positions = data.get('positions', {})
                    self.available_cash = data.get('available_cash', self.total_capital)
                logger.info(f"持仓加载成功: {len(self.positions)} 只股票")
            except Exception as e:
                logger.error(f"加载持仓失败: {e}")

    def save_positions(self):
        """保存持仓到文件"""
        try:
            data = {
                'positions': self.positions,
                'available_cash': self.available_cash,
                'update_time': datetime.now().isoformat()
            }
            with open(self.position_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.info("持仓保存成功")
        except Exception as e:
            logger.error(f"保存持仓失败: {e}")

    def set_positions(self, positions):
        """
        手动设置持仓

        参数:
            positions: dict, {股票代码: {'名称': xxx, '数量': xxx, '成本': xxx}}
        """
        self.positions = positions

        # 计算已用资金
        used_capital = sum(pos['数量'] * pos['成本'] for pos in positions.values())
        self.available_cash = self.total_capital - used_capital

        logger.info(f"持仓设置完成: {len(positions)} 只股票")
        logger.info(f"已用资金: {used_capital:,.2f} 元")
        logger.info(f"可用资金: {self.available_cash:,.2f} 元")

        # 保存
        self.save_positions()

    def add_position(self, code, name, quantity, price):
        """
        添加持仓

        参数:
            code: 股票代码
            name: 股票名称
            quantity: 数量
            price: 成本价
        """
        cost = quantity * price

        if cost > self.available_cash:
            logger.warning(f"资金不足，无法买入 {name}")
            return False

        if code in self.positions:
            # 已有持仓，计算平均成本
            old_pos = self.positions[code]
            total_quantity = old_pos['数量'] + quantity
            total_cost = old_pos['数量'] * old_pos['成本'] + cost
            avg_cost = total_cost / total_quantity

            self.positions[code] = {
                '名称': name,
                '数量': total_quantity,
                '成本': avg_cost
            }
        else:
            # 新建持仓
            self.positions[code] = {
                '名称': name,
                '数量': quantity,
                '成本': price
            }

        self.available_cash -= cost
        logger.info(f"买入成功: {name} {quantity}股 @{price:.2f}")

        self.save_positions()
        return True

    def remove_position(self, code, quantity=None):
        """
        减少或清空持仓

        参数:
            code: 股票代码
            quantity: 卖出数量，None表示全部卖出
        """
        if code not in self.positions:
            logger.warning(f"没有持仓: {code}")
            return False

        pos = self.positions[code]

        if quantity is None or quantity >= pos['数量']:
            # 全部卖出
            del self.positions[code]
            logger.info(f"清仓: {pos['名称']} {pos['数量']}股")
        else:
            # 部分卖出
            pos['数量'] -= quantity
            logger.info(f"卖出: {pos['名称']} {quantity}股，剩余{pos['数量']}股")

        self.save_positions()
        return True

    def calculate_position_value(self, current_prices):
        """
        计算持仓市值

        参数:
            current_prices: dict, {股票代码: 当前价格}

        返回:
            dict: 持仓详情
        """
        position_details = []
        total_market_value = 0
        total_profit = 0

        for code, pos in self.positions.items():
            current_price = current_prices.get(code, pos['成本'])

            market_value = pos['数量'] * current_price
            cost_value = pos['数量'] * pos['成本']
            profit = market_value - cost_value
            profit_pct = (profit / cost_value) * 100 if cost_value > 0 else 0

            position_details.append({
                '代码': code,
                '名称': pos['名称'],
                '数量': pos['数量'],
                '成本价': pos['成本'],
                '当前价': current_price,
                '市值': market_value,
                '盈亏': profit,
                '盈亏比例': profit_pct
            })

            total_market_value += market_value
            total_profit += profit

        total_assets = total_market_value + self.available_cash

        return {
            '持仓明细': position_details,
            '总市值': total_market_value,
            '可用资金': self.available_cash,
            '总资产': total_assets,
            '总盈亏': total_profit,
            '总盈亏比例': (total_profit / (total_assets - total_profit)) * 100 if total_assets > total_profit else 0
        }

    def optimize_positions(self, recommended_stocks, current_prices, max_single_position=0.15):
        """
        优化持仓建议

        参数:
            recommended_stocks: list, 推荐股票列表
            current_prices: dict, 当前价格
            max_single_position: 单只股票最大仓位比例

        返回:
            dict: 优化建议
        """
        suggestions = {
            '买入建议': [],
            '卖出建议': [],
            '持有建议': []
        }

        # 计算当前持仓情况
        position_info = self.calculate_position_value(current_prices)

        # 推荐股票代码集合
        recommended_codes = {stock['symbol'] for stock in recommended_stocks}

        # 1. 检查当前持仓
        for code, pos in self.positions.items():
            current_price = current_prices.get(code, pos['成本'])
            profit_pct = ((current_price - pos['成本']) / pos['成本']) * 100

            if code not in recommended_codes:
                # 不在推荐列表
                if profit_pct < -5:  # 亏损超过5%，建议止损
                    suggestions['卖出建议'].append({
                        '代码': code,
                        '名称': pos['名称'],
                        '数量': pos['数量'],
                        '当前价': current_price,
                        '原因': f'止损（亏损{profit_pct:.2f}%）',
                        '预期收回资金': pos['数量'] * current_price
                    })
                elif profit_pct > 15:  # 盈利超过15%，建议止盈
                    suggestions['卖出建议'].append({
                        '代码': code,
                        '名称': pos['名称'],
                        '数量': pos['数量'],
                        '当前价': current_price,
                        '原因': f'止盈（盈利{profit_pct:.2f}%）',
                        '预期收回资金': pos['数量'] * current_price
                    })
                else:
                    suggestions['持有建议'].append({
                        '代码': code,
                        '名称': pos['名称'],
                        '数量': pos['数量'],
                        '当前价': current_price,
                        '盈亏': profit_pct,
                        '原因': '观察中'
                    })
            else:
                # 在推荐列表中，继续持有
                suggestions['持有建议'].append({
                    '代码': code,
                    '名称': pos['名称'],
                    '数量': pos['数量'],
                    '当前价': current_price,
                    '盈亏': profit_pct,
                    '原因': '符合推荐条件'
                })

        # 2. 推荐新股票买入
        # 计算卖出后可用资金
        potential_cash = self.available_cash
        for sell in suggestions['卖出建议']:
            potential_cash += sell['预期收回资金']

        # 为每只推荐股票分配资金
        max_position_value = self.total_capital * max_single_position

        for stock in recommended_stocks:
            code = stock['symbol']

            # 如果已持有，跳过
            if code in self.positions:
                continue

            # 计算建议买入数量
            price = stock.get('latest_price', 0)
            if price <= 0:
                continue

            # 可买入金额
            buy_value = min(max_position_value, potential_cash * 0.3)  # 每次最多用30%可用资金

            # 计算股数（100股为1手）
            shares = int(buy_value / price / 100) * 100

            if shares >= 100:
                suggestions['买入建议'].append({
                    '代码': code,
                    '名称': stock.get('name', ''),
                    '数量': shares,
                    '价格': price,
                    '金额': shares * price,
                    '评分': stock.get('total_score', 0),
                    '原因': ', '.join(stock.get('signals', [])[:3])
                })

                potential_cash -= shares * price

        return suggestions


def format_position_message(position_info, suggestions):
    """
    格式化持仓和建议消息

    参数:
        position_info: 持仓信息
        suggestions: 交易建议

    返回:
        str: 格式化的消息
    """
    msg = f"📊 持仓报告 ({datetime.now().strftime('%Y-%m-%d %H:%M')})\n\n"

    # 账户情况
    msg += f"💰 账户情况\n"
    msg += f"总资产: ¥{position_info['总资产']:,.2f}\n"
    msg += f"持仓市值: ¥{position_info['总市值']:,.2f}\n"
    msg += f"可用资金: ¥{position_info['可用资金']:,.2f}\n"
    msg += f"总盈亏: ¥{position_info['总盈亏']:,.2f} ({position_info['总盈亏比例']:.2f}%)\n\n"

    # 当前持仓
    if position_info['持仓明细']:
        msg += f"📋 当前持仓\n"
        for pos in position_info['持仓明细']:
            msg += f"• {pos['名称']} ({pos['代码']})\n"
            msg += f"  数量: {pos['数量']}股 | 成本: ¥{pos['成本价']:.2f} | 现价: ¥{pos['当前价']:.2f}\n"
            msg += f"  盈亏: ¥{pos['盈亏']:,.2f} ({pos['盈亏比例']:+.2f}%)\n\n"

    # 买入建议
    if suggestions['买入建议']:
        msg += f"📈 买入建议\n"
        for buy in suggestions['买入建议']:
            msg += f"• {buy['名称']} ({buy['代码']})\n"
            msg += f"  数量: {buy['数量']}股 | 价格: ¥{buy['价格']:.2f} | 金额: ¥{buy['金额']:,.2f}\n"
            msg += f"  评分: {buy['评分']}分 | 原因: {buy['原因']}\n\n"

    # 卖出建议
    if suggestions['卖出建议']:
        msg += f"📉 卖出建议\n"
        for sell in suggestions['卖出建议']:
            msg += f"• {sell['名称']} ({sell['代码']})\n"
            msg += f"  数量: {sell['数量']}股 | 现价: ¥{sell['当前价']:.2f}\n"
            msg += f"  原因: {sell['原因']} | 预期收回: ¥{sell['预期收回资金']:,.2f}\n\n"

    # 持有建议
    if suggestions['持有建议']:
        msg += f"✋ 继续持有\n"
        for hold in suggestions['持有建议']:
            msg += f"• {hold['名称']} ({hold['代码']}): {hold['数量']}股 ({hold['盈亏']:+.2f}%)\n"

    return msg
