"""
从所有本地数据源提取股票代码，创建完整股票池
包括：
1. data/historical_data
2. D:/BaiduNetdiskDownload/A股分时数据
3. D:/BaiduNetdiskDownload/金融数据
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


def extract_stock_code_from_filename(filename):
    """
    从文件名中提取股票代码
    支持多种格式:
    - sh600000, sz000001
    - 600000, 000001
    - 600000.SH, 000001.SZ
    """
    filename = filename.lower()

    # 格式1: sh600000.csv, sz000001.csv
    if filename.startswith('sh') and len(filename) >= 8:
        code = filename[2:8]
        if code.isdigit():
            return code + '.SH'

    if filename.startswith('sz') and len(filename) >= 8:
        code = filename[2:8]
        if code.isdigit():
            return code + '.SZ'

    # 格式2: 600000.csv, 000001.csv (6位数字)
    match = re.match(r'(\d{6})', filename)
    if match:
        code = match.group(1)
        # 判断市场
        if code.startswith('6'):
            return code + '.SH'
        elif code.startswith('0') or code.startswith('3') or code.startswith('2'):
            return code + '.SZ'

    return None


def scan_directory(dir_path, description=""):
    """扫描目录提取股票代码"""
    stock_codes = set()

    if not os.path.exists(dir_path):
        logger.warning(f"目录不存在: {dir_path}")
        return stock_codes

    logger.info(f"扫描目录: {description}")
    logger.info(f"  路径: {dir_path}")

    try:
        # 递归查找所有CSV文件
        csv_files = []
        for root, dirs, files in os.walk(dir_path):
            for file in files:
                if file.lower().endswith('.csv'):
                    csv_files.append(os.path.join(root, file))

        logger.info(f"  找到 {len(csv_files)} 个CSV文件")

        # 提取股票代码
        for csv_file in csv_files:
            filename = os.path.basename(csv_file)
            code = extract_stock_code_from_filename(filename)
            if code:
                stock_codes.add(code)

        logger.info(f"  提取股票代码: {len(stock_codes)} 只")

    except Exception as e:
        logger.error(f"扫描目录失败: {e}")

    return stock_codes


def extract_all_stocks():
    """从所有数据源提取股票代码"""
    logger.info("=" * 80)
    logger.info("从所有本地数据源提取股票代码")
    logger.info("=" * 80)

    all_stocks = set()

    # 1. 项目本地数据
    local_stocks = scan_directory(
        'data/historical_data',
        "项目本地历史数据"
    )
    all_stocks.update(local_stocks)

    # 2. A股分时数据
    intraday_base = r'D:\BaiduNetdiskDownload\A股分时数据'
    intraday_dirs = [
        (os.path.join(intraday_base, 'A股_分时数据_沪深'), "A股分时数据-沪深"),
        (os.path.join(intraday_base, 'A股_分时数据_复盘大师'), "A股分时数据-复盘大师"),
        (os.path.join(intraday_base, 'A股_分时数据_京市'), "A股分时数据-京市"),
        (os.path.join(intraday_base, 'A股_分时数据_可转债'), "A股分时数据-可转债"),
        (os.path.join(intraday_base, 'A股_分时数据_指数'), "A股分时数据-指数"),
        (os.path.join(intraday_base, '通达信板块_分时数据'), "通达信板块分时数据"),
    ]

    for dir_path, desc in intraday_dirs:
        stocks = scan_directory(dir_path, desc)
        all_stocks.update(stocks)

    # 3. 金融数据
    finance_base = r'D:\BaiduNetdiskDownload\金融数据'
    finance_dirs = [
        (os.path.join(finance_base, 'A股全股票交易数据'), "A股全股票交易数据"),
        (os.path.join(finance_base, 'A股指数'), "A股指数"),
        (os.path.join(finance_base, '股票指标'), "股票指标"),
    ]

    for dir_path, desc in finance_dirs:
        stocks = scan_directory(dir_path, desc)
        all_stocks.update(stocks)

    logger.info("=" * 80)
    logger.info(f"总共提取: {len(all_stocks)} 只股票")
    logger.info("=" * 80)

    return sorted(list(all_stocks))


def analyze_stock_distribution(stock_list):
    """分析股票分布"""
    logger.info("=" * 80)
    logger.info("股票分布分析")
    logger.info("=" * 80)

    sh_count = sum(1 for s in stock_list if s.endswith('.SH'))
    sz_count = sum(1 for s in stock_list if s.endswith('.SZ'))

    logger.info(f"上海证券交易所 (SH): {sh_count} 只 ({sh_count/len(stock_list)*100:.1f}%)")
    logger.info(f"深圳证券交易所 (SZ): {sz_count} 只 ({sz_count/len(stock_list)*100:.1f}%)")

    # 按代码前缀分类
    prefixes = {}
    for stock in stock_list:
        prefix = stock[:3]
        prefixes[prefix] = prefixes.get(prefix, 0) + 1

    logger.info("\n代码前缀分布（前10）:")
    for prefix, count in sorted(prefixes.items(), key=lambda x: x[1], reverse=True)[:10]:
        logger.info(f"  {prefix}xxx: {count} 只 ({count/len(stock_list)*100:.1f}%)")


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
            f.write("# 股票池配置文件 - 完整版\n")
            f.write(f"# 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"# 股票数量: {len(stock_list)}\n")
            f.write("# 数据来源:\n")
            f.write("#   1. 项目本地历史数据 (data/historical_data)\n")
            f.write("#   2. A股分时数据 (D:/BaiduNetdiskDownload/A股分时数据)\n")
            f.write("#   3. 金融数据 (D:/BaiduNetdiskDownload/金融数据)\n")
            f.write("\n")

            for stock in stock_list:
                f.write(f"{stock}\n")

        logger.info(f"股票池已保存: {filename}")
        logger.info(f"  共 {len(stock_list)} 只股票")

        return True

    except Exception as e:
        logger.error(f"保存股票池失败: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == '__main__':
    # 1. 从所有数据源提取股票代码
    all_stocks = extract_all_stocks()

    if len(all_stocks) == 0:
        logger.error("未找到任何股票数据")
        exit(1)

    # 2. 分析分布
    analyze_stock_distribution(all_stocks)

    # 3. 保存股票池
    if save_stock_pool(all_stocks):
        logger.info("=" * 80)
        logger.info("完整股票池创建成功！")
        logger.info("=" * 80)
        logger.info(f"共包含 {len(all_stocks)} 只股票")
        logger.info("涵盖所有本地数据源")
        logger.info("系统将在下次运行时自动使用新的股票池")
    else:
        logger.error("股票池创建失败")
