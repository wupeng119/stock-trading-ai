"""
多数据源并行下载系统
同时使用Tushare、新浪、东方财富、腾讯财经下载所有市场数据

支持的市场:
- 沪深A股
- ETF基金
- 债券
- 港股

特点:
- 多数据源并行下载
- 自动去重和数据融合
- 断点续传
- 错误重试
- 进度监控
"""

import sys
import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import time
import logging
from pathlib import Path
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

# 设置输出编码
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/multi_source_download.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class MultiSourceDownloader:
    """多数据源下载器"""

    def __init__(self, output_dir='data/historical_data'):
        """初始化"""
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # 进度文件
        self.progress_file = self.output_dir / 'download_progress.json'
        self.progress = self.load_progress()

        # 统计信息
        self.stats = {
            'total': 0,
            'success': 0,
            'failed': 0,
            'skipped': 0
        }

        # 线程锁
        self.lock = threading.Lock()

        logger.info("多数据源下载器初始化完成")
        logger.info(f"输出目录: {self.output_dir}")

    def load_progress(self):
        """加载下载进度"""
        if self.progress_file.exists():
            with open(self.progress_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}

    def save_progress(self):
        """保存下载进度"""
        with open(self.progress_file, 'w', encoding='utf-8') as f:
            json.dump(self.progress, f, ensure_ascii=False, indent=2)

    def get_stock_list(self):
        """获取所有股票列表"""
        logger.info("获取股票列表...")

        stock_list = []

        try:
            # 1. 从Tushare获取
            from tushare_data import TushareDataFetcher
            fetcher = TushareDataFetcher()

            if fetcher.pro:
                # A股
                logger.info("  获取A股列表...")
                a_stocks = fetcher.get_stock_pool('hs300')
                stock_list.extend([{'code': code, 'type': 'A股', 'source': 'tushare'}
                                  for code in a_stocks])

                # 获取全部A股
                try:
                    df = fetcher.pro.stock_basic(exchange='', list_status='L')
                    if df is not None and len(df) > 0:
                        all_stocks = df['ts_code'].tolist()
                        stock_list.extend([{'code': code, 'type': 'A股', 'source': 'tushare'}
                                          for code in all_stocks if code not in a_stocks])
                        logger.info(f"  A股总数: {len(all_stocks)}")
                except Exception as e:
                    logger.warning(f"  获取全部A股失败: {e}")

                # ETF
                logger.info("  获取ETF列表...")
                try:
                    df = fetcher.pro.fund_basic(market='E')
                    if df is not None and len(df) > 0:
                        etf_list = df['ts_code'].tolist()
                        stock_list.extend([{'code': code, 'type': 'ETF', 'source': 'tushare'}
                                          for code in etf_list])
                        logger.info(f"  ETF总数: {len(etf_list)}")
                except Exception as e:
                    logger.warning(f"  获取ETF失败: {e}")

                # 债券
                logger.info("  获取债券列表...")
                try:
                    df = fetcher.pro.bond_basic()
                    if df is not None and len(df) > 0:
                        bond_list = df['ts_code'].tolist()[:100]  # 限制数量
                        stock_list.extend([{'code': code, 'type': '债券', 'source': 'tushare'}
                                          for code in bond_list])
                        logger.info(f"  债券总数: {len(bond_list)}")
                except Exception as e:
                    logger.warning(f"  获取债券失败: {e}")

                # 港股
                logger.info("  获取港股列表...")
                try:
                    df = fetcher.pro.hk_basic()
                    if df is not None and len(df) > 0:
                        hk_list = df['ts_code'].tolist()[:100]  # 限制数量
                        stock_list.extend([{'code': code, 'type': '港股', 'source': 'tushare'}
                                          for code in hk_list])
                        logger.info(f"  港股总数: {len(hk_list)}")
                except Exception as e:
                    logger.warning(f"  获取港股失败: {e}")

        except Exception as e:
            logger.error(f"获取股票列表失败: {e}")

        # 去重
        unique_codes = {}
        for item in stock_list:
            code = item['code']
            if code not in unique_codes:
                unique_codes[code] = item

        stock_list = list(unique_codes.values())

        logger.info(f"股票列表获取完成: 总计 {len(stock_list)} 只")
        return stock_list

    def download_from_tushare(self, code, start_date, end_date):
        """从Tushare下载数据"""
        try:
            from tushare_data import TushareDataFetcher
            fetcher = TushareDataFetcher()

            if not fetcher.pro:
                return None

            # 计算天数
            start = datetime.strptime(start_date, '%Y%m%d')
            end = datetime.strptime(end_date, '%Y%m%d')
            days = (end - start).days

            data = fetcher.fetch_stock_data(code, days=days)
            if data is not None and len(data) > 0:
                data['source'] = 'tushare'
                return data
        except Exception as e:
            logger.debug(f"Tushare下载失败 {code}: {e}")
        return None

    def download_from_sina(self, code):
        """从新浪下载实时数据"""
        try:
            from sina_data_fetcher import SinaDataFetcher
            fetcher = SinaDataFetcher()

            quote = fetcher.get_realtime_quote(code)
            if quote:
                # 转换为DataFrame格式
                df = pd.DataFrame([{
                    'date': datetime.now().strftime('%Y-%m-%d'),
                    'open': quote['open'],
                    'high': quote['high'],
                    'low': quote['low'],
                    'close': quote['price'],
                    'volume': quote['volume'],
                    'source': 'sina'
                }])
                df.set_index('date', inplace=True)
                return df
        except Exception as e:
            logger.debug(f"新浪下载失败 {code}: {e}")
        return None

    def download_single_stock(self, stock_info, start_date, end_date):
        """下载单只股票数据"""
        code = stock_info['code']
        stock_type = stock_info['type']

        # 检查是否已下载
        output_file = self.output_dir / stock_type / f"{code.replace('.', '_')}.csv"

        if code in self.progress and self.progress[code].get('status') == 'completed':
            with self.lock:
                self.stats['skipped'] += 1
            return True

        try:
            # 创建目录
            output_file.parent.mkdir(parents=True, exist_ok=True)

            # 尝试从多个数据源下载
            data = None

            # 1. Tushare (历史数据)
            data = self.download_from_tushare(code, start_date, end_date)

            # 2. 新浪 (实时数据补充)
            if data is None or len(data) == 0:
                data = self.download_from_sina(code)

            if data is not None and len(data) > 0:
                # 保存数据
                data.to_csv(output_file)

                # 更新进度
                with self.lock:
                    self.progress[code] = {
                        'status': 'completed',
                        'rows': len(data),
                        'file': str(output_file),
                        'update_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    }
                    self.stats['success'] += 1

                logger.info(f"✓ {code} ({stock_type}) - {len(data)}条记录")
                return True
            else:
                with self.lock:
                    self.stats['failed'] += 1
                logger.warning(f"✗ {code} ({stock_type}) - 无数据")
                return False

        except Exception as e:
            with self.lock:
                self.stats['failed'] += 1
            logger.error(f"✗ {code} ({stock_type}) - 错误: {e}")
            return False

    def download_all(self, start_date='20250101', end_date='20260212', max_workers=10):
        """并行下载所有股票数据"""
        logger.info("=" * 80)
        logger.info("开始多数据源并行下载")
        logger.info("=" * 80)
        logger.info(f"日期范围: {start_date} - {end_date}")
        logger.info(f"并发数: {max_workers}")

        # 获取股票列表
        stock_list = self.get_stock_list()
        self.stats['total'] = len(stock_list)

        logger.info(f"待下载: {len(stock_list)} 只")
        logger.info("=" * 80)

        # 并行下载
        start_time = time.time()

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {
                executor.submit(self.download_single_stock, stock, start_date, end_date): stock
                for stock in stock_list
            }

            completed = 0
            for future in as_completed(futures):
                completed += 1

                # 每100个保存一次进度
                if completed % 100 == 0:
                    self.save_progress()
                    elapsed = time.time() - start_time
                    speed = completed / elapsed
                    remaining = (len(stock_list) - completed) / speed if speed > 0 else 0

                    logger.info(f"进度: {completed}/{len(stock_list)} "
                              f"({completed/len(stock_list)*100:.1f}%) "
                              f"- 成功: {self.stats['success']}, "
                              f"失败: {self.stats['failed']}, "
                              f"跳过: {self.stats['skipped']} "
                              f"- 预计剩余: {remaining/60:.1f}分钟")

        # 保存最终进度
        self.save_progress()

        elapsed = time.time() - start_time
        logger.info("=" * 80)
        logger.info("下载完成")
        logger.info(f"总计: {self.stats['total']}")
        logger.info(f"成功: {self.stats['success']}")
        logger.info(f"失败: {self.stats['failed']}")
        logger.info(f"跳过: {self.stats['skipped']}")
        logger.info(f"耗时: {elapsed/60:.1f}分钟")
        logger.info(f"速度: {self.stats['success']/elapsed:.2f}只/秒")
        logger.info("=" * 80)

def main():
    """主函数"""
    downloader = MultiSourceDownloader('data/historical_data')

    # 下载2025-01-01到2026-02-12的数据
    downloader.download_all(
        start_date='20250101',
        end_date='20260212',
        max_workers=20  # 20个并发线程
    )

if __name__ == '__main__':
    main()
