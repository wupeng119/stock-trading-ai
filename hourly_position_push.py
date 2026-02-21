"""
每小时推送持仓信息到微信
功能：
1. 每小时自动获取持仓信息
2. 计算实时盈亏
3. 推送到微信
4. 24小时不间断运行
"""

import time
import logging
import threading
from datetime import datetime
from pathlib import Path
import traceback

from wechat_notifier import WeChatNotifier
from live_trading import LiveTradingEngine
import config

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/hourly_position_push.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class HourlyPositionPush:
    """每小时持仓推送服务"""

    def __init__(self, interval=3600):
        """
        初始化服务
        Args:
            interval: 推送间隔（秒），默认3600秒（1小时）
        """
        self.interval = interval
        self.running = False
        self.wechat = WeChatNotifier()
        self.engine = None
        self.push_count = 0
        self.error_count = 0
        self.start_time = None

        logger.info(f"初始化每小时持仓推送服务，推送间隔: {interval}秒 ({interval/60:.1f}分钟)")

    def start(self):
        """启动服务"""
        if self.running:
            logger.warning("服务已在运行")
            return

        self.running = True
        self.start_time = datetime.now()

        logger.info("=" * 60)
        logger.info("🚀 启动每小时持仓推送服务")
        logger.info("=" * 60)

        # 初始化交易引擎
        try:
            self.engine = LiveTradingEngine(mode='simulation')
            self.engine.connect_broker()
            logger.info("✅ 交易引擎初始化成功")
        except Exception as e:
            logger.error(f"交易引擎初始化失败: {e}")
            self.engine = None

        # 发送启动通知
        self._send_startup_notification()

        # 立即推送一次
        logger.info("立即推送首次持仓信息...")
        self._push_positions()

        # 启动定时推送线程
        self.push_thread = threading.Thread(target=self._push_loop, daemon=True)
        self.push_thread.start()
        logger.info("✅ 定时推送线程已启动")

    def stop(self):
        """停止服务"""
        if not self.running:
            return

        logger.info("正在停止每小时持仓推送服务...")
        self.running = False

        # 发送停止通知
        runtime = datetime.now() - self.start_time
        self._send_notification(
            "⏹️ 持仓推送服务停止",
            f"服务已停止\n\n"
            f"运行时长: {self._format_duration(runtime)}\n"
            f"推送次数: {self.push_count}\n"
            f"错误次数: {self.error_count}"
        )

        logger.info("✅ 服务已停止")

    def _push_loop(self):
        """推送循环"""
        logger.info(f"推送循环已启动，间隔: {self.interval}秒")

        while self.running:
            try:
                time.sleep(self.interval)
                if self.running:
                    self._push_positions()

            except Exception as e:
                self.error_count += 1
                logger.error(f"推送循环错误: {e}")
                logger.error(traceback.format_exc())

    def _push_positions(self):
        """推送持仓信息"""
        try:
            logger.info("开始获取持仓信息...")

            # 获取账户信息
            account = self._get_account_info()

            # 获取持仓信息
            positions = self._get_positions()

            # 构建推送消息
            message = self._build_message(account, positions)

            # 推送到微信
            title = "📊 持仓实时信息"
            success = self.wechat.send(title, message, level='INFO')

            if success:
                self.push_count += 1
                logger.info(f"✅ 持仓信息推送成功 (第{self.push_count}次)")
            else:
                self.error_count += 1
                logger.error("❌ 持仓信息推送失败")

        except Exception as e:
            self.error_count += 1
            logger.error(f"推送持仓信息失败: {e}")
            logger.error(traceback.format_exc())

    def _get_account_info(self):
        """获取账户信息"""
        if self.engine:
            try:
                return self.engine.get_account_info()
            except Exception as e:
                logger.error(f"获取账户信息失败: {e}")
                return self._get_default_account()
        else:
            return self._get_default_account()

    def _get_positions(self):
        """获取持仓信息"""
        if self.engine:
            try:
                return self.engine.get_positions()
            except Exception as e:
                logger.error(f"获取持仓信息失败: {e}")
                return {}
        else:
            return {}

    def _get_default_account(self):
        """获取默认账户信息"""
        return {
            'total_value': 100000.0,
            'cash': 50000.0,
            'market_value': 50000.0,
            'total_profit': 0.0,
            'profit_pct': 0.0
        }

    def _build_message(self, account, positions):
        """构建推送消息"""
        now = datetime.now()

        message = f"""
## 更新时间
{now.strftime('%Y-%m-%d %H:%M:%S')}

## 💰 账户总览

- 总资产: ¥{account.get('total_value', 0):,.2f}
- 可用资金: ¥{account.get('cash', 0):,.2f}
- 持仓市值: ¥{account.get('market_value', 0):,.2f}
- 总盈亏: ¥{account.get('total_profit', 0):+,.2f}
- 盈亏率: {account.get('profit_pct', 0):+.2f}%

---

## 📈 持仓明细

持仓数量: {len(positions)} 只

"""

        if len(positions) == 0:
            message += "**当前无持仓**\n"
        else:
            # 按盈亏排序
            sorted_positions = sorted(
                positions.items(),
                key=lambda x: x[1].get('profit_pct', 0),
                reverse=True
            )

            for symbol, pos in sorted_positions:
                profit_pct = pos.get('profit_pct', 0)
                profit = pos.get('profit', 0)

                # 选择图标
                if profit_pct >= 5:
                    icon = "🟢"
                elif profit_pct >= 0:
                    icon = "🔵"
                elif profit_pct >= -5:
                    icon = "🟡"
                else:
                    icon = "🔴"

                message += f"""
### {icon} {symbol}
- 数量: {pos.get('quantity', 0):,} 股
- 成本: ¥{pos.get('cost_price', 0):.3f}
- 现价: ¥{pos.get('current_price', 0):.3f}
- 盈亏: ¥{profit:+,.2f} ({profit_pct:+.2f}%)
"""

                # 风险提示
                if profit_pct < -10:
                    message += "- ⚠️ **亏损较大，需关注**\n"
                elif profit_pct > 20:
                    message += "- ✅ **盈利良好，可考虑止盈**\n"

        message += f"""
---

## 📊 统计信息

- 推送次数: {self.push_count + 1}
- 运行时长: {self._format_duration(datetime.now() - self.start_time) if self.start_time else '刚启动'}
- 下次推送: {(now.timestamp() + self.interval).__format__('') if self.running else '已停止'}

---
*量化交易系统 - 每小时持仓推送*
"""

        return message

    def _send_startup_notification(self):
        """发送启动通知"""
        message = f"""
服务已启动，开始每小时推送持仓信息

**推送间隔**: {self.interval}秒 ({self.interval/60:.1f}分钟)
**启动时间**: {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}
**交易引擎**: {'✅ 已连接' if self.engine else '❌ 未连接（使用模拟数据）'}

首次推送将立即执行...
"""
        self._send_notification("🚀 持仓推送服务启动", message)

    def _send_notification(self, title, message):
        """发送通知"""
        try:
            self.wechat.send(title, message, level='INFO')
        except Exception as e:
            logger.error(f"发送通知失败: {e}")

    def _format_duration(self, duration):
        """格式化时长"""
        total_seconds = int(duration.total_seconds())
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        return f"{hours}小时{minutes}分钟"


def main():
    """主函数"""
    # 可以通过命令行参数设置推送间隔
    import sys

    interval = 3600  # 默认1小时
    if len(sys.argv) > 1:
        try:
            interval = int(sys.argv[1])
            logger.info(f"使用自定义推送间隔: {interval}秒")
        except ValueError:
            logger.warning(f"无效的间隔参数: {sys.argv[1]}，使用默认值3600秒")

    service = HourlyPositionPush(interval=interval)

    try:
        # 启动服务
        service.start()

        logger.info("=" * 60)
        logger.info("🤖 每小时持仓推送服务正在运行...")
        logger.info(f"⏰ 推送间隔: {interval}秒 ({interval/60:.1f}分钟)")
        logger.info("🛑 按 Ctrl+C 停止服务")
        logger.info("=" * 60)

        # 保持运行
        while True:
            time.sleep(60)

    except KeyboardInterrupt:
        logger.info("\n收到停止信号...")
        service.stop()
        logger.info("服务已停止")

    except Exception as e:
        logger.critical(f"服务异常: {e}")
        logger.critical(traceback.format_exc())
        service.stop()


if __name__ == '__main__':
    main()
