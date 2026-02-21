"""
本地历史数据整合模块
整合百度网盘下载的历史数据到系统中

数据源:
1. D:\BaiduNetdiskDownload\A股分时数据
2. D:\BaiduNetdiskDownload\金融数据
"""

import sys
import os
import pandas as pd
import numpy as np
from pathlib import Path
import logging
import shutil
from datetime import datetime
import json

# 设置输出编码
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/local_data_integration.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class LocalDataIntegrator:
    """本地数据整合器"""

    def __init__(self, output_dir='data/historical_data'):
        """初始化"""
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # 本地数据源路径
        self.source_paths = [
            Path(r'D:\BaiduNetdiskDownload\A股分时数据'),
            Path(r'D:\BaiduNetdiskDownload\金融数据')
        ]

        # 统计信息
        self.stats = {
            'total_files': 0,
            'processed': 0,
            'success': 0,
            'failed': 0,
            'skipped': 0
        }

        logger.info("本地数据整合器初始化完成")

    def scan_local_data(self):
        """扫描本地数据文件"""
        logger.info("=" * 80)
        logger.info("扫描本地数据文件")
        logger.info("=" * 80)

        all_files = []

        for source_path in self.source_paths:
            if not source_path.exists():
                logger.warning(f"路径不存在: {source_path}")
                continue

            logger.info(f"\n扫描目录: {source_path}")

            # 支持的文件格式
            patterns = ['*.csv', '*.xlsx', '*.xls', '*.txt', '*.dat']

            for pattern in patterns:
                files = list(source_path.rglob(pattern))
                if files:
                    logger.info(f"  找到 {pattern} 文件: {len(files)} 个")
                    all_files.extend(files)

        self.stats['total_files'] = len(all_files)
        logger.info(f"\n总计找到文件: {len(all_files)} 个")

        return all_files

    def identify_file_type(self, file_path):
        """识别文件类型"""
        file_name = file_path.name.lower()

        # 根据文件名识别类型
        if '分时' in file_name or 'tick' in file_name or '1分钟' in file_name or '5分钟' in file_name:
            return 'intraday'
        elif '日线' in file_name or 'daily' in file_name or 'day' in file_name:
            return 'daily'
        elif '财务' in file_name or 'financial' in file_name:
            return 'financial'
        elif '基本面' in file_name or 'fundamental' in file_name:
            return 'fundamental'
        elif '资金' in file_name or 'fund' in file_name or 'money' in file_name:
            return 'fund_flow'
        else:
            return 'unknown'

    def read_data_file(self, file_path):
        """读取数据文件"""
        try:
            suffix = file_path.suffix.lower()

            if suffix == '.csv':
                # 尝试不同的编码
                for encoding in ['utf-8', 'gbk', 'gb2312', 'utf-8-sig']:
                    try:
                        df = pd.read_csv(file_path, encoding=encoding)
                        return df
                    except:
                        continue

            elif suffix in ['.xlsx', '.xls']:
                df = pd.read_excel(file_path)
                return df

            elif suffix == '.txt':
                # 尝试作为CSV读取
                for encoding in ['utf-8', 'gbk', 'gb2312']:
                    try:
                        df = pd.read_csv(file_path, sep='\t', encoding=encoding)
                        if len(df.columns) == 1:
                            df = pd.read_csv(file_path, sep=',', encoding=encoding)
                        return df
                    except:
                        continue

            logger.warning(f"无法读取文件: {file_path}")
            return None

        except Exception as e:
            logger.error(f"读取文件失败 {file_path}: {e}")
            return None

    def standardize_data(self, df, file_type):
        """标准化数据格式"""
        if df is None or len(df) == 0:
            return None

        try:
            # 标准化列名
            df.columns = [col.strip().lower() for col in df.columns]

            # 根据文件类型进行标准化
            if file_type == 'daily':
                # 日线数据标准化
                column_mapping = {
                    '日期': 'date',
                    'date': 'date',
                    '时间': 'date',
                    '开盘': 'open',
                    'open': 'open',
                    '最高': 'high',
                    'high': 'high',
                    '最低': 'low',
                    'low': 'low',
                    '收盘': 'close',
                    'close': 'close',
                    '成交量': 'volume',
                    'volume': 'volume',
                    '成交额': 'amount',
                    'amount': 'amount'
                }

                for old_col, new_col in column_mapping.items():
                    if old_col in df.columns:
                        df.rename(columns={old_col: new_col}, inplace=True)

            elif file_type == 'intraday':
                # 分时数据标准化
                column_mapping = {
                    '时间': 'datetime',
                    'datetime': 'datetime',
                    'time': 'datetime',
                    '价格': 'price',
                    'price': 'price',
                    '成交量': 'volume',
                    'volume': 'volume'
                }

                for old_col, new_col in column_mapping.items():
                    if old_col in df.columns:
                        df.rename(columns={old_col: new_col}, inplace=True)

            return df

        except Exception as e:
            logger.error(f"标准化数据失败: {e}")
            return None

    def save_integrated_data(self, df, file_type, original_name):
        """保存整合后的数据"""
        try:
            # 创建子目录
            type_dir = self.output_dir / file_type
            type_dir.mkdir(exist_ok=True)

            # 生成文件名
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_file = type_dir / f"{original_name}_{timestamp}.csv"

            # 保存数据
            df.to_csv(output_file, index=False, encoding='utf-8-sig')

            logger.info(f"  保存成功: {output_file.name}")
            return True

        except Exception as e:
            logger.error(f"保存数据失败: {e}")
            return False

    def integrate_file(self, file_path):
        """整合单个文件"""
        self.stats['processed'] += 1

        logger.info(f"\n[{self.stats['processed']}/{self.stats['total_files']}] 处理: {file_path.name}")

        # 识别文件类型
        file_type = self.identify_file_type(file_path)
        logger.info(f"  文件类型: {file_type}")

        # 读取数据
        df = self.read_data_file(file_path)
        if df is None:
            self.stats['failed'] += 1
            return False

        logger.info(f"  数据行数: {len(df)}")
        logger.info(f"  数据列数: {len(df.columns)}")

        # 标准化数据
        df = self.standardize_data(df, file_type)
        if df is None:
            self.stats['failed'] += 1
            return False

        # 保存数据
        original_name = file_path.stem
        if self.save_integrated_data(df, file_type, original_name):
            self.stats['success'] += 1
            return True
        else:
            self.stats['failed'] += 1
            return False

    def integrate_all(self):
        """整合所有本地数据"""
        logger.info("=" * 80)
        logger.info("开始整合本地历史数据")
        logger.info("=" * 80)

        start_time = datetime.now()

        # 扫描文件
        files = self.scan_local_data()

        if not files:
            logger.warning("未找到任何数据文件")
            return

        # 整合文件
        logger.info("\n" + "=" * 80)
        logger.info("开始整合数据文件")
        logger.info("=" * 80)

        for file_path in files:
            try:
                self.integrate_file(file_path)
            except Exception as e:
                logger.error(f"整合文件失败 {file_path}: {e}")
                self.stats['failed'] += 1

        # 统计报告
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()

        logger.info("\n" + "=" * 80)
        logger.info("整合完成")
        logger.info("=" * 80)
        logger.info(f"总文件数: {self.stats['total_files']}")
        logger.info(f"已处理: {self.stats['processed']}")
        logger.info(f"成功: {self.stats['success']}")
        logger.info(f"失败: {self.stats['failed']}")
        logger.info(f"跳过: {self.stats['skipped']}")
        logger.info(f"耗时: {duration:.2f}秒")

        # 保存统计信息
        stats_file = self.output_dir / 'integration_stats.json'
        with open(stats_file, 'w', encoding='utf-8') as f:
            json.dump({
                'stats': self.stats,
                'start_time': start_time.isoformat(),
                'end_time': end_time.isoformat(),
                'duration_seconds': duration
            }, f, ensure_ascii=False, indent=2)

def main():
    """主函数"""
    integrator = LocalDataIntegrator()
    integrator.integrate_all()

if __name__ == '__main__':
    main()
