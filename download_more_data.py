"""
下载更多历史数据 - 扩展训练数据集
目标: 下载2年历史数据，增加样本量
"""

import os
import time
import pandas as pd
from pathlib import Path
from datetime import datetime, timedelta
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 设置Tushare token
TUSHARE_TOKEN = "cc27dd3a8dde5747e7ad654466b816ae541267ef28a3496200a28c22"


def download_stock_data():
    """使用akshare下载数据（无需token限制）"""
    try:
        import akshare as ak
        logger.info("使用 akshare 下载数据...")
        return download_with_akshare()
    except ImportError:
        logger.warning("akshare 未安装，尝试使用 tushare...")
        return download_with_tushare()


def download_with_akshare():
    """使用akshare下载"""
    import akshare as ak

    output_dir = Path('data/historical_data')
    output_dir.mkdir(parents=True, exist_ok=True)

    # 获取A股列表
    logger.info("获取A股列表...")
    try:
        stock_list = ak.stock_zh_a_spot_em()
        codes = stock_list['代码'].tolist()[:1000]  # 取前1000只
        logger.info(f"获取到 {len(codes)} 只股票")
    except Exception as e:
        logger.error(f"获取股票列表失败: {e}")
        return 0

    success = 0
    failed = 0

    # 计算日期范围 (2年)
    end_date = datetime.now().strftime('%Y%m%d')
    start_date = (datetime.now() - timedelta(days=730)).strftime('%Y%m%d')

    logger.info(f"下载日期范围: {start_date} - {end_date}")
    logger.info("=" * 60)

    for i, code in enumerate(codes):
        try:
            # 限流
            if i > 0 and i % 10 == 0:
                time.sleep(1)

            # 下载日线数据
            df = ak.stock_zh_a_hist(
                symbol=code,
                period="daily",
                start_date=start_date,
                end_date=end_date,
                adjust="qfq"  # 前复权
            )

            if df is not None and len(df) >= 100:
                # 重命名列
                df = df.rename(columns={
                    '日期': 'date',
                    '开盘': 'open',
                    '收盘': 'close',
                    '最高': 'high',
                    '最低': 'low',
                    '成交量': 'volume',
                    '成交额': 'amount',
                    '涨跌幅': 'change_pct'
                })

                # 保存
                prefix = 'sh' if code.startswith('6') else 'sz'
                filename = f"{prefix}{code}.csv"
                df.to_csv(output_dir / filename, index=False)
                success += 1

                if success % 50 == 0:
                    logger.info(f"进度: {i+1}/{len(codes)}, 成功: {success}")
            else:
                failed += 1

        except Exception as e:
            failed += 1
            if i % 100 == 0:
                logger.debug(f"{code} 失败: {e}")
            continue

    logger.info("=" * 60)
    logger.info(f"下载完成: 成功 {success}, 失败 {failed}")
    return success


def download_with_tushare():
    """使用tushare下载"""
    import tushare as ts

    ts.set_token(TUSHARE_TOKEN)
    pro = ts.pro_api()

    output_dir = Path('data/historical_data')
    output_dir.mkdir(parents=True, exist_ok=True)

    # 获取股票列表
    logger.info("获取股票列表...")
    stock_list = pro.stock_basic(exchange='', list_status='L')
    codes = stock_list['ts_code'].tolist()[:500]

    logger.info(f"获取到 {len(codes)} 只股票")

    success = 0
    end_date = datetime.now().strftime('%Y%m%d')
    start_date = (datetime.now() - timedelta(days=730)).strftime('%Y%m%d')

    for i, code in enumerate(codes):
        try:
            time.sleep(0.5)  # API限流

            df = pro.daily(
                ts_code=code,
                start_date=start_date,
                end_date=end_date
            )

            if df is not None and len(df) >= 100:
                df = df.rename(columns={
                    'trade_date': 'date',
                    'vol': 'volume',
                    'pct_chg': 'change_pct'
                })

                # 转换代码格式
                prefix = 'sh' if code.endswith('.SH') else 'sz'
                stock_code = code.split('.')[0]
                filename = f"{prefix}{stock_code}.csv"

                df.to_csv(output_dir / filename, index=False)
                success += 1

                if success % 20 == 0:
                    logger.info(f"进度: {i+1}/{len(codes)}, 成功: {success}")

        except Exception as e:
            continue

    logger.info(f"下载完成: 成功 {success}")
    return success


if __name__ == '__main__':
    logger.info("=" * 60)
    logger.info("开始下载更多历史数据")
    logger.info("=" * 60)

    count = download_stock_data()

    logger.info("=" * 60)
    logger.info(f"总计下载: {count} 只股票")
    logger.info("=" * 60)
