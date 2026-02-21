"""
智能选股与持仓管理系统
整合多数据源，实现每日选股推荐和持仓优化

功能：
1. 整合沪深、北京、指数、板块数据
2. 每天早上9点推荐3只优秀个股
3. 每天下午2:30实时推荐买卖操作
4. 持仓管理和优化
5. 微信自动推送
"""

import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging
from pathlib import Path
import json

from ml_continuous_learning import IntraDayDataLoader, FeatureEngineering, ContinuousLearningModel
import config

logger = logging.getLogger(__name__)


class MultiSourceDataLoader:
    """多数据源加载器"""

    def __init__(self, data_root_paths):
        """
        初始化多数据源加载器

        参数:
            data_root_paths: dict, 数据源路径字典
                {
                    'hushen': 'D:\\...\\A股_分时数据_沪深',
                    'beijing': 'D:\\...\\A股_分时数据_京市',
                    'index': 'D:\\...\\A股_分时数据_指数',
                    'sector': 'D:\\...\\通达信板块_分时数据'
                }
        """
        self.data_root_paths = data_root_paths
        self.loaders = {}

        for source_name, path in data_root_paths.items():
            if Path(path).exists():
                self.loaders[source_name] = IntraDayDataLoader(path)
                logger.info(f"初始化数据源: {source_name} - {path}")
            else:
                logger.warning(f"数据源不存在: {source_name} - {path}")

    def load_all_sources(self, timeframe='15分钟', years=None, use_cache=True):
        """
        加载所有数据源

        参数:
            timeframe: 时间周期
            years: 年份列表
            use_cache: 是否使用缓存

        返回:
            dict: {source_name: DataFrame}
        """
        all_data = {}

        for source_name, loader in self.loaders.items():
            logger.info(f"加载数据源: {source_name}")
            try:
                df = loader.load_data(
                    timeframe=timeframe,
                    years=years,
                    symbols=None,
                    use_cache=use_cache
                )
                if not df.empty:
                    df['数据源'] = source_name
                    all_data[source_name] = df
                    logger.info(f"  {source_name}: {len(df)} 条记录, {df['代码'].nunique()} 只股票")
            except Exception as e:
                logger.error(f"加载数据源 {source_name} 失败: {e}")
                continue

        return all_data

    def get_combined_data(self, timeframe='15分钟', years=None, use_cache=True):
        """
        获取合并后的所有数据

        返回:
            DataFrame: 合并后的数据
        """
        all_data = self.load_all_sources(timeframe, years, use_cache)

        if not all_data:
            logger.warning("没有加载到任何数据")
            return pd.DataFrame()

        # 合并所有数据
        combined = pd.concat(all_data.values(), ignore_index=True)
        logger.info(f"合并数据完成: {len(combined)} 条记录, {combined['代码'].nunique()} 只股票")

        return combined


