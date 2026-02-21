"""
历史数据分析和模型优化脚本
Historical Data Analysis and Model Optimization
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import pandas as pd
import numpy as np
from pathlib import Path
import logging
import json

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)


def main():
    print('=' * 80)
    print('历史数据加载和模型优化')
    print('=' * 80)
    print()

    # 1. 扫描本地数据
    logger.info("步骤 1/5: 扫描本地历史数据")
    base_dir = Path('D:/BaiduNetdiskDownload/A股分时数据')

    if not base_dir.exists():
        logger.error(f"数据目录不存在: {base_dir}")
        logger.info("请确认数据已下载到该目录")
        return

    # 统计数据
    data_dirs = {
        '沪深A股': base_dir / 'A股_分时数据_沪深',
        '北京市场': base_dir / 'A股_分时数据_京市',
        '可转债': base_dir / 'A股_分时数据_可转债',
        '指数': base_dir / 'A股_分时数据_指数',
        '板块': base_dir / '通达信板块_分时数据'
    }

    total_files = 0
    total_size = 0

    for name, path in data_dirs.items():
        if path.exists():
            csv_files = list(path.rglob('*.csv'))
            size_mb = sum(f.stat().st_size for f in csv_files) / (1024**2)
            total_files += len(csv_files)
            total_size += size_mb
            logger.info(f"  {name}: {len(csv_files)} 文件, {size_mb:.1f} MB")

    logger.info(f"\n总计: {total_files} 个文件, {total_size:.1f} MB")

    # 2. 读取样本数据
    logger.info("\n步骤 2/5: 读取样本数据")

    sample_file = None
    for path in data_dirs.values():
        if path.exists():
            csv_files = list(path.rglob('*.csv'))
            if csv_files:
                sample_file = csv_files[0]
                break

    if sample_file:
        logger.info(f"样本文件: {sample_file.name}")
        try:
            df_sample = pd.read_csv(sample_file, nrows=10)
            logger.info(f"数据列: {df_sample.columns.tolist()}")
            logger.info(f"数据形状: {df_sample.shape}")
        except Exception as e:
            logger.error(f"读取失败: {e}")
    else:
        logger.warning("未找到CSV文件")

    # 3. 加载405只股票列表
    logger.info("\n步骤 3/5: 加载监控股票列表")
    stock_file = Path('data/stock_list_extended.json')
    with open(stock_file, 'r', encoding='utf-8') as f:
        config = json.load(f)
    stock_list = config.get('全部', [])
    logger.info(f"监控股票: {len(stock_list)} 只")

    # 4. 数据匹配分析
    logger.info("\n步骤 4/5: 分析数据覆盖率")
    logger.info("检查本地历史数据与监控股票的匹配情况...")

    # 这里需要实际匹配逻辑
    logger.info("提示: 需要根据实际数据格式进行匹配")

    # 5. 训练建议
    logger.info("\n步骤 5/5: 模型训练建议")
    print()
    print('=' * 80)
    print('数据分析完成')
    print('=' * 80)
    print()
    print('发现的数据:')
    print(f'  • 本地历史数据: {total_files} 个文件')
    print(f'  • 数据总大小: {total_size:.1f} MB')
    print(f'  • 监控股票: {len(stock_list)} 只')
    print()
    print('下一步操作:')
    print('  1. 使用 load_historical_data_and_train.py 加载历史数据')
    print('  2. 合并本地数据和实时采集数据')
    print('  3. 重新训练深度学习模型')
    print('  4. 评估模型性能提升')
    print()
    print('=' * 80)


if __name__ == '__main__':
    main()
