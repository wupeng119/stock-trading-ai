"""
综合交易服务 - 自动运行版本
功能：
1. 实时下载股市行情数据
2. 机器学习模型持续优化
3. 定时推送股票推荐（每2小时一次）
"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import time
import schedule
import logging
from datetime import datetime
from pathlib import Path
import json

# 导入配置
try:
    import service_config as svc_config
except:
    svc_config = None

# 配置日志
log_dir = Path('logs')
log_dir.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_dir / 'integrated_service.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class IntegratedTradingService:
    """综合交易服务"""

    def __init__(self):
        """初始化服务"""
        self.is_running = False
        self.data_dir = Path('data')
        self.data_dir.mkdir(exist_ok=True)

        # 加载配置
        self.sendkey = getattr(svc_config, 'SERVERCHAN_SENDKEY', '') if svc_config else ''
        self.push_time = getattr(svc_config, 'PUSH_TIME', '14:30') if svc_config else '14:30'

        # 服务状态
        self.status = {
            'service_start_time': None,
            'last_data_update': None,
            'last_ml_training': None,
            'last_recommendation_push': None,
            'total_updates': 0,
            'total_trainings': 0,
            'total_pushes': 0
        }

        # 机器学习配置
        self.ml_enabled = True
        self.ml_training_interval = 6  # 每6小时训练一次

        logger.info("=" * 80)
        logger.info("🚀 综合交易服务初始化")
        logger.info("=" * 80)
        logger.info(f"微信推送: {'已配置' if self.sendkey else '未配置'}")
        logger.info(f"推送时间: {self.push_time}")
        logger.info(f"机器学习: {'已启用 (每6小时)' if self.ml_enabled else '未启用'}")

    def download_realtime_data(self):
        """下载实时行情数据"""
        logger.info("\n📊 下载实时行情数据")

        try:
            from sina_data_fetcher import SinaDataFetcher

            # 读取持仓股票
            positions_file = self.data_dir / 'positions.json'
            if not positions_file.exists():
                logger.warning("持仓文件不存在，跳过数据下载")
                return False

            with open(positions_file, 'r', encoding='utf-8') as f:
                positions_data = json.load(f)

            positions = positions_data['positions']

            # 准备股票代码列表
            symbols = []
            for code in positions.keys():
                if code.startswith('sh'):
                    ts_code = code[2:] + '.SH'
                elif code.startswith('sz'):
                    ts_code = code[2:] + '.SZ'
                else:
                    ts_code = code
                symbols.append(ts_code)

            # 获取实时行情
            fetcher = SinaDataFetcher()
            quotes = fetcher.get_multiple_quotes(symbols)

            if quotes:
                # 保存数据
                save_data = {
                    'update_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'quotes': {}
                }

                for symbol, quote in quotes.items():
                    save_data['quotes'][symbol] = {
                        'name': quote.get('name'),
                        'price': quote.get('price'),
                        'change_pct': quote.get('change_pct'),
                        'volume': quote.get('volume'),
                        'date': quote.get('date'),
                        'time': quote.get('time')
                    }

                # 保存到文件
                data_file = self.data_dir / 'latest_market_data.json'
                with open(data_file, 'w', encoding='utf-8') as f:
                    json.dump(save_data, f, ensure_ascii=False, indent=2)

                logger.info(f"✓ 成功下载 {len(quotes)} 只股票的实时数据")

                self.status['last_data_update'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                self.status['total_updates'] += 1

                return True
            else:
                logger.warning("未获取到任何行情数据")
                return False

        except Exception as e:
            logger.error(f"下载数据失败: {e}")
            return False

    def train_ml_model(self):
        """训练机器学习模型"""
        if not self.ml_enabled:
            logger.info("机器学习未启用，跳过训练")
            return False

        logger.info("\n" + "=" * 80)
        logger.info("🤖 开始机器学习模型训练")
        logger.info("=" * 80)

        try:
            # 检查是否有本地数据
            from pathlib import Path
            data_root = Path(r'D:\BaiduNetdiskDownload\A股分时数据\A股_分时数据_沪深')

            if not data_root.exists():
                logger.warning("本地数据目录不存在，跳过模型训练")
                logger.info(f"数据路径: {data_root}")
                return False

            # 导入训练模块
            from ml_auto_learning_service import AutoLearningService

            logger.info("初始化机器学习服务...")
            service = AutoLearningService()

            logger.info("开始训练模型...")
            success = service.run_once()

            if success:
                logger.info("✓ 模型训练完成")
                self.status['last_ml_training'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                self.status['total_trainings'] += 1
                return True
            else:
                logger.warning("模型训练失败")
                return False

        except Exception as e:
            logger.error(f"模型训练失败: {e}")
            import traceback
            traceback.print_exc()
            return False

    def generate_stock_recommendations(self):
        """生成股票推荐"""
        logger.info("\n📈 生成股票推荐")

        try:
            from tushare_data import TushareDataFetcher
            import config

            fetcher = TushareDataFetcher()

            # 获取沪深300成分股
            stock_pool = fetcher.get_stock_pool('hs300')

            if not stock_pool:
                logger.warning("无法获取股票池")
                return []

            logger.info(f"分析股票池: {len(stock_pool)} 只股票")

            recommendations = []

            # 简单筛选：选择最近表现较好的股票
            for i, ts_code in enumerate(stock_pool[:50]):  # 只分析前50只
                try:
                    data = fetcher.fetch_stock_data(ts_code, days=30)

                    if data is not None and len(data) >= 20:
                        # 计算简单指标
                        latest = data.iloc[-1]
                        ma5 = data['close'].tail(5).mean()
                        ma10 = data['close'].tail(10).mean()
                        ma20 = data['close'].tail(20).mean()

                        current_price = latest['close']

                        # 简单选股条件：价格在均线之上，且均线多头排列
                        if current_price > ma5 > ma10 > ma20:
                            change_pct = data['change_pct'].tail(5).mean()

                            if change_pct > 0:  # 最近5天平均上涨
                                info = fetcher.get_stock_basic_info(ts_code)

                                recommendations.append({
                                    'code': ts_code,
                                    'name': info.get('name', 'N/A'),
                                    'price': current_price,
                                    'ma5': ma5,
                                    'ma10': ma10,
                                    'ma20': ma20,
                                    'avg_change_5d': change_pct,
                                    'reason': '均线多头排列，短期趋势向上'
                                })

                    if i % 10 == 0:
                        logger.info(f"已分析 {i}/50 只股票...")

                except Exception as e:
                    continue

            # 按平均涨幅排序，取前5只
            recommendations.sort(key=lambda x: x['avg_change_5d'], reverse=True)
            top_recommendations = recommendations[:5]

            logger.info(f"✓ 生成 {len(top_recommendations)} 只推荐股票")

            return top_recommendations

        except Exception as e:
            logger.error(f"生成推荐失败: {e}")
            return []

    def push_recommendations(self):
        """推送股票推荐"""
        logger.info("\n📱 推送股票推荐")

        try:
            # 生成推荐
            recommendations = self.generate_stock_recommendations()

            if not recommendations:
                logger.warning("没有生成推荐，跳过推送")
                return False

            # 格式化推荐信息
            push_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

            message = f"📊 股票推荐 ({push_time})\n\n"
            message += "=" * 40 + "\n\n"

            for i, rec in enumerate(recommendations, 1):
                message += f"{i}. {rec['name']} ({rec['code']})\n"
                message += f"   当前价: ¥{rec['price']:.2f}\n"
                message += f"   MA5: ¥{rec['ma5']:.2f}\n"
                message += f"   MA10: ¥{rec['ma10']:.2f}\n"
                message += f"   5日均涨: {rec['avg_change_5d']:+.2f}%\n"
                message += f"   推荐理由: {rec['reason']}\n\n"

            message += "=" * 40 + "\n"
            message += "⚠️ 仅供参考，投资需谨慎\n"

            # 保存推荐到文件
            rec_file = self.data_dir / f'recommendations_{datetime.now().strftime("%Y%m%d_%H%M%S")}.txt'
            with open(rec_file, 'w', encoding='utf-8') as f:
                f.write(message)

            logger.info(f"✓ 推荐已保存到: {rec_file}")

            # 打印推荐
            print("\n" + message)

            # 尝试微信推送
            if self.sendkey:
                try:
                    import requests
                    url = f"https://sctapi.ftqq.com/{self.sendkey}.send"
                    data = {
                        'title': f'📊 股票推荐 {datetime.now().strftime("%H:%M")}',
                        'desp': message.replace('\n', '\n\n')
                    }
                    response = requests.post(url, data=data, timeout=10)

                    if response.status_code == 200:
                        logger.info("✓ 微信推送成功")
                    else:
                        logger.warning("微信推送失败")
                except Exception as e:
                    logger.warning(f"微信推送失败: {e}")

            self.status['last_recommendation_push'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            self.status['total_pushes'] += 1

            return True

        except Exception as e:
            logger.error(f"推送失败: {e}")
            return False

    def scheduled_push(self):
        """定时推送股票推荐"""
        current_time = datetime.now()

        # 检查是否是交易日（周一到周五）
        if current_time.weekday() >= 5:
            logger.info("今天是周末，跳过推送")
            return

        # 检查是否在交易时间内（9:30-15:00）
        current_hour = current_time.hour
        current_minute = current_time.minute

        # 9:30 = 9*60+30 = 570分钟, 15:00 = 15*60 = 900分钟
        current_minutes = current_hour * 60 + current_minute

        if current_minutes < 570 or current_minutes > 900:
            logger.info("非交易时间，跳过推送")
            return

        logger.info("执行定时股票推荐推送")
        self.push_recommendations()

    def save_status(self):
        """保存服务状态"""
        try:
            status_file = self.data_dir / 'service_status.json'
            with open(status_file, 'w', encoding='utf-8') as f:
                json.dump(self.status, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"保存状态失败: {e}")

    def start(self):
        """启动服务"""
        logger.info("\n" + "=" * 80)
        logger.info("🚀 启动综合交易服务")
        logger.info("=" * 80)

        self.is_running = True
        self.status['service_start_time'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        # 立即执行一次数据下载
        logger.info("\n执行初始数据下载...")
        self.download_realtime_data()

        # 立即执行一次推荐推送
        logger.info("\n执行初始股票推荐...")
        self.push_recommendations()

        # 设置定时任务
        # 1. 每5分钟下载一次实时数据（交易时间）
        schedule.every(5).minutes.do(self.download_realtime_data)

        # 2. 每2小时推送一次股票推荐
        schedule.every(2).hours.do(self.scheduled_push)

        # 3. 每6小时训练一次机器学习模型
        if self.ml_enabled:
            schedule.every(self.ml_training_interval).hours.do(self.train_ml_model)

        # 4. 每小时保存一次状态
        schedule.every(1).hours.do(self.save_status)

        logger.info("\n" + "=" * 80)
        logger.info("✅ 服务已启动")
        logger.info("=" * 80)
        logger.info("定时任务:")
        logger.info("  • 实时数据下载: 每5分钟")
        logger.info("  • 股票推荐推送: 每2小时（交易时间内）")
        if self.ml_enabled:
            logger.info(f"  • 机器学习训练: 每{self.ml_training_interval}小时")
        logger.info("  • 状态保存: 每小时")
        logger.info("  • 状态保存: 每小时")
        logger.info("=" * 80)
        logger.info("按 Ctrl+C 停止服务")
        logger.info("=" * 80)

        # 持续运行
        try:
            while self.is_running:
                schedule.run_pending()
                time.sleep(30)  # 每30秒检查一次
        except KeyboardInterrupt:
            logger.info("\n" + "=" * 80)
            logger.info("⏹️  正在停止服务...")
            logger.info("=" * 80)
            self.is_running = False
            self.save_status()
            logger.info("✓ 服务已停止")


def main():
    """主函数"""
    print("\n" + "=" * 80)
    print("🎯 综合交易服务 - 积极学习模式")
    print("=" * 80)
    print()
    print("功能:")
    print("  ✓ 实时下载股市行情数据（每5分钟）")
    print("  ✓ 定时推送股票推荐（每2小时）")
    print("  ✓ 机器学习持续优化（每6小时）")
    print("  ✓ 自动保存服务状态")
    print()
    print("=" * 80)
    print()

    # 启动服务
    service = IntegratedTradingService()
    service.start()


if __name__ == '__main__':
    main()