class StockSelector:
    """智能选股器"""

    def __init__(self, ml_model=None):
        """
        初始化选股器

        参数:
            ml_model: 机器学习模型
        """
        self.ml_model = ml_model
        self.feature_engineering = FeatureEngineering()

    def calculate_stock_score(self, stock_data):
        """
        计算股票综合评分

        参数:
            stock_data: 单只股票的最新数据

        返回:
            float: 综合评分 (0-100)
        """
        score = 0
        reasons = []

        # 1. 技术指标评分 (40分)
        # 均线多头排列
        if 'MA5' in stock_data and 'MA10' in stock_data and 'MA20' in stock_data:
            if stock_data['MA5'] > stock_data['MA10'] > stock_data['MA20']:
                score += 10
                reasons.append("均线多头排列")

        # MACD金叉
        if 'MACD' in stock_data and 'MACD_Signal' in stock_data:
            if stock_data['MACD'] > stock_data['MACD_Signal'] and stock_data['MACD'] > 0:
                score += 10
                reasons.append("MACD金叉")

        # RSI适中
        if 'RSI' in stock_data:
            if 30 < stock_data['RSI'] < 70:
                score += 10
                reasons.append("RSI适中")
            elif stock_data['RSI'] < 30:
                score += 5
                reasons.append("RSI超卖")

        # 布林带位置
        if 'BB_Lower' in stock_data and 'BB_Upper' in stock_data:
            price = stock_data['收盘价']
            if stock_data['BB_Lower'] < price < stock_data['BB_Middle']:
                score += 10
                reasons.append("接近布林下轨")

        # 2. 成交量评分 (20分)
        if 'Volume_Ratio' in stock_data:
            if stock_data['Volume_Ratio'] > 1.5:
                score += 15
                reasons.append("成交量放大")
            elif stock_data['Volume_Ratio'] > 1.2:
                score += 10
                reasons.append("成交量温和放大")

        # 3. 趋势评分 (20分)
        if '涨幅' in stock_data:
            if 0 < stock_data['涨幅'] < 5:
                score += 15
                reasons.append("温和上涨")
            elif stock_data['涨幅'] > 5:
                score += 5
                reasons.append("强势上涨")

        # 4. ML预测评分 (20分)
        if self.ml_model is not None:
            try:
                # 准备特征
                features = self._prepare_features(stock_data)
                if features is not None:
                    prediction = self.ml_model.predict(features.reshape(1, -1), ensemble=True)
                    if prediction[0] == 1:
                        score += 20
                        reasons.append("ML预测盈利")
            except Exception as e:
                logger.warning(f"ML预测失败: {e}")

        return min(score, 100), reasons

    def _prepare_features(self, stock_data):
        """准备ML特征"""
        # 提取特征列
        feature_cols = [col for col in stock_data.index if col not in
                       ['时间', '代码', '名称', '数据源', 'Future_Return', 'Label']]

        try:
            features = stock_data[feature_cols].values
            return features
        except:
            return None

    def select_top_stocks(self, data, top_n=3, min_score=60):
        """
        选择Top N股票

        参数:
            data: DataFrame, 所有股票数据
            top_n: 选择数量
            min_score: 最低评分

        返回:
            list: [(股票代码, 股票名称, 评分, 原因)]
        """
        logger.info(f"开始选股，候选股票数: {data['代码'].nunique()}")

        # 按股票分组，取最新数据
        latest_data = data.sort_values('时间').groupby('代码').last()

        stock_scores = []

        for code, stock_data in latest_data.iterrows():
            try:
                score, reasons = self.calculate_stock_score(stock_data)

                if score >= min_score:
                    stock_scores.append({
                        '代码': code,
                        '名称': stock_data.get('名称', ''),
                        '评分': score,
                        '原因': reasons,
                        '当前价格': stock_data.get('收盘价', 0),
                        '涨幅': stock_data.get('涨幅', 0),
                        '成交量比': stock_data.get('Volume_Ratio', 0)
                    })
            except Exception as e:
                logger.warning(f"评分股票 {code} 失败: {e}")
                continue

        # 按评分排序
        stock_scores.sort(key=lambda x: x['评分'], reverse=True)

        logger.info(f"符合条件的股票数: {len(stock_scores)}")

        return stock_scores[:top_n]


