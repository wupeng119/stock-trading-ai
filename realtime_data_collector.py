"""
实时数据采集服务
功能：持续采集实时行情数据，供持续学习服务使用
不进行学习，只负责数据采集和存储
"""

import time
import logging
import json
import threading
from datetime import datetime
from pathlib import Path
from collections import deque
import warnings
warnings.filterwarnings('ignore')

from sina_data_fetcher import SinaDataFetcher
from wechat_notifier import WeChatNotifier

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/realtime_data_collector.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class RealtimeDataCollector:
    """实时数据采集器"""

    def __init__(self):
        """初始化采集器"""
        self.running = False
        self.data_fetcher = SinaDataFetcher()
        self.wechat = WeChatNotifier()

        # 监控的股票列表
        self.watch_list = self._load_watch_list()

        # 实时数据缓存
        self.realtime_data = {code: deque(maxlen=500) for code in self.watch_list}

        # 采集配置
        self.update_interval = 60  # 每60秒采集一次
        self.save_interval = 300  # 每5分钟保存一次

        # 数据存储目录
        self.data_dir = Path('data/realtime_data')
        self.data_dir.mkdir(exist_ok=True)

        # 统计信息
        self.stats = {
            'total_updates': 0,
            'total_data_points': 0,
            'start_time': None,
            'last_update_time': None,
            'last_save_time': None
        }

        logger.info("实时数据采集器初始化完成")

    def _load_watch_list(self):
        """加载监控股票列表"""
        watch_list = []

        # 1. 加载持仓股票
        try:
            with open('data/positions.json', 'r', encoding='utf-8') as f:
                positions = json.load(f)
                for code in positions.get('positions', {}).keys():
                    if code.startswith('sh'):
                        watch_list.append(code[2:] + '.SH')
                    elif code.startswith('sz'):
                        watch_list.append(code[2:] + '.SZ')
        except Exception as e:
            logger.warning(f"加载持仓失败: {e}")

        # 2. 加载推荐股票
        recommended = ['300750.SZ', '600519.SH', '601318.SH', '300308.SZ', '601899.SH']
        watch_list.extend(recommended)

        # 3. 加载沪深300成分股（前50只）
        try:
            from stock_selector import StockSelector
            selector = StockSelector(stock_pool='hs300', use_ml=False, use_multi_source=False)
            selector.get_stock_pool()
            watch_list.extend(selector.stock_list[:50])
        except Exception as e:
            logger.warning(f"加载沪深300失败: {e}")

        # 去重
        watch_list = list(set(watch_list))

        logger.info(f"监控股票列表: {len(watch_list)} 只")
        return watch_list

    def start(self):
        """启动采集器"""
        if self.running:
            logger.warning("采集器已在运行中")
            return

        self.running = True
        self.stats['start_time'] = datetime.now()

        logger.info("=" * 80)
        logger.info("实时数据采集器启动")
        logger.info("=" * 80)
        logger.info(f"监控股票: {len(self.watch_list)} 只")
        logger.info(f"采集间隔: {self.update_interval}秒")
        logger.info(f"保存间隔: {self.save_interval}秒")

        # 启动后台线程
        threading.Thread(target=self._collect_loop, daemon=True, name="CollectThread").start()
        threading.Thread(target=self._save_loop, daemon=True, name="SaveThread").start()

        logger.info("后台线程已启动")

        # 发送启动通知
        self._send_notification("实时数据采集器已启动", f"""
采集器已成功启动，开始采集实时行情数据。

**配置信息**:
- 监控股票: {len(self.watch_list)} 只
- 采集间隔: {self.update_interval}秒
- 保存间隔: {self.save_interval/60:.1f}分钟

数据将供持续学习服务使用。
""")

    def stop(self):
        """停止采集器"""
        if not self.running:
            logger.warning("采集器未在运行")
            return

        logger.info("正在停止实时数据采集器...")
        self.running = False

        # 保存最终数据
        self._save_data()

        logger.info("=" * 80)
        logger.info("实时数据采集器已停止")
        logger.info("=" * 80)
        logger.info(f"总采集次数: {self.stats['total_updates']}")
        logger.info(f"总数据点: {self.stats['total_data_points']}")

        # 发送停止通知
        self._send_notification("实时数据采集器已停止", f"""
采集器已停止。

**统计信息**:
- 总采集次数: {self.stats['total_updates']}
- 总数据点: {self.stats['total_data_points']}
- 运行时长: {self._get_runtime()}
""")

    def _collect_loop(self):
        """数据采集循环"""
        while self.running:
            try:
                logger.info("-" * 80)
                logger.info(f"采集行情 #{self.stats['total_updates'] + 1}")

                # 批量获取行情
                quotes = self.data_fetcher.get_multiple_quotes(self.watch_list)

                # 更新缓存
                update_count = 0
                for code, quote in quotes.items():
                    if quote and quote['price'] > 0:
                        data_point = {
                            'time': datetime.now().isoformat(),
                            'price': quote['price'],
                            'change_pct': quote['change_pct'],
                            'volume': quote.get('volume', 0),
                            'amount': quote.get('amount', 0),
                            'high': quote.get('high', 0),
                            'low': quote.get('low', 0),
                            'open': quote.get('open', 0)
                        }
                        self.realtime_data[code].append(data_point)
                        update_count += 1

                self.stats['total_updates'] += 1
                self.stats['total_data_points'] += update_count
                self.stats['last_update_time'] = datetime.now()

                logger.info(f"采集完成: {update_count}/{len(self.watch_list)} 只")

            except Exception as e:
                logger.error(f"采集异常: {e}", exc_info=True)

            # 等待下一次采集
            time.sleep(self.update_interval)

    def _save_loop(self):
        """数据保存循环"""
        while self.running:
            time.sleep(self.save_interval)

            try:
                self._save_data()
            except Exception as e:
                logger.error(f"保存数据异常: {e}", exc_info=True)

    def _convert_to_serializable(self, obj):
        """
        递归转换对象为可JSON序列化的格式

        参数:
            obj: 要转换的对象

        返回:
            可序列化的对象
        """
        if isinstance(obj, datetime):
            return obj.strftime('%Y-%m-%d %H:%M:%S')
        elif isinstance(obj, dict):
            return {key: self._convert_to_serializable(value) for key, value in obj.items()}
        elif isinstance(obj, (list, tuple)):
            return [self._convert_to_serializable(item) for item in obj]
        elif isinstance(obj, deque):
            return [self._convert_to_serializable(item) for item in obj]
        else:
            return obj

    def _save_data(self):
        """保存实时数据"""
        try:
            # 更新保存时间（在序列化之前）
            self.stats['last_save_time'] = datetime.now()

            # 转换为可序列化格式
            data_to_save = {}
            for code, data_queue in self.realtime_data.items():
                if len(data_queue) > 0:
                    data_to_save[code] = list(data_queue)

            # 保存到文件
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = self.data_dir / f'realtime_data_{timestamp}.json'

            # 转换所有数据为可序列化格式（包括stats中的datetime对象）
            serializable_data = {
                'timestamp': timestamp,
                'stats': self._convert_to_serializable(self.stats),
                'data': self._convert_to_serializable(data_to_save)
            }

            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(serializable_data, f, ensure_ascii=False, indent=2)

            # 同时保存最新数据（供学习服务读取）
            latest_file = self.data_dir / 'latest_realtime_data.json'
            with open(latest_file, 'w', encoding='utf-8') as f:
                json.dump(serializable_data, f, ensure_ascii=False, indent=2)

            logger.info(f"数据已保存: {filename.name}")
            logger.info(f"数据点数: {sum(len(d) for d in data_to_save.values())}")

        except Exception as e:
            logger.error(f"保存数据失败: {e}", exc_info=True)

    def _send_notification(self, title, message):
        """发送微信通知"""
        try:
            if self.wechat.is_enabled():
                self.wechat.send(title, message, level='INFO')
        except Exception as e:
            logger.error(f"发送通知失败: {e}")

    def _get_runtime(self):
        """获取运行时长"""
        if self.stats['start_time']:
            delta = datetime.now() - self.stats['start_time']
            hours = delta.total_seconds() / 3600
            return f"{hours:.1f} 小时"
        return "未知"


if __name__ == '__main__':
    try:
        collector = RealtimeDataCollector()
        collector.start()

        logger.info("\n实时数据采集器正在运行...")
        logger.info("按 Ctrl+C 停止\n")

        # 保持运行
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        logger.info("\n收到停止信号...")
        collector.stop()
        logger.info("采集器已停止")
    except Exception as e:
        logger.error(f"采集器异常: {e}", exc_info=True)
