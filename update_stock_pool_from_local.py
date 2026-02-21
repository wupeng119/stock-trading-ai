"""
从本地已下载的数据中提取股票代码，更新股票池
"""
import os
import re
from pathlib import Path
from datetime import datetime
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def extract_stocks_from_local_data():
    """从本地数据目录提取所有股票代码"""
    logger.info("=" * 80)
    logger.info("从本地数据提取股票代码")
    logger.info("=" * 80)

    stock_codes = set()

    # 1. 从 historical_data 目录提取
    historical_dir = Path('data/historical_data')
    if historical_dir.exists():
        logger.info(f"扫描目录: {historical_dir}")
        csv_files = list(historical_dir.glob('*.csv'))
        logger.info(f"  找到 {len(csv_files)} 个CSV文件")

        for csv_file in csv_files:
            # 文件名格式: sh600000.csv, sz000001.csv
            filename = csv_file.stem
            if filename.startswith('sh') or filename.startswith('sz'):
                # 转换为Tushare格式: 600000.SH, 000001.SZ
                if filename.startswith('sh'):
                    code = filename[2:] + '.SH'
                elif filename.startswith('sz'):
                    code = filename[2:] + '.SZ'
                stock_codes.add(code)

        logger.info(f"  提取股票代码: {len(stock_codes)} 只")

    # 2. 从其他数据目录提取（如果有）
    other_dirs = [
        'data/stock_data',
        'data/intraday_data',
    ]

    for dir_path in other_dirs:
        data_dir = Path(dir_path)
        if data_dir.exists():
            logger.info(f"扫描目录: {data_dir}")
            csv_files = list(data_dir.glob('**/*.csv'))
            logger.info(f"  找到 {len(csv_files)} 个CSV文件")

            for csv_file in csv_files:
                filename = csv_file.stem
                # 尝试提取股票代码
                if filename.startswith('sh') or filename.startswith('sz'):
                    if filename.startswith('sh'):
                        code = filename[2:8] + '.SH'
                    elif filename.startswith('sz'):
                        code = filename[2:8] + '.SZ'
                    stock_codes.add(code)

    logger.info("=" * 80)
    logger.info(f"总共提取: {len(stock_codes)} 只股票")
    logger.info("=" * 80)

    return sorted(list(stock_codes))


def filter_quality_stocks(stock_codes, target_count=1500):
    """
    从股票列表中筛选优质股票
    基于代码规则简单筛选
    """
    logger.info(f"筛选优质股票（目标: {target_count}只）")

    # 优先级排序规则
    priority_stocks = []
    normal_stocks = []

    for code in stock_codes:
        stock_num = code.split('.')[0]

        # 跳过ST股票（代码中通常没有标记，需要从名称判断，这里简化处理）
        # 跳过科创板（688开头）和创业板（300开头）的部分股票
        if stock_num.startswith('688'):
            # 科创板，优先级较低
            normal_stocks.append(code)
        elif stock_num.startswith('300'):
            # 创业板，优先级中等
            normal_stocks.append(code)
        elif stock_num.startswith('600') or stock_num.startswith('601') or stock_num.startswith('000') or stock_num.startswith('002'):
            # 主板股票，优先级高
            priority_stocks.append(code)
        else:
            normal_stocks.append(code)

    # 合并列表，优先股票在前
    selected_stocks = priority_stocks + normal_stocks

    # 取前N只
    selected_stocks = selected_stocks[:target_count]

    logger.info(f"  主板股票: {len(priority_stocks)} 只")
    logger.info(f"  其他股票: {len(normal_stocks)} 只")
    logger.info(f"  最终选择: {len(selected_stocks)} 只")

    return selected_stocks


def save_stock_pool(stock_list, filename='data/stock_pool.txt'):
    """保存股票池到文件"""
    try:
        # 备份原文件
        if os.path.exists(filename):
            backup_file = f'data/stock_pool_backup_{datetime.now().strftime("%Y%m%d_%H%M%S")}.txt'
            import shutil
            shutil.copy(filename, backup_file)
            logger.info(f"原股票池已备份: {backup_file}")

        # 保存新文件
        with open(filename, 'w', encoding='utf-8') as f:
            f.write("# 股票池配置文件 - 从本地数据提取\n")
            f.write(f"# 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"# 股票数量: {len(stock_list)}\n")
            f.write(f"# 数据来源: 本地已下载的历史数据\n")
            f.write("\n")

            for stock in stock_list:
                f.write(f"{stock}\n")

        logger.info(f"股票池已保存: {filename}")
        logger.info(f"  共 {len(stock_list)} 只股票")

        return True

    except Exception as e:
        logger.error(f"保存股票池失败: {e}")
        return False


def analyze_stock_distribution(stock_list):
    """分析股票分布"""
    logger.info("=" * 80)
    logger.info("股票分布分析")
    logger.info("=" * 80)

    sh_count = sum(1 for s in stock_list if s.endswith('.SH'))
    sz_count = sum(1 for s in stock_list if s.endswith('.SZ'))

    logger.info(f"上海证券交易所 (SH): {sh_count} 只")
    logger.info(f"深圳证券交易所 (SZ): {sz_count} 只")

    # 按代码前缀分类
    prefixes = {}
    for stock in stock_list:
        prefix = stock[:3]
        prefixes[prefix] = prefixes.get(prefix, 0) + 1

    logger.info("\n代码前缀分布:")
    for prefix, count in sorted(prefixes.items(), key=lambda x: x[1], reverse=True)[:10]:
        logger.info(f"  {prefix}xxx: {count} 只")


if __name__ == '__main__':
    # 1. 从本地数据提取股票代码
    all_stocks = extract_stocks_from_local_data()

    if len(all_stocks) == 0:
        logger.error("未找到任何股票数据")
        exit(1)

    # 2. 筛选优质股票（取前1500只）
    selected_stocks = filter_quality_stocks(all_stocks, target_count=1500)

    # 3. 分析分布
    analyze_stock_distribution(selected_stocks)

    # 4. 保存股票池
    if save_stock_pool(selected_stocks):
        logger.info("=" * 80)
        logger.info("股票池更新完成！")
        logger.info("=" * 80)
        logger.info(f"从 {len(all_stocks)} 只本地股票中选择了 {len(selected_stocks)} 只")
        logger.info("系统将在下次运行时自动使用新的股票池")
    else:
        logger.error("股票池更新失败")
