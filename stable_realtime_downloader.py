"""
稳定的实时股票数据下载器
特点：
1. 不间断下载 - 24小时持续运行
2. 自动重连 - 网络故障自动恢复
3. 错误处理 - 完善的异常处理机制
4. 数据备份 - 定期保存，防止数据丢失
5. 状态监控 - 实时监控运行状态
6. 多数据源 - 新浪财经 + akshare备用
"""

import time
import logging
import json
import threading
from datetime import datetime, time as dt_time
from pathlib import Path
from collections import deque
import warnings
import traceback
import sys
warnings.filterwarnings('ignore')

from sina_data_fetcher import SinaDataFetcher
try:
    from wechat_notifier import WeChatNotifier
    WECHAT_AVAILABLE = True
except:
    WECHAT_AVAILABLE = False

# 配置日志
log_dir = Path('logs')
log_dir.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/stable_downloader.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class StableRealtimeDownloader:
    """稳定的实时数据下载器"""

    def __init__(self, update_interval=60, save_interval=300):
        """
        初始化下载器

        参数:
            update_interval: 更新间隔（秒），默认60秒
            save_interval: 保存间隔（秒），默认300秒（5分钟）
        """
        self.running = False
        self.paused = False

        # 数据获取器
        self.data_fetcher = SinaDataFetcher(timeout=10, retry_times=5)

        # 微信通知
        self.wechat = WeChatNotifier() if WECHAT_AVAILABLE else None

        # 监控股票列表
        self.watch_list = self._load_watch_list()

        # 实时数据缓存（每只股票保存最近1000条数据）
        self.realtime_data = {code: deque(maxlen=1000) for code in self.watch_list}

        # 配置
        self.update_interval = update_interval
        self.save_interval = save_interval
        self.max_retry = 10  # 最大重试次数
        self.retry_delay = 30  # 重试延迟（秒）

        # 数据存储
        self.data_dir = Path('data/realtime_stable')
        self.data_dir.mkdir(exist_ok=True, parents=True)

        # 备份目录
        self.backup_dir = Path('data/realtime_backup')
        self.backup_dir.mkdir(exist_ok=True, parents=True)

        # 统计信息
        self.stats = {
            'start_time': None,
            'total_updates': 0,
            'successful_updates': 0,
            'failed_updates': 0,
            'total_data_points': 0,
            'last_update_time': None,
            'last_save_time': None,
            'last_error': None,
            'consecutive_errors': 0,
            'uptime_seconds': 0
        }

        # 线程
        self.threads = []

        logger.info("=" * 80)
        logger.info("稳定实时数据下载器初始化")
        logger.info("=" * 80)
        logger.info(f"监控股票: {len(self.watch_list)} 只")
        logger.info(f"更新间隔: {self.update_interval}秒")
        logger.info(f"保存间隔: {self.save_interval}秒")
        logger.info(f"数据缓存: 每只股票最多1000条")

    def _load_watch_list(self):
        """加载监控股票列表"""
        watch_list = []

        # 1. 从持仓文件加载
        try:
            positions_file = Path('data/positions.json')
            if positions_file.exists():
                with open(positions_file, 'r', encoding='utf-8') as f:
                    positions = json.load(f)
                    for code in positions.get('positions', {}).keys():
                        if code.startswith('sh'):
                            watch_list.append(code[2:] + '.SH')
                        elif code.startswith('sz'):
                            watch_list.append(code[2:] + '.SZ')
                logger.info(f"从持仓加载 {len(watch_list)} 只股票")
        except Exception as e:
            logger.warning(f"加载持仓失败: {e}")

        # 2. 添加热门股票
        hot_stocks = [
            '600519.SH',  # 贵州茅台
            '601318.SH',  # 中国平安
            '600036.SH',  # 招商银行
            '000858.SZ',  # 五粮液
            '300750.SZ',  # 宁德时代
            '600900.SH',  # 长江电力
            '601888.SH',  # 中国中免
            '000333.SZ',  # 美的集团
            '002594.SZ',  # 比亚迪
            '600276.SH',  # 恒瑞医药
        ]
        watch_list.extend(hot_stocks)

        # 3. 添加沪深300成分股（前30只）
        hs300_stocks = [
            '600000.SH', '600009.SH', '600010.SH', '600015.SH', '600016.SH',
            '600018.SH', '600019.SH', '600025.SH', '600028.SH', '600029.SH',
            '600030.SH', '600031.SH', '600036.SH', '600048.SH', '600050.SH',
            '600104.SH', '600109.SH', '600111.SH', '600115.SH', '600150.SH',
            '600196.SH', '600276.SH', '600309.SH', '600346.SH', '600406.SH',
            '600438.SH', '600519.SH', '600547.SH', '600585.SH', '600588.SH',
        ]
        watch_list.extend(hs300_stocks)

        # 去重并排序
        watch_list = sorted(list(set(watch_list)))

        logger.info(f"总监控股票: {len(watch_list)} 只")
        return watch_list

    def start(self):
        """启动下载器"""
        if self.running:
            logger.warning("下载器已在运行中")
            return

        self.running = True
        self.paused = False
        self.stats['start_time'] = datetime.now()

        logger.info("=" * 80)
        logger.info("稳定实时数据下载器启动")
        logger.info("=" * 80)
        logger.info(f"启动时间: {self.stats['start_time'].strftime('%Y-%m-%d %H:%M:%S')}")

        # 启动数据采集线程
        collect_thread = threading.Thread(
            target=self._collect_loop,
            daemon=True,
            name="DataCollectThread"
        )
        collect_thread.start()
        self.threads.append(collect_thread)

        # 启动数据保存线程
        save_thread = threading.Thread(
            target=self._save_loop,
            daemon=True,
            name="DataSaveThread"
        )
        save_thread.start()
        self.threads.append(save_thread)

        # 启动状态监控线程
        monitor_thread = threading.Thread(
            target=self._monitor_loop,
            daemon=True,
            name="StatusMonitorThread"
        )
        monitor_thread.start()
        self.threads.append(monitor_thread)

        logger.info(f"已启动 {len(self.threads)} 个后台线程")

        # 发送启动通知
        self._send_notification(
            "实时数据下载器已启动",
            f"监控 {len(self.watch_list)} 只股票\n"
            f"更新间隔: {self.update_interval}秒\n"
            f"24小时不间断运行"
        )

        logger.info("下载器启动完成，开始采集数据...")

    def stop(self):
        """停止下载器"""
        if not self.running:
            logger.warning("下载器未在运行")
            return

        logger.info("正在停止下载器...")
        self.running = False

        # 等待线程结束
        for thread in self.threads:
            thread.join(timeout=5)

        # 保存最终数据
        self._save_data()

        # 计算运行时长
        if self.stats['start_time']:
            uptime = datetime.now() - self.stats['start_time']
            self.stats['uptime_seconds'] = uptime.total_seconds()

        logger.info("=" * 80)
        logger.info("下载器已停止")
        logger.info("=" * 80)
        self._print_stats()

        # 发送停止通知
        self._send_notification(
            "实时数据下载器已停止",
            f"运行时长: {self.stats['uptime_seconds']/3600:.1f}小时\n"
            f"总更新次数: {self.stats['total_updates']}\n"
            f"成功次数: {self.stats['successful_updates']}\n"
            f"失败次数: {self.stats['failed_updates']}"
        )

    def pause(self):
        """暂停下载"""
        self.paused = True
        logger.info("下载器已暂停")

    def resume(self):
        """恢复下载"""
        self.paused = False
        logger.info("下载器已恢复")

    def _collect_loop(self):
        """数据采集循环"""
        logger.info("数据采集线程启动")

        retry_count = 0

        while self.running:
            try:
                # 检查是否暂停
                if self.paused:
                    time.sleep(5)
                    continue

                # 检查是否在交易时间
                if not self._is_trading_time():
                    logger.info("非交易时间，等待...")
                    time.sleep(60)
                    continue

                # 采集数据
                success = self._collect_data()

                if success:
                    retry_count = 0
                    self.stats['consecutive_errors'] = 0
                    self.stats['successful_updates'] += 1
                else:
                    retry_count += 1
                    self.stats['consecutive_errors'] += 1
                    self.stats['failed_updates'] += 1

                    if retry_count >= self.max_retry:
                        logger.error(f"连续失败 {retry_count} 次，发送告警")
                        self._send_notification(
                            "数据采集告警",
                            f"连续失败 {retry_count} 次\n"
                            f"最后错误: {self.stats['last_error']}"
                        )
                        retry_count = 0
                        time.sleep(self.retry_delay)

                self.stats['total_updates'] += 1

                # 等待下次更新
                time.sleep(self.update_interval)

            except KeyboardInterrupt:
                logger.info("收到停止信号")
                break
            except Exception as e:
                logger.error(f"采集循环异常: {e}")
                logger.error(traceback.format_exc())
                self.stats['last_error'] = str(e)
                time.sleep(self.retry_delay)

        logger.info("数据采集线程结束")

    def _collect_data(self):
        """采集一次数据"""
        try:
            success_count = 0
            fail_count = 0

            for symbol in self.watch_list:
                try:
                    # 获取实时行情
                    quote = self.data_fetcher.get_realtime_quote(symbol)

                    if quote:
                        # 添加时间戳
                        quote['timestamp'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

                        # 存入缓存
                        self.realtime_data[symbol].append(quote)

                        success_count += 1
                        self.stats['total_data_points'] += 1
                    else:
                        fail_count += 1

                    # 避免请求过快
                    time.sleep(0.1)

                except Exception as e:
                    logger.warning(f"获取 {symbol} 数据失败: {e}")
                    fail_count += 1

            self.stats['last_update_time'] = datetime.now()

            success_rate = success_count / len(self.watch_list) * 100
            logger.info(
                f"数据采集完成: 成功 {success_count}/{len(self.watch_list)} "
                f"({success_rate:.1f}%), 失败 {fail_count}"
            )

            # 如果成功率低于50%，认为失败
            return success_rate >= 50

        except Exception as e:
            logger.error(f"采集数据异常: {e}")
            logger.error(traceback.format_exc())
            self.stats['last_error'] = str(e)
            return False

    def _save_loop(self):
        """数据保存循环"""
        logger.info("数据保存线程启动")

        while self.running:
            try:
                time.sleep(self.save_interval)

                if not self.paused:
                    self._save_data()
                    self._backup_data()

            except Exception as e:
                logger.error(f"保存循环异常: {e}")
                logger.error(traceback.format_exc())

        logger.info("数据保存线程结束")

    def _save_data(self):
        """保存数据到文件"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

            # 保存每只股票的数据
            for symbol, data in self.realtime_data.items():
                if len(data) == 0:
                    continue

                # 文件名：股票代码_日期.json
                filename = f"{symbol.replace('.', '_')}_{datetime.now().strftime('%Y%m%d')}.json"
                filepath = self.data_dir / filename

                # 读取已有数据
                existing_data = []
                if filepath.exists():
                    try:
                        with open(filepath, 'r', encoding='utf-8') as f:
                            existing_data = json.load(f)
                    except:
                        pass

                # 合并新数据
                existing_data.extend(list(data))

                # 保存
                with open(filepath, 'w', encoding='utf-8') as f:
                    json.dump(existing_data, f, ensure_ascii=False, indent=2)

            self.stats['last_save_time'] = datetime.now()
            logger.info(f"数据已保存: {len(self.realtime_data)} 只股票")

        except Exception as e:
            logger.error(f"保存数据失败: {e}")
            logger.error(traceback.format_exc())

    def _backup_data(self):
        """备份数据"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_file = self.backup_dir / f"backup_{timestamp}.json"

            # 备份统计信息和部分数据
            backup_data = {
                'timestamp': timestamp,
                'stats': self.stats.copy(),
                'watch_list': self.watch_list,
                'data_summary': {
                    symbol: len(data)
                    for symbol, data in self.realtime_data.items()
                }
            }

            with open(backup_file, 'w', encoding='utf-8') as f:
                json.dump(backup_data, f, ensure_ascii=False, indent=2)

            logger.info(f"数据已备份: {backup_file.name}")

            # 清理旧备份（保留最近10个）
            backups = sorted(self.backup_dir.glob('backup_*.json'))
            if len(backups) > 10:
                for old_backup in backups[:-10]:
                    old_backup.unlink()
                    logger.info(f"删除旧备份: {old_backup.name}")

        except Exception as e:
            logger.error(f"备份数据失败: {e}")

    def _monitor_loop(self):
        """状态监控循环"""
        logger.info("状态监控线程启动")

        while self.running:
            try:
                time.sleep(600)  # 每10分钟检查一次

                # 检查是否长时间未更新
                if self.stats['last_update_time']:
                    time_since_update = (datetime.now() - self.stats['last_update_time']).total_seconds()

                    if time_since_update > 300:  # 超过5分钟
                        logger.warning(f"警告: 已 {time_since_update/60:.1f} 分钟未更新数据")

                        if time_since_update > 600:  # 超过10分钟
                            self._send_notification(
                                "数据更新告警",
                                f"已 {time_since_update/60:.1f} 分钟未更新数据\n"
                                "请检查网络连接和程序状态"
                            )

                # 打印状态
                self._print_stats()

            except Exception as e:
                logger.error(f"监控循环异常: {e}")

        logger.info("状态监控线程结束")

    def _is_trading_time(self):
        """检查是否在交易时间"""
        now = datetime.now()
        current_time = now.time()

        # 周末不交易
        if now.weekday() >= 5:
            return False

        # 交易时间：9:15-11:30, 13:00-15:00
        morning_start = dt_time(9, 15)
        morning_end = dt_time(11, 30)
        afternoon_start = dt_time(13, 0)
        afternoon_end = dt_time(15, 0)

        is_trading = (
            (morning_start <= current_time <= morning_end) or
            (afternoon_start <= current_time <= afternoon_end)
        )

        return is_trading

    def _send_notification(self, title, message):
        """发送通知"""
        try:
            if self.wechat:
                self.wechat.send(title, message)
        except Exception as e:
            logger.warning(f"发送通知失败: {e}")

    def _print_stats(self):
        """打印统计信息"""
        logger.info("=" * 80)
        logger.info("运行状态")
        logger.info("=" * 80)

        if self.stats['start_time']:
            uptime = datetime.now() - self.stats['start_time']
            logger.info(f"运行时长: {uptime}")

        logger.info(f"总更新次数: {self.stats['total_updates']}")
        logger.info(f"成功次数: {self.stats['successful_updates']}")
        logger.info(f"失败次数: {self.stats['failed_updates']}")
        logger.info(f"数据点总数: {self.stats['total_data_points']}")
        logger.info(f"连续错误: {self.stats['consecutive_errors']}")

        if self.stats['last_update_time']:
            logger.info(f"最后更新: {self.stats['last_update_time'].strftime('%Y-%m-%d %H:%M:%S')}")

        if self.stats['last_save_time']:
            logger.info(f"最后保存: {self.stats['last_save_time'].strftime('%Y-%m-%d %H:%M:%S')}")

        # 数据缓存统计
        total_cached = sum(len(data) for data in self.realtime_data.values())
        logger.info(f"缓存数据: {total_cached} 条")

        logger.info("=" * 80)

    def get_latest_data(self, symbol):
        """获取指定股票的最新数据"""
        if symbol in self.realtime_data and len(self.realtime_data[symbol]) > 0:
            return self.realtime_data[symbol][-1]
        return None

    def get_historical_data(self, symbol, count=100):
        """获取指定股票的历史数据"""
        if symbol in self.realtime_data:
            data = list(self.realtime_data[symbol])
            return data[-count:] if len(data) > count else data
        return []


def main():
    """主函数"""
    logger.info("=" * 80)
    logger.info("稳定实时数据下载器")
    logger.info("=" * 80)

    # 创建下载器
    downloader = StableRealtimeDownloader(
        update_interval=60,   # 每60秒更新一次
        save_interval=300     # 每5分钟保存一次
    )

    try:
        # 启动下载器
        downloader.start()

        # 保持运行
        logger.info("下载器正在运行，按 Ctrl+C 停止...")
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        logger.info("\n收到停止信号")
    except Exception as e:
        logger.error(f"程序异常: {e}")
        logger.error(traceback.format_exc())
    finally:
        downloader.stop()


if __name__ == '__main__':
    main()