class PositionManager:
    """持仓管理器"""

    def __init__(self, total_capital=1200000):
        """
        初始化持仓管理器

        参数:
            total_capital: 总资金（元）
        """
        self.total_capital = total_capital
        self.positions = {}  # {股票代码: {'数量': xxx, '成本': xxx, '当前价': xxx}}
        self.available_cash = total_capital

    def load_positions_from_image(self, image_path):
        """
        从持仓截图中加载持仓信息
        注：这里需要OCR识别，暂时提供手动输入接口

        参数:
            image_path: 持仓截图路径
        """
        logger.info(f"加载持仓信息: {image_path}")

        # TODO: 实现OCR识别持仓
        # 暂时返回示例数据，实际使用时需要手动输入或OCR识别
        logger.warning("持仓信息需要手动输入或OCR识别")

        return {}

    def set_positions(self, positions):
        """
        手动设置持仓

        参数:
            positions: dict, {股票代码: {'数量': xxx, '成本': xxx}}
        """
        self.positions = positions

        # 计算已用资金
        used_capital = sum(pos['数量'] * pos['成本'] for pos in positions.values())
        self.available_cash = self.total_capital - used_capital

        logger.info(f"持仓设置完成: {len(positions)} 只股票")
        logger.info(f"已用资金: {used_capital:,.2f} 元")
        logger.info(f"可用资金: {self.available_cash:,.2f} 元")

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
                '名称': pos.get('名称', ''),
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
        recommended_codes = {stock['代码'] for stock in recommended_stocks}

        # 1. 检查当前持仓，不在推荐列表中的考虑卖出
        for code, pos in self.positions.items():
            current_price = current_prices.get(code, pos['成本'])
            profit_pct = ((current_price - pos['成本']) / pos['成本']) * 100

            if code not in recommended_codes:
                # 不在推荐列表
                if profit_pct < -5:  # 亏损超过5%，建议止损
                    suggestions['卖出建议'].append({
                        '代码': code,
                        '名称': pos.get('名称', ''),
                        '数量': pos['数量'],
                        '原因': f'止损（亏损{profit_pct:.2f}%）',
                        '预期收回资金': pos['数量'] * current_price
                    })
                elif profit_pct > 15:  # 盈利超过15%，建议止盈
                    suggestions['卖出建议'].append({
                        '代码': code,
                        '名称': pos.get('名称', ''),
                        '数量': pos['数量'],
                        '原因': f'止盈（盈利{profit_pct:.2f}%）',
                        '预期收回资金': pos['数量'] * current_price
                    })
                else:
                    suggestions['持有建议'].append({
                        '代码': code,
                        '名称': pos.get('名称', ''),
                        '数量': pos['数量'],
                        '原因': '观察中'
                    })
            else:
                # 在推荐列表中，继续持有
                suggestions['持有建议'].append({
                    '代码': code,
                    '名称': pos.get('名称', ''),
                    '数量': pos['数量'],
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
            code = stock['代码']

            # 如果已持有，跳过
            if code in self.positions:
                continue

            # 计算建议买入数量
            price = stock['当前价格']
            if price <= 0:
                continue

            # 可买入金额
            buy_value = min(max_position_value, potential_cash * 0.3)  # 每次最多用30%可用资金

            # 计算股数（100股为1手）
            shares = int(buy_value / price / 100) * 100

            if shares >= 100:
                suggestions['买入建议'].append({
                    '代码': code,
                    '名称': stock['名称'],
                    '数量': shares,
                    '价格': price,
                    '金额': shares * price,
                    '原因': f"评分{stock['评分']}分: {', '.join(stock['原因'][:3])}"
                })

                potential_cash -= shares * price

        return suggestions


class TradingRecommendationSystem:
    """交易推荐系统"""

    def __init__(self, data_sources, ml_model_dir=None, total_capital=1200000):
        """
        初始化交易推荐系统

        参数:
            data_sources: dict, 数据源路径
            ml_model_dir: 模型目录
            total_capital: 总资金
        """
        self.data_loader = MultiSourceDataLoader(data_sources)
        self.ml_model = ContinuousLearningModel(ml_model_dir)
        self.stock_selector = StockSelector(self.ml_model)
        self.position_manager = PositionManager(total_capital)

        # 尝试加载已训练的模型
        try:
            self.ml_model.load_models()
            logger.info("ML模型加载成功")
        except:
            logger.warning("ML模型未加载，将使用纯技术指标选股")

    def morning_recommendation(self, timeframe='15分钟', top_n=3):
        """
        早盘推荐（9:00前）

        参数:
            timeframe: 时间周期
            top_n: 推荐数量

        返回:
            list: 推荐股票列表
        """
        logger.info("=" * 60)
        logger.info("开始早盘选股推荐")
        logger.info("=" * 60)

        # 加载最近数据
        current_year = datetime.now().year
        years = [current_year - 1, current_year]

        data = self.data_loader.get_combined_data(timeframe=timeframe, years=years)

        if data.empty:
            logger.error("数据加载失败")
            return []

        # 特征工程
        logger.info("计算技术指标...")
        data = self.stock_selector.feature_engineering.add_technical_indicators(data)
        data = self.stock_selector.feature_engineering.add_pattern_features(data)

        # 选股
        logger.info("开始选股...")
        top_stocks = self.stock_selector.select_top_stocks(data, top_n=top_n)

        logger.info(f"选股完成，推荐 {len(top_stocks)} 只股票")

        return top_stocks

    def afternoon_recommendation(self, current_positions, timeframe='15分钟'):
        """
        午盘推荐（14:30）

        参数:
            current_positions: dict, 当前持仓
            timeframe: 时间周期

        返回:
            dict: 交易建议
        """
        logger.info("=" * 60)
        logger.info("开始午盘交易推荐")
        logger.info("=" * 60)

        # 设置当前持仓
        self.position_manager.set_positions(current_positions)

        # 获取推荐股票
        top_stocks = self.morning_recommendation(timeframe=timeframe, top_n=5)

        # 获取当前价格
        current_prices = {}
        data = self.data_loader.get_combined_data(timeframe=timeframe, years=[datetime.now().year])

        if not data.empty:
            latest_prices = data.sort_values('时间').groupby('代码')['收盘价'].last()
            current_prices = latest_prices.to_dict()

        # 优化持仓
        suggestions = self.position_manager.optimize_positions(top_stocks, current_prices)

        # 计算持仓情况
        position_info = self.position_manager.calculate_position_value(current_prices)

        return {
            '推荐股票': top_stocks,
            '交易建议': suggestions,
            '持仓情况': position_info
        }


def format_recommendation_message(recommendation_type, data):
    """
    格式化推荐消息

    参数:
        recommendation_type: 'morning' 或 'afternoon'
        data: 推荐数据

    返回:
        str: 格式化的消息
    """
    if recommendation_type == 'morning':
        # 早盘推荐消息
        msg = f"📊 早盘选股推荐 ({datetime.now().strftime('%Y-%m-%d')})\n\n"
        msg += f"🏆 Top {len(data)} 推荐\n\n"

        for i, stock in enumerate(data, 1):
            msg += f"{i}. {stock['名称']} ({stock['代码']}) - {stock['评分']}分\n"
            msg += f"   当前价格: ¥{stock['当前价格']:.2f}\n"
            msg += f"   买入理由: {', '.join(stock['原因'][:3])}\n"
            if stock.get('涨幅'):
                msg += f"   涨幅: {stock['涨幅']:.2f}%\n"
            msg += "\n"

        return msg

    elif recommendation_type == 'afternoon':
        # 午盘推荐消息
        msg = f"📊 午盘交易建议 ({datetime.now().strftime('%Y-%m-%d %H:%M')})\n\n"

        # 持仓情况
        position_info = data['持仓情况']
        msg += f"💰 账户情况\n"
        msg += f"总资产: ¥{position_info['总资产']:,.2f}\n"
        msg += f"持仓市值: ¥{position_info['总市值']:,.2f}\n"
        msg += f"可用资金: ¥{position_info['可用资金']:,.2f}\n"
        msg += f"总盈亏: ¥{position_info['总盈亏']:,.2f} ({position_info['总盈亏比例']:.2f}%)\n\n"

        # 买入建议
        suggestions = data['交易建议']
        if suggestions['买入建议']:
            msg += f"📈 买入建议\n"
            for buy in suggestions['买入建议']:
                msg += f"• {buy['名称']} ({buy['代码']})\n"
                msg += f"  数量: {buy['数量']}股\n"
                msg += f"  价格: ¥{buy['价格']:.2f}\n"
                msg += f"  金额: ¥{buy['金额']:,.2f}\n"
                msg += f"  原因: {buy['原因']}\n\n"

        # 卖出建议
        if suggestions['卖出建议']:
            msg += f"📉 卖出建议\n"
            for sell in suggestions['卖出建议']:
                msg += f"• {sell['名称']} ({sell['代码']})\n"
                msg += f"  数量: {sell['数量']}股\n"
                msg += f"  原因: {sell['原因']}\n"
                msg += f"  预期收回: ¥{sell['预期收回资金']:,.2f}\n\n"

        # 持有建议
        if suggestions['持有建议']:
            msg += f"✋ 继续持有\n"
            for hold in suggestions['持有建议']:
                msg += f"• {hold['名称']} ({hold['代码']}): {hold['数量']}股\n"

        return msg


def main():
    """主函数：演示系统使用"""

    # 配置数据源
    data_sources = {
        'hushen': r'D:\BaiduNetdiskDownload\A股分时数据\A股_分时数据_沪深',
        'beijing': r'D:\BaiduNetdiskDownload\A股分时数据\A股_分时数据_京市',
        'index': r'D:\BaiduNetdiskDownload\A股分时数据\A股_分时数据_指数',
        'sector': r'D:\BaiduNetdiskDownload\A股分时数据\通达信板块_分时数据'
    }

    # 创建交易推荐系统
    system = TradingRecommendationSystem(
        data_sources=data_sources,
        total_capital=1200000
    )

    # 早盘推荐
    print("\n" + "=" * 60)
    print("早盘选股推荐")
    print("=" * 60)

    morning_stocks = system.morning_recommendation(top_n=3)

    msg = format_recommendation_message('morning', morning_stocks)
    print(msg)

    # 午盘推荐（需要先设置持仓）
    print("\n" + "=" * 60)
    print("午盘交易建议")
    print("=" * 60)

    # 示例持仓（实际使用时需要从持仓截图或手动输入）
    current_positions = {
        # 'sh600000': {'名称': '浦发银行', '数量': 10000, '成本': 6.50},
        # 'sz000001': {'名称': '平安银行', '数量': 5000, '成本': 12.30},
    }

    afternoon_data = system.afternoon_recommendation(current_positions)

    msg = format_recommendation_message('afternoon', afternoon_data)
    print(msg)


if __name__ == '__main__':
    main()
