"""
后台股票数据下载服务
24小时持续运行，下载2020-2025年股票数据

功能:
- 持续下载历史数据（2020-2025）
- 每日自动更新最新数据
- 支持多只股票并发下载
- 完整的错误处理和重试
- 详细的日志记录
- 优雅的启动/停止
"""

import sys
import time
import logging
from datetime import datetime, timedelta
from pathlib import Path
import signal
import json
import os

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

import config
from async_data_fetcher import AsyncTushareDataFetcher
import asyncio
import pandas as pd

# 配置日志
log_dir = Path(__file__).parent / 'logs'
log_dir.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_dir / f'background_service_{datetime.now().strftime("%Y%m%d")}.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class BackgroundDataService:
    """后台数据下载服务"""

    def __init__(self):
        """初始化服务"""
        self.is_running = False
        self.fetcher = AsyncTushareDataFetcher(max_concurrent=10)

        # 数据配置
        self.start_date = '20200101'  # 2020年开始
        self.end_date = '20251231'    # 2025年结束
        self.data_dir = Path(__file__).parent / 'data' / 'historical'
        self.data_dir.mkdir(parents=True, exist_ok=True)

        # 状态文件
        self.status_file = Path(__file__).parent / 'data' / 'download_status.json'

        # 股票池（沪深300成分股）
        self.stock_pool = self._load_stock_pool()

        # 下载状态
        self.download_status = self._load_status()

        # 注册信号处理
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

        logger.info("=" * 70)
        logger.info("后台数据下载服务初始化完成")
        logger.info(f"数据范围: {self.start_date} - {self.end_date}")
        logger.info(f"股票数量: {len(self.stock_pool)}")
        logger.info(f"数据目录: {self.data_dir}")
        logger.info("=" * 70)

    def _load_stock_pool(self):
        """加载股票池"""
        # 默认股票池（可以从文件加载或API获取）
        default_pool = [
            '600000.SH', '600036.SH', '601318.SH', '600519.SH',
            '000001.SZ', '000002.SZ', '000333.SZ', '300502.SZ',
            '510300.SH', '510050.SH', '159915.SZ', '510500.SH'
        ]

        # 尝试从配置文件加载
        pool_file = Path(__file__).parent / 'data' / 'stock_pool.txt'
        if pool_file.exists():
            try:
                with open(pool_file, 'r', encoding='utf-8') as f:
                    pool = [line.strip() for line in f if line.strip() and not line.startswith('#')]
                logger.info(f"从文件加载股票池: {len(pool)} 只")
                return pool
            except Exception as e:
                logger.warning(f"加载股票池文件失败: {e}")

        logger.info(f"使用默认股票池: {len(default_pool)} 只")
        return default_pool

    def _load_status(self):
        """加载下载状态"""
        if self.status_file.exists():
            try:
                with open(self.status_file, 'r') as f:
                    status = json.load(f)
                logger.info(f"加载下载状态: {len(status)} 只股票")
                return status
            except Exception as e:
                logger.warning(f"加载状态文件失败: {e}")

        return {}

    def _save_status(self):
        """保存下载状态"""
        try:
            self.status_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.status_file, 'w') as f:
                json.dump(self.download_status, f, indent=2)
        except Exception as e:
            logger.error(f"保存状态文件失败: {e}")

    def _signal_handler(self, signum, frame):
        """信号处理器"""
        logger.info(f"收到信号 {signum}，准备停止服务...")
        self.stop()

    async def download_stock_data(self, symbol, start_date, end_date):
        """
        下载单只股票数据

        参数:
            symbol: 股票代码
            start_date: 开始日期
            end_date: 结束日期
        """
        try:
            logger.info(f"开始下载 {symbol} 数据 ({start_date} - {end_date})")

            # 下载数据（使用fetch_multiple_stocks方法）
            results = await self.fetcher.fetch_multiple_stocks([symbol], start_date, end_date)
            data = results.get(symbol) if results else None

            if data is not None and len(data) > 0:
                # 保存数据
                file_path = self.data_dir / f"{symbol.replace('.', '_')}_{start_date}_{end_date}.csv"
                data.to_csv(file_path, index=False)

                logger.info(f"[OK] {symbol} 下载完成: {len(data)} 条记录，保存到 {file_path.name}")

                # 更新状态
                self.download_status[symbol] = {
                    'last_update': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'records': len(data),
                    'start_date': start_date,
                    'end_date': end_date,
                    'status': 'success'
                }

                return True
            else:
                logger.warning(f"[WARN] {symbol} 下载失败: 无数据")
                self.download_status[symbol] = {
                    'last_update': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'status': 'no_data'
                }
                return False

        except Exception as e:
            logger.error(f"[ERROR] {symbol} 下载失败: {e}")
            self.download_status[symbol] = {
                'last_update': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'status': 'error',
                'error': str(e)
            }
            return False

    async def download_all_stocks(self):
        """下载所有股票数据"""
        logger.info("=" * 70)
        logger.info(f"开始批量下载 {len(self.stock_pool)} 只股票")
        logger.info("=" * 70)

        success_count = 0
        fail_count = 0

        # 分批下载（每批10只）
        batch_size = 10
        for i in range(0, len(self.stock_pool), batch_size):
            batch = self.stock_pool[i:i+batch_size]

            logger.info(f"\n批次 {i//batch_size + 1}: 下载 {len(batch)} 只股票")

            # 并发下载
            tasks = [
                self.download_stock_data(symbol, self.start_date, self.end_date)
                for symbol in batch
            ]

            results = await asyncio.gather(*tasks, return_exceptions=True)

            # 统计结果
            for result in results:
                if result is True:
                    success_count += 1
                else:
                    fail_count += 1

            # 保存状态
            self._save_status()

            # 批次间延迟
            if i + batch_size < len(self.stock_pool):
                logger.info(f"等待5秒后继续下一批...")
                await asyncio.sleep(5)

        logger.info("=" * 70)
        logger.info(f"批量下载完成: 成功 {success_count}, 失败 {fail_count}")
        logger.info("=" * 70)

        return success_count, fail_count

    async def update_latest_data(self):
        """更新最新数据（增量更新）"""
        logger.info("开始增量更新最新数据...")

        # 获取最近5个交易日的数据
        end_date = datetime.now().strftime('%Y%m%d')
        start_date = (datetime.now() - timedelta(days=7)).strftime('%Y%m%d')

        success_count = 0
        for symbol in self.stock_pool:
            try:
                result = await self.download_stock_data(symbol, start_date, end_date)
                if result:
                    success_count += 1
            except Exception as e:
                logger.error(f"更新 {symbol} 失败: {e}")

        logger.info(f"增量更新完成: {success_count}/{len(self.stock_pool)} 只股票")
        self._save_status()

    def start(self):
        """启动服务"""
        self.is_running = True
        logger.info("启动后台数据下载服务...")

        try:
            asyncio.run(self._run())
        except KeyboardInterrupt:
            logger.info("收到中断信号")
        except Exception as e:
            logger.error(f"服务运行错误: {e}", exc_info=True)
        finally:
            self.stop()

    async def _run(self):
        """主运行循环"""
        # 首次启动：下载所有历史数据
        logger.info("首次启动：开始下载历史数据...")
        await self.download_all_stocks()

        # 持续运行：每天更新
        while self.is_running:
            try:
                # 获取当前时间
                now = datetime.now()
                logger.info(f"\n当前时间: {now.strftime('%Y-%m-%d %H:%M:%S')}")

                # 判断是否是交易日的收盘后（15:30之后）
                if now.hour >= 15 and now.minute >= 30:
                    logger.info("交易日收盘后，开始增量更新...")
                    await self.update_latest_data()

                    # 更新后等到第二天
                    next_update = now.replace(hour=15, minute=30, second=0) + timedelta(days=1)
                    wait_seconds = (next_update - now).total_seconds()
                    logger.info(f"下次更新时间: {next_update.strftime('%Y-%m-%d %H:%M:%S')}")
                    logger.info(f"等待 {wait_seconds/3600:.1f} 小时...")

                    # 分段等待（每小时检查一次）
                    while wait_seconds > 0 and self.is_running:
                        sleep_time = min(3600, wait_seconds)  # 最多等待1小时
                        await asyncio.sleep(sleep_time)
                        wait_seconds -= sleep_time
                else:
                    # 还没到更新时间，等待到15:30
                    next_update = now.replace(hour=15, minute=30, second=0)
                    if next_update < now:
                        next_update += timedelta(days=1)

                    wait_seconds = (next_update - now).total_seconds()
                    logger.info(f"等待到 {next_update.strftime('%Y-%m-%d %H:%M:%S')} 进行更新")
                    logger.info(f"等待 {wait_seconds/3600:.1f} 小时...")

                    # 分段等待
                    while wait_seconds > 0 and self.is_running:
                        sleep_time = min(3600, wait_seconds)
                        await asyncio.sleep(sleep_time)
                        wait_seconds -= sleep_time

            except Exception as e:
                logger.error(f"运行循环错误: {e}", exc_info=True)
                logger.info("等待60秒后重试...")
                await asyncio.sleep(60)

    def stop(self):
        """停止服务"""
        logger.info("正在停止服务...")
        self.is_running = False
        self._save_status()
        logger.info("服务已停止")

    def get_status(self):
        """获取服务状态"""
        total = len(self.stock_pool)
        success = sum(1 for s in self.download_status.values() if s.get('status') == 'success')
        fail = sum(1 for s in self.download_status.values() if s.get('status') in ['error', 'no_data'])

        return {
            'total_stocks': total,
            'downloaded': success,
            'failed': fail,
            'progress': f"{success}/{total} ({success/total*100:.1f}%)" if total > 0 else "0%",
            'is_running': self.is_running
        }


def main():
    """主函数"""
    print("=" * 70)
    print("后台股票数据下载服务")
    print("=" * 70)
    print()
    print("功能:")
    print("  - 下载2020-2025年历史数据")
    print("  - 每日15:30自动更新最新数据")
    print("  - 支持多只股票并发下载")
    print("  - 24小时持续运行")
    print()
    print("控制:")
    print("  - Ctrl+C: 停止服务")
    print()
    print("=" * 70)
    print()

    # 创建并启动服务
    service = BackgroundDataService()

    try:
        service.start()
    except KeyboardInterrupt:
        print("\n收到中断信号，正在停止...")
    finally:
        # 显示最终状态
        status = service.get_status()
        print("\n" + "=" * 70)
        print("服务状态:")
        print(f"  总股票数: {status['total_stocks']}")
        print(f"  已下载: {status['downloaded']}")
        print(f"  失败: {status['failed']}")
        print(f"  进度: {status['progress']}")
        print("=" * 70)


if __name__ == '__main__':
    main()
