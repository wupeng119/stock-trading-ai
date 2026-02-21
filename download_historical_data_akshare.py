"""
使用akshare下载405只股票历史数据
Download Historical Data for 405 Stocks using akshare

功能:
1. 下载405只股票近6个月的日线数据
2. 自动重试失败的下载
3. 保存为CSV格式
4. 生成下载报告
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

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def install_akshare():
    """检查并安装akshare"""
    try:
        import akshare as ak
        logger.info(f"✓ akshare已安装，版本: {ak.__version__}")
        return True
    except ImportError:
        logger.info("akshare未安装，正在安装...")
        import subprocess
        try:
            subprocess.check_call([sys.executable, '-m', 'pip', 'install', 'akshare'])
            logger.info("✓ akshare安装成功")
            return True
        except Exception as e:
            logger.error(f"✗ akshare安装失败: {e}")
            return False


def load_stock_list():
    """加载405只股票列表"""
    stock_file = Path('data/stock_list_extended.json')

    if not stock_file.exists():
        logger.error("股票列表文件不存在！")
        return []

    with open(stock_file, 'r', encoding='utf-8') as f:
        config = json.load(f)

    stock_list = config.get('全部', [])
    logger.info(f"加载了 {len(stock_list)} 只股票")

    return stock_list


def convert_stock_code(code):
    """
    转换股票代码格式
    sh600000 -> 600000
    sz000001 -> 000001
    """
    if code.startswith('sh') or code.startswith('sz'):
        return code[2:]
    return code


def download_stock_data(symbol, start_date, end_date, retry=3):
    """
    下载单只股票的历史数据

    参数:
        symbol: 股票代码 (如 sh600000)
        start_date: 开始日期 (YYYYMMDD)
        end_date: 结束日期 (YYYYMMDD)
        retry: 重试次数

    返回:
        DataFrame: 历史数据
    """
    import akshare as ak

    # 转换代码格式
    code = convert_stock_code(symbol)

    for attempt in range(retry):
        try:
            # 使用akshare下载数据
            df = ak.stock_zh_a_hist(
                symbol=code,
                period='daily',
                start_date=start_date,
                end_date=end_date,
                adjust='qfq'  # 前复权
            )

            if df is not None and len(df) > 0:
                # 添加股票代码
                df['symbol'] = symbol
                return df
            else:
                logger.debug(f"  {symbol}: 无数据")
                return None

        except Exception as e:
            if attempt < retry - 1:
                wait_time = (attempt + 1) * 2  # 递增等待时间
                logger.debug(f"  {symbol}: 下载失败 (尝试 {attempt+1}/{retry}), {wait_time}秒后重试...")
                time.sleep(wait_time)
            else:
                logger.debug(f"  {symbol}: 下载失败 - {e}")
                return None

    return None


def download_all_stocks(stock_list, start_date, end_date, output_dir):
    """
    下载所有股票的历史数据

    参数:
        stock_list: 股票代码列表
        start_date: 开始日期
        end_date: 结束日期
        output_dir: 输出目录
    """
    logger.info("=" * 80)
    logger.info("开始下载历史数据")
    logger.info("=" * 80)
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

    for i, symbol in enumerate(stock_list):
        try:
            # 下载数据
            df = download_stock_data(symbol, start_date, end_date)

            if df is not None and len(df) > 0:
                # 保存为CSV
                output_file = output_dir / f"{symbol}.csv"
                df.to_csv(output_file, index=False, encoding='utf-8-sig')
                success_count += 1

                if (i + 1) % 10 == 0:
                    elapsed = time.time() - start_time
                    avg_time = elapsed / (i + 1)
                    remaining = avg_time * (len(stock_list) - i - 1)
                    logger.info(f"进度: {i+1}/{len(stock_list)} - "
                              f"成功: {success_count}, 失败: {failed_count} - "
                              f"预计剩余: {remaining/60:.1f}分钟")
            else:
                failed_count += 1
                failed_stocks.append(symbol)

            # 控制请求频率，避免被限制
            time.sleep(1.0)  # 增加到1秒延迟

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
        for stock in failed_stocks[:20]:  # 只显示前20个
            logger.info(f"  {stock}")
        if len(failed_stocks) > 20:
            logger.info(f"  ... 还有 {len(failed_stocks)-20} 只")

    # 保存下载报告
    report = {
        'download_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'time_range': f"{start_date} - {end_date}",
        'total_stocks': len(stock_list),
        'success_count': success_count,
        'failed_count': failed_count,
        'success_rate': f"{success_count/len(stock_list)*100:.1f}%",
        'elapsed_time_minutes': f"{elapsed_time/60:.1f}",
        'failed_stocks': failed_stocks
    }

    report_file = output_dir / 'download_report.json'
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    logger.info(f"\n下载报告已保存: {report_file}")

    return success_count, failed_count, failed_stocks


def main():
    """主函数"""
    print('=' * 80)
    print('下载405只股票历史数据')
    print('=' * 80)
    print()

    # 1. 检查并安装akshare
    logger.info("步骤 1/4: 检查akshare")
    if not install_akshare():
        logger.error("无法安装akshare，退出")
        return

    # 2. 加载股票列表
    logger.info("\n步骤 2/4: 加载股票列表")
    stock_list = load_stock_list()

    if not stock_list:
        logger.error("股票列表为空，退出")
        return

    # 3. 设置日期范围（近6个月）
    logger.info("\n步骤 3/4: 设置日期范围")
    end_date = datetime.now()
    start_date = end_date - timedelta(days=180)  # 6个月

    start_date_str = start_date.strftime('%Y%m%d')
    end_date_str = end_date.strftime('%Y%m%d')

    logger.info(f"开始日期: {start_date_str}")
    logger.info(f"结束日期: {end_date_str}")

    # 4. 下载数据
    logger.info("\n步骤 4/4: 下载历史数据")
    output_dir = 'data/historical_data'

    success, failed, failed_list = download_all_stocks(
        stock_list,
        start_date_str,
        end_date_str,
        output_dir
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
    print('  1. 运行 merge_and_train.py 合并数据并训练模型')
    print('  2. 或运行 train_with_real_data.py 直接训练')
    print('=' * 80)


if __name__ == '__main__':
    main()
