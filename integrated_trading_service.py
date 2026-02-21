"""
综合交易服务
功能：
1. 实时下载股市行情数据
2. 机器学习模型持续优化
3. 定时推送股票推荐（下午2:30）
"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import time
import schedule
import logging
from datetime import datetime, time as dt_time
from pathlib import Path
import json
import threading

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

        logger.info("=" * 80)
        logger.info("🚀 综合交易服务初始化")
        logger.info("=" * 80)

    def download_realtime_data(self):
        """下载实时行情数据"""
        logger.info("\n" + "=" * 80)
        logger.info("📊 开始下载实时行情数据")
        logger.info("=" * 80)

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
                logger.info(f"✓ 数据已保存到: {data_file}")

                self.status['last_data_update'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                self.status['total_updates'] += 1

                return True
            else:
                logger.warning("未获取到任何行情数据")
                return False

        except Exception as e:
            logger.error(f"下载数据失败: {e}")
            import traceback
            traceback.print_exc()
            return False

    def train_ml_model(self):
        """训练机器学习模型"""
        logger.info("\n" + "=" * 80)
        logger.info("🤖 开始机器学习模型训练")
        logger.info("=" * 80)

        try:
            # 检查是否有本地数据
            data_root = Path(r'D:\BaiduNetdiskDownload\A股分时数据\A股_分时数据_沪深')
            if not data_root.exists():
                logger.warning("本地数据目录不存在，跳过模型训练")
                logger.info("如需训练模型，请确保数据目录存在")
                return False

            # 导入训练模块
            from ml_auto_learning_service import AutoLearningService

            service = AutoLearningService()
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
        logger.info("\n" + "=" * 80)
        logger.info("📈 生成股票推荐")
        logger.info("=" * 80)

        try:
            # 这里可以集成您的选股策略
            # 暂时使用简单的技术分析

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
                        logger.info(f"已分析 {i}/{50} 只股票...")

                except Exception as e:
                    continue

            # 按平均涨幅排序，取前10只
            recommendations.sort(key=lambda x: x['avg_change_5d'], reverse=True)
            top_recommendations = recommendations[:10]

            logger.info(f"✓ 生成 {len(top_recommendations)} 只推荐股票")

            return top_recommendations

        except Exception as e:
            logger.error(f"生成推荐失败: {e}")
            import traceback
            traceback.print_exc()
            return []

    def push_recommendations(self):
        """推送股票推荐"""
        logger.info("\n" + "=" * 80)
        logger.info("📱 推送股票推荐")
        logger.info("=" * 80)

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

            # 尝试微信推送（如果配置了）
            try:
                sendkey_file = self.data_dir / 'serverchan_sendkey.txt'
                if sendkey_file.exists():
                    with open(sendkey_file, 'r', encoding='utf-8') as f:
                        sendkey = f.read().strip()

                    if sendkey:
                        import requests
                        url = f"https://sctapi.ftqq.com/{sendkey}.send"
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
            import traceback
            traceback.print_exc()
            return False

    def scheduled_afternoon_push(self):
        """下午2:30定时推送"""
        current_time = datetime.now()

        # 检查是否是交易日（周一到周五）
        if current_time.weekday() >= 5:
            logger.info("今天是周末，跳过推送")
            return

        logger.info("执行下午2:30定时推送")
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

        # 设置定时任务
        # 1. 每5分钟下载一次实时数据（交易时间）
        schedule.every(5).minutes.do(self.download_realtime_data)

        # 2. 每天凌晨2点训练模型
        schedule.every().day.at("02:00").do(self.train_ml_model)

        # 3. 每天下午2:30推送股票推荐
        schedule.every().day.at("14:30").do(self.scheduled_afternoon_push)

        # 4. 每小时保存一次状态
        schedule.every(1).hours.do(self.save_status)

        logger.info("\n" + "=" * 80)
        logger.info("✅ 服务已启动")
        logger.info("=" * 80)
        logger.info("定时任务:")
        logger.info("  • 实时数据下载: 每5分钟")
        logger.info("  • 模型训练: 每天凌晨2:00")
        logger.info("  • 股票推荐推送: 每天下午14:30")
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
    print("🎯 综合交易服务")
    print("=" * 80)
    print()
    print("功能:")
    print("  ✓ 实时下载股市行情数据")
    print("  ✓ 机器学习模型持续优化")
    print("  ✓ 定时推送股票推荐（下午2:30）")
    print()
    print("=" * 80)
    print()

    # 检查配置
    print("检查配置...")

    # 检查Tushare token
    try:
        import config
        token = getattr(config, 'TUSHARE_TOKEN', '')
        if token:
            print(f"✓ Tushare Token: {token[:10]}...")
        else:
            print("⚠️  Tushare Token未配置（部分功能可能受限）")
    except:
        print("⚠️  配置文件未找到")

    print()

    # 询问是否配置微信推送
    print("=" * 80)
    print("微信推送配置（可选）")
    print("=" * 80)
    print()
    print("如需微信推送，请访问: https://sct.ftqq.com/")
    print("1. 微信扫码登录")
    print("2. 复制SendKey")
    print()

    sendkey = input("请输入SendKey（直接回车跳过）: ").strip()

    if sendkey:
        # 保存SendKey
        data_dir = Path('data')
        data_dir.mkdir(exist_ok=True)
        sendkey_file = data_dir / 'serverchan_sendkey.txt'
        with open(sendkey_file, 'w', encoding='utf-8') as f:
            f.write(sendkey)
        print("✓ SendKey已保存")
    else:
        print("跳过微信推送配置")

    print()

    # 启动服务
    service = IntegratedTradingService()
    service.start()


if __name__ == '__main__':
    main()
