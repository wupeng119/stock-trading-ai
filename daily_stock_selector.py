"""
量化交易系统 - 定时选股和交易建议任务（升级版）
功能：
1. 每日早上9:00推荐3只优秀个股
2. 每日下午14:30根据实时行情推荐买卖操作
3. 整合机器学习和多数据源
4. 持仓管理和优化
"""

import schedule
import time
from datetime import datetime, time as dt_time
import logging
import os
import akshare as ak

import config
from stock_selector import StockSelector
from position_manager import PositionManager, format_position_message

# 导入通知系统
if config.ENABLE_NOTIFICATIONS:
    from notifier import NotificationManager
    if 'wechat' in config.NOTIFICATION_CHANNELS:
        from wechat_notifier import WeChatNotifier
    if 'email' in config.NOTIFICATION_CHANNELS:
        from email_notifier import EmailNotifier

# 配置日志
logger = logging.getLogger(__name__)


class DailyStockSelector:
    """每日选股和交易建议任务（升级版）"""

    def __init__(self, total_capital=1200000):
        """
        初始化

        参数:
            total_capital: 总资金（元）
        """
        # 初始化选股器（启用ML和多数据源）
        self.selector = StockSelector(stock_pool='hs300', use_ml=True, use_multi_source=True)

        # 初始化持仓管理器
        self.position_manager = PositionManager(total_capital=total_capital)

        # 初始化通知系统
        self.notification_manager = None
        if config.ENABLE_NOTIFICATIONS:
            self.notification_manager = NotificationManager()

            if 'wechat' in config.NOTIFICATION_CHANNELS:
                wechat_notifier = WeChatNotifier()
                self.notification_manager.add_notifier(wechat_notifier)

            if 'email' in config.NOTIFICATION_CHANNELS:
                email_notifier = EmailNotifier()
                self.notification_manager.add_notifier(email_notifier)

        logger.info("每日选股和交易建议任务初始化完成")

    def morning_recommendation(self):
        """
        早上9:00推荐任务
        推荐3只优秀个股
        """
        logger.info("=" * 60)
        logger.info(f"开始早盘选股推荐: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("=" * 60)

        try:
            # 选股
            selected_stocks = self.selector.select_stocks(top_n=3, min_score=40)

            if not selected_stocks:
                logger.warning("未找到符合条件的股票")
                return

            # 生成报告
            report = self._generate_morning_report(selected_stocks)

            # 保存报告
            report_file = os.path.join(
                config.REPORTS_DIR,
                f'morning_recommendation_{datetime.now().strftime("%Y%m%d")}.md'
            )

            with open(report_file, 'w', encoding='utf-8') as f:
                f.write(report)

            logger.info(f"早盘推荐报告已保存: {report_file}")

            # 发送通知
            if self.notification_manager:
                message = self._format_morning_message(selected_stocks)
                self.notification_manager.send(
                    title='📊 早盘选股推荐',
                    message=message,
                    level='INFO'
                )

            logger.info("早盘推荐完成")

        except Exception as e:
            logger.error(f"早盘推荐失败: {e}", exc_info=True)

    def afternoon_recommendation(self):
        """
        下午14:30交易建议任务
        根据实时行情推荐买卖操作
        """
        logger.info("=" * 60)
        logger.info(f"开始午盘交易建议: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("=" * 60)

        try:
            # 1. 获取推荐股票
            recommended_stocks = self.selector.select_stocks(top_n=5, min_score=40)

            if not recommended_stocks:
                logger.warning("未找到推荐股票")
                recommended_stocks = []

            # 2. 获取当前价格
            current_prices = self._get_current_prices()

            # 3. 计算持仓情况
            position_info = self.position_manager.calculate_position_value(current_prices)

            # 4. 生成交易建议
            suggestions = self.position_manager.optimize_positions(
                recommended_stocks,
                current_prices,
                max_single_position=0.15
            )

            # 5. 生成报告
            report = self._generate_afternoon_report(position_info, suggestions, recommended_stocks)

            # 保存报告
            report_file = os.path.join(
                config.REPORTS_DIR,
                f'afternoon_recommendation_{datetime.now().strftime("%Y%m%d_%H%M")}.md'
            )

            with open(report_file, 'w', encoding='utf-8') as f:
                f.write(report)

            logger.info(f"午盘建议报告已保存: {report_file}")

            # 发送通知
            if self.notification_manager:
                message = format_position_message(position_info, suggestions)
                self.notification_manager.send(
                    title='📊 午盘交易建议',
                    message=message,
                    level='INFO'
                )

            logger.info("午盘建议完成")

        except Exception as e:
            logger.error(f"午盘建议失败: {e}", exc_info=True)

    def _get_current_prices(self):
        """获取当前价格"""
        current_prices = {}

        try:
            # 获取所有持仓股票的当前价格
            for code in self.position_manager.positions.keys():
                try:
                    # 获取实时行情
                    df = ak.stock_zh_a_spot_em()
                    stock_data = df[df['代码'] == code]

                    if not stock_data.empty:
                        current_prices[code] = float(stock_data.iloc[0]['最新价'])
                except Exception as e:
                    logger.warning(f"获取{code}价格失败: {e}")

        except Exception as e:
            logger.error(f"获取当前价格失败: {e}")

        return current_prices

    def _format_morning_message(self, selected_stocks):
        """格式化早盘推荐消息"""
        msg = f"📊 早盘选股推荐 ({datetime.now().strftime('%Y-%m-%d')})\n\n"
        msg += f"🏆 Top {len(selected_stocks)} 推荐\n\n"

        for i, stock in enumerate(selected_stocks, 1):
            msg += f"{i}. {stock.get('name', stock['symbol'])} ({stock['symbol']}) - {stock['total_score']:.0f}分\n"
            msg += f"   当前价格: ¥{stock['latest_price']:.2f} ({stock['change_pct']:+.2f}%)\n"
            msg += f"   买入理由: {', '.join(stock['signals'][:3])}\n"

            # 显示各项评分
            msg += f"   技术: {stock.get('technical_score', 0)}分 | "
            msg += f"量价: {stock.get('volume_score', 0)}分 | "
            msg += f"基本面: {stock.get('fundamental_score', 0)}分"

            if stock.get('ml_score', 0) > 0:
                msg += f" | ML: {stock['ml_score']}分"

            msg += "\n\n"

        msg += "💡 建议：开盘后观察走势，择机买入\n"
        msg += f"💰 可用资金: ¥{self.position_manager.available_cash:,.2f}"

        return msg

    def _generate_morning_report(self, selected_stocks):
        """生成早盘推荐报告"""
        report = f"# 早盘选股推荐报告\n\n"
        report += f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"

        report += f"## 推荐股票\n\n"

        for i, stock in enumerate(selected_stocks, 1):
            report += f"### {i}. {stock.get('name', stock['symbol'])} ({stock['symbol']})\n\n"
            report += f"- **综合评分**: {stock['total_score']:.0f}分\n"
            report += f"- **当前价格**: ¥{stock['latest_price']:.2f}\n"
            report += f"- **涨跌幅**: {stock['change_pct']:+.2f}%\n"
            report += f"- **技术评分**: {stock.get('technical_score', 0)}分\n"
            report += f"- **量价评分**: {stock.get('volume_score', 0)}分\n"
            report += f"- **基本面评分**: {stock.get('fundamental_score', 0)}分\n"

            if stock.get('ml_score', 0) > 0:
                report += f"- **ML评分**: {stock['ml_score']}分\n"

            report += f"- **买入信号**: {', '.join(stock['signals'])}\n\n"

        return report

    def _generate_afternoon_report(self, position_info, suggestions, recommended_stocks):
        """生成午盘建议报告"""
        report = f"# 午盘交易建议报告\n\n"
        report += f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"

        # 账户情况
        report += f"## 账户情况\n\n"
        report += f"- **总资产**: ¥{position_info['总资产']:,.2f}\n"
        report += f"- **持仓市值**: ¥{position_info['总市值']:,.2f}\n"
        report += f"- **可用资金**: ¥{position_info['可用资金']:,.2f}\n"
        report += f"- **总盈亏**: ¥{position_info['总盈亏']:,.2f} ({position_info['总盈亏比例']:.2f}%)\n\n"

        # 当前持仓
        if position_info['持仓明细']:
            report += f"## 当前持仓\n\n"
            report += "| 股票 | 数量 | 成本价 | 现价 | 盈亏 | 盈亏比例 |\n"
            report += "|------|------|--------|------|------|----------|\n"

            for pos in position_info['持仓明细']:
                report += f"| {pos['名称']} ({pos['代码']}) | {pos['数量']} | "
                report += f"¥{pos['成本价']:.2f} | ¥{pos['当前价']:.2f} | "
                report += f"¥{pos['盈亏']:,.2f} | {pos['盈亏比例']:+.2f}% |\n"

            report += "\n"

        # 买入建议
        if suggestions['买入建议']:
            report += f"## 买入建议\n\n"
            for buy in suggestions['买入建议']:
                report += f"### {buy['名称']} ({buy['代码']})\n\n"
                report += f"- **建议数量**: {buy['数量']}股\n"
                report += f"- **参考价格**: ¥{buy['价格']:.2f}\n"
                report += f"- **所需资金**: ¥{buy['金额']:,.2f}\n"
                report += f"- **综合评分**: {buy['评分']}分\n"
                report += f"- **买入理由**: {buy['原因']}\n\n"

        # 卖出建议
        if suggestions['卖出建议']:
            report += f"## 卖出建议\n\n"
            for sell in suggestions['卖出建议']:
                report += f"### {sell['名称']} ({sell['代码']})\n\n"
                report += f"- **建议数量**: {sell['数量']}股\n"
                report += f"- **当前价格**: ¥{sell['当前价']:.2f}\n"
                report += f"- **卖出理由**: {sell['原因']}\n"
                report += f"- **预期收回**: ¥{sell['预期收回资金']:,.2f}\n\n"

        return report

    def schedule_tasks(self, morning_time="09:00", afternoon_time="14:30"):
        """
        设置定时任务

        参数:
            morning_time: 早盘推荐时间（格式：HH:MM）
            afternoon_time: 午盘建议时间（格式：HH:MM）
        """
        logger.info(f"设置定时任务:")
        logger.info(f"  早盘推荐: 每天 {morning_time}")
        logger.info(f"  午盘建议: 每天 {afternoon_time}")

        # 设置定时任务
        schedule.every().day.at(morning_time).do(self.morning_recommendation)
        schedule.every().day.at(afternoon_time).do(self.afternoon_recommendation)

        # 运行调度器
        logger.info("定时任务调度器启动，按 Ctrl+C 停止")

        try:
            while True:
                schedule.run_pending()
                time.sleep(60)  # 每分钟检查一次
        except KeyboardInterrupt:
            logger.info("\n定时任务调度器已停止")

    def run_morning_now(self):
        """立即运行一次早盘推荐"""
        logger.info("立即运行早盘推荐")
        self.morning_recommendation()

    def run_afternoon_now(self):
        """立即运行一次午盘建议"""
        logger.info("立即运行午盘建议")
        self.afternoon_recommendation()


# ==================== 主函数 ====================
def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description='每日选股和交易建议任务')
    parser.add_argument('--mode', type=str, default='schedule',
                       choices=['schedule', 'morning', 'afternoon', 'both'],
                       help='运行模式')
    parser.add_argument('--morning-time', type=str, default='09:00',
                       help='早盘推荐时间（HH:MM）')
    parser.add_argument('--afternoon-time', type=str, default='14:30',
                       help='午盘建议时间（HH:MM）')
    parser.add_argument('--capital', type=float, default=1200000,
                       help='总资金（元）')

    args = parser.parse_args()

    # 创建任务
    task = DailyStockSelector(total_capital=args.capital)

    if args.mode == 'morning':
        # 立即运行早盘推荐
        task.run_morning_now()
    elif args.mode == 'afternoon':
        # 立即运行午盘建议
        task.run_afternoon_now()
    elif args.mode == 'both':
        # 立即运行两次
        task.run_morning_now()
        print("\n" + "=" * 60 + "\n")
        task.run_afternoon_now()
    else:
        # 定时运行
        task.schedule_tasks(
            morning_time=args.morning_time,
            afternoon_time=args.afternoon_time
        )


if __name__ == '__main__':
    main()
