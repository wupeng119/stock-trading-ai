"""
使用tushare下载4405只A股历史数据
Download Historical Data for A-shares using Tushare

功能:
1. 使用tushare pro接口下载A股历史数据
2. 支持大量股票下载
3. 自动重试失败的下载
4. 保存为CSV格式
5. 生成下载报告
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import json
import time
from pathlib import Path
import logging
from datetime import datetime, timedelta
import pandas as pd
import tushare as ts

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def init_tushare(token):
    """初始化tushare"""
    try:
        ts.set_token(token)
        pro = ts.pro_api()
        logger.info(f"✓ tushare已初始化")
        return pro
    except Exception as e:
        logger.error(f"✗ tushare初始化失败: {e}")
        return None


def get_all_stocks(pro):
    """获取所有A股列表"""
    try:
        # 获取股票列表
        df = pro.stock_basic(exchange='', list_status='L', fields='ts_code,symbol,name,area,industry,market')

        # 过滤A股（排除B股、指数等）
        df = df[df['market'].isin(['主板', '创业板', '科创板', '中小板'])]

        logger.info(f"✓ 获取到 {len(df)} 只A股")
        return df
    except Exception as e:
        logger.error(f"✗ 获取股票列表失败: {e}")
        return None


def convert_ts_code(ts_code):
    """
    转换tushare代码格式
    600000.SH -> sh600000
    000001.SZ -> sz000001
    """
    code, market = ts_code.split('.')
    if market == 'SH':
        return f'sh{code}'
    elif market == 'SZ':
        return f'sz{code}'
    return ts_code


def download_stock_data(pro, ts_code, start_date, end_date, retry=3):
    """
    下载单只股票的历史数据

    参数:
        pro: tushare pro接口
        ts_code: 股票代码 (如 600000.SH)
        start_date: 开始日期 (YYYYMMDD)
        end_date: 结束日期 (YYYYMMDD)
        retry: 重试次数

    返回:
        DataFrame: 历史数据
    """
    for attempt in range(retry):
        try:
            # 使用tushare下载数据
            df = pro.daily(
                ts_code=ts_code,
                start_date=start_date,
                end_date=end_date
            )

            if df is not None and len(df) > 0:
                # 转换列名为中文（与akshare格式一致）
                df = df.rename(columns={
                    'trade_date': '日期',
                    'ts_code': '股票代码',
                    'open': '开盘',
                    'close': '收盘',
                    'high': '最高',
                    'low': '最低',
                    'vol': '成交量',
                    'amount': '成交额',
                    'pct_chg': '涨跌幅',
                    'change': '涨跌额',
                })

                # 计算振幅和换手率
                df['振幅'] = ((df['最高'] - df['最低']) / df['收盘'].shift(1) * 100).round(2)
                df['换手率'] = 0.0  # tushare需要单独接口获取，这里先设为0

                # 添加symbol列（统一格式）
                df['symbol'] = convert_ts_code(ts_code)

                # 转换日期格式
                df['日期'] = pd.to_datetime(df['日期']).dt.strftime('%Y-%m-%d')

                # 排序
                df = df.sort_values('日期')

                return df
            else:
                logger.debug(f"  {ts_code}: 无数据")
                return None

        except Exception as e:
            if attempt < retry - 1:
                wait_time = (attempt + 1) * 2
                logger.debug(f"  {ts_code}: 下载失败 (尝试 {attempt+1}/{retry}), {wait_time}秒后重试...")
                time.sleep(wait_time)
            else:
                logger.debug(f"  {ts_code}: 下载失败 - {e}")
                return None

    return None


def download_all_stocks(pro, stock_list, start_date, end_date, output_dir, max_stocks=None):
    """
    下载所有股票的历史数据

    参数:
        pro: tushare pro接口
        stock_list: 股票列表DataFrame
        start_date: 开始日期
        end_date: 结束日期
        output_dir: 输出目录
        max_stocks: 最大下载数量（None表示全部）
    """
    logger.info("=" * 80)
    logger.info("开始下载历史数据")
    logger.info("=" * 80)

    if max_stocks:
        stock_list = stock_list.head(max_stocks)

    logger.info(f"股票数量: {len(stock_list)}")
    logger.info(f"时间范围: {start_date} - {end_date}")
    logger.info(f"输出目录: {output_dir}")
    logger.info("=" * 80)

    output_dir = Path(output_dir)
    output_dir.mkdir(exist_ok=True, parents=True)

    success_count = 0
    failed_count = 0
    failed_stocks = []

    start_time = time.time()

    for i, row in stock_list.iterrows():
        ts_code = row['ts_code']
        symbol = convert_ts_code(ts_code)

        try:
            # 下载数据
            df = download_stock_data(pro, ts_code, start_date, end_date)

            if df is not None and len(df) > 0:
                # 保存为CSV
                output_file = output_dir / f"{symbol}.csv"
                df.to_csv(output_file, index=False, encoding='utf-8-sig')
                success_count += 1

                if (success_count) % 10 == 0:
                    elapsed = time.time() - start_time
                    avg_time = elapsed / (success_count + failed_count)
                    remaining = avg_time * (len(stock_list) - success_count - failed_count)
                    logger.info(f"进度: {success_count + failed_count}/{len(stock_list)} - "
                              f"成功: {success_count}, 失败: {failed_count} - "
                              f"预计剩余: {remaining/60:.1f}分钟")
            else:
                failed_count += 1
                failed_stocks.append(symbol)

            # tushare限制：每分钟200次调用（免费用户）
            # 延迟0.3秒，确保不超限
            time.sleep(0.3)

        except Exception as e:
            failed_count += 1
            failed_stocks.append(symbol)
            logger.error(f"  {symbol}: 异常 - {e}")
            continue

    elapsed_time = time.time() - start_time

    logger.info("=" * 80)
    logger.info("下载完成！")
    logger.info("=" * 80)
    logger.info(f"总耗时: {elapsed_time/60:.1f} 分钟")
    logger.info(f"成功: {success_count}/{len(stock_list)} ({success_count/len(stock_list)*100:.1f}%)")
    logger.info(f"失败: {failed_count}/{len(stock_list)}")

    if failed_stocks:
        logger.info(f"\n失败的股票 ({len(failed_stocks)}只):")
        for stock in failed_stocks[:20]:
            logger.info(f"  {stock}")
        if len(failed_stocks) > 20:
            logger.info(f"  ... 还有 {len(failed_stocks)-20} 只")

    # 保存下载报告
    report = {
        'download_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'data_source': 'tushare',
        'time_range': f"{start_date} - {end_date}",
        'total_stocks': len(stock_list),
        'success_count': success_count,
        'failed_count': failed_count,
        'success_rate': f"{success_count/len(stock_list)*100:.1f}%",
        'elapsed_time_minutes': f"{elapsed_time/60:.1f}",
        'failed_stocks': failed_stocks
    }

    report_file = output_dir / 'download_report_tushare.json'
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    logger.info(f"\n下载报告已保存: {report_file}")

    return success_count, failed_count, failed_stocks


def main():
    """主函数"""
    print('=' * 80)
    print('使用tushare下载A股历史数据')
    print('=' * 80)
    print()

    # 1. 读取token
    logger.info("步骤 1/5: 读取tushare token")

    # 从.env文件读取
    try:
        from config import TUSHARE_TOKEN
        token = TUSHARE_TOKEN
    except:
        # 直接使用token
        token = 'cc27dd3a8dde5747e7ad654466b816ae541267ef28a3496200a28c22'

    if not token:
        logger.error("未找到tushare token，请在.env文件中配置")
        return

    # 2. 初始化tushare
    logger.info("\n步骤 2/5: 初始化tushare")
    pro = init_tushare(token)

    if pro is None:
        logger.error("tushare初始化失败，退出")
        return

    # 3. 获取股票列表
    logger.info("\n步骤 3/5: 获取A股列表")
    stock_list = get_all_stocks(pro)

    if stock_list is None or len(stock_list) == 0:
        logger.error("股票列表为空，退出")
        return

    # 4. 设置日期范围（近6个月）
    logger.info("\n步骤 4/5: 设置日期范围")
    end_date = datetime.now()
    start_date = end_date - timedelta(days=180)

    start_date_str = start_date.strftime('%Y%m%d')
    end_date_str = end_date.strftime('%Y%m%d')

    logger.info(f"开始日期: {start_date_str}")
    logger.info(f"结束日期: {end_date_str}")

    # 5. 下载数据
    logger.info("\n步骤 5/5: 下载历史数据")
    output_dir = 'data/historical_data'

    # 可以设置max_stocks限制下载数量，None表示全部
    # max_stocks = 100  # 测试时可以先下载100只
    max_stocks = None  # 下载全部

    success, failed, failed_list = download_all_stocks(
        pro,
        stock_list,
        start_date_str,
        end_date_str,
        output_dir,
        max_stocks=max_stocks
    )

    # 完成
    print()
    print('=' * 80)
    print('下载完成！')
    print('=' * 80)
    print(f'成功: {success} 只')
    print(f'失败: {failed} 只')
    print(f'数据保存位置: {output_dir}')
    print()
    print('下一步:')
    print('  运行 train_with_real_historical_data.py 训练模型')
    print('=' * 80)


if __name__ == '__main__':
    main()
