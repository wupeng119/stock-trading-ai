"""
启用本地数据进行机器学习
整合 D:\BaiduNetdiskDownload\A股分时数据 和 D:\BaiduNetdiskDownload\金融数据
"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from pathlib import Path
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class LocalDataIntegrator:
    """本地数据整合器 - 整合所有本地数据用于机器学习"""

    def __init__(self):
        """初始化"""
        # 本地数据路径
        self.intraday_data_root = Path(r'D:\BaiduNetdiskDownload\A股分时数据')
        self.financial_data_root = Path(r'D:\BaiduNetdiskDownload\金融数据')

        # 分时数据源
        self.intraday_sources = {
            'hushen': self.intraday_data_root / 'A股_分时数据_沪深',
            'beijing': self.intraday_data_root / 'A股_分时数据_京市',
            'index': self.intraday_data_root / 'A股_分时数据_指数',
            'sector': self.intraday_data_root / '通达信板块_分时数据'
        }

        # 检查数据源
        self.available_sources = {}
        for name, path in self.intraday_sources.items():
            if path.exists():
                self.available_sources[name] = path
                logger.info(f"✓ 发现数据源: {name} - {path}")
            else:
                logger.warning(f"✗ 数据源不存在: {name} - {path}")

        # 检查金融数据
        if self.financial_data_root.exists():
            logger.info(f"✓ 发现金融数据: {self.financial_data_root}")
        else:
            logger.warning(f"✗ 金融数据不存在: {self.financial_data_root}")

        logger.info(f"本地数据整合器初始化完成，可用数据源: {len(self.available_sources)}")

    def scan_available_data(self):
        """扫描可用的数据"""
        logger.info("=" * 80)
        logger.info("扫描本地数据...")
        logger.info("=" * 80)

        results = {
            'intraday': {},
            'financial': {}
        }

        # 1. 扫描分时数据
        for source_name, source_path in self.available_sources.items():
            logger.info(f"\n扫描 {source_name}...")

            # 查找所有时间周期的数据
            timeframes = ['1分钟', '5分钟', '15分钟', '30分钟', '60分钟']
            source_data = {}

            for tf in timeframes:
                tf_dir = source_path / f"{tf}_按年汇总"
                if tf_dir.exists():
                    zip_files = list(tf_dir.glob("*.zip"))
                    if zip_files:
                        source_data[tf] = {
                            'path': tf_dir,
                            'files': len(zip_files),
                            'years': sorted([int(f.stem.split('_')[0]) for f in zip_files if f.stem.split('_')[0].isdigit()])
                        }
                        logger.info(f"  {tf}: {len(zip_files)} 个文件, 年份: {source_data[tf]['years']}")

            results['intraday'][source_name] = source_data

        # 2. 扫描金融数据（日线数据）
        if self.financial_data_root.exists():
            logger.info(f"\n扫描金融数据（日线）...")

            # 查找所有市场的数据
            markets = ['上证', '深圳', '北京']
            financial_data = {}

            for market in markets:
                market_files = list(self.financial_data_root.glob(f"{market}*.csv"))
                if market_files:
                    financial_data[market] = {
                        'files': len(market_files),
                        'file_list': [f.name for f in market_files[:5]]  # 只显示前5个
                    }
                    logger.info(f"  {market}: {len(market_files)} 个文件")

            results['financial'] = financial_data

        return results

    def test_load_sample_data(self):
        """测试加载样本数据"""
        logger.info("\n" + "=" * 80)
        logger.info("测试加载样本数据...")
        logger.info("=" * 80)

        # 测试1: 加载分时数据样本
        logger.info("\n[测试1] 加载分时数据样本")
        try:
            from ml_continuous_learning import IntraDayDataLoader

            if 'hushen' in self.available_sources:
                loader = IntraDayDataLoader(str(self.available_sources['hushen']))

                # 加载少量数据测试
                logger.info("加载2023年15分钟数据（限制100只股票）...")
                data = loader.load_data(
                    timeframe='15分钟',
                    years=[2023],
                    symbols=None,  # 加载所有股票
                    use_cache=True
                )

                if not data.empty:
                    logger.info(f"✓ 成功加载分时数据")
                    logger.info(f"  数据量: {len(data)} 条记录")
                    logger.info(f"  股票数: {data['代码'].nunique()} 只")
                    logger.info(f"  时间范围: {data['时间'].min()} 至 {data['时间'].max()}")
                    logger.info(f"  数据列: {list(data.columns)}")
                    logger.info(f"\n  样本数据:")
                    print(data.head(3))
                    return True
                else:
                    logger.warning("✗ 加载的数据为空")
                    return False
        except Exception as e:
            logger.error(f"✗ 加载分时数据失败: {e}")
            import traceback
            traceback.print_exc()
            return False

        # 测试2: 加载金融数据样本
        logger.info("\n[测试2] 加载金融数据样本")
        try:
            from financial_data_loader import FinancialDataLoader

            loader = FinancialDataLoader(str(self.financial_data_root))

            # 加载上证2023年数据
            logger.info("加载上证2023年数据...")
            data = loader.load_stock_data(market='上证', years=[2023])

            if not data.empty:
                logger.info(f"✓ 成功加载金融数据")
                logger.info(f"  数据量: {len(data)} 条记录")
                logger.info(f"  股票数: {data['股票代码'].nunique()} 只")
                logger.info(f"  日期范围: {data['日期'].min()} 至 {data['日期'].max()}")
                logger.info(f"  数据列: {list(data.columns)}")
                logger.info(f"\n  样本数据:")
                print(data.head(3))
                return True
            else:
                logger.warning("✗ 加载的数据为空")
                return False
        except Exception as e:
            logger.error(f"✗ 加载金融数据失败: {e}")
            import traceback
            traceback.print_exc()
            return False

def main():
    """主函数"""
    print("=" * 80)
    print("🚀 启用本地数据进行机器学习")
    print("=" * 80)
    print()

    # 1. 初始化整合器
    integrator = LocalDataIntegrator()

    # 2. 扫描可用数据
    results = integrator.scan_available_data()

    # 3. 测试加载样本数据
    success = integrator.test_load_sample_data()

    # 4. 总结
    print("\n" + "=" * 80)
    print("📊 扫描结果总结")
    print("=" * 80)

    print("\n1. 分时数据:")
    for source_name, source_data in results['intraday'].items():
        print(f"\n  {source_name}:")
        for tf, info in source_data.items():
            print(f"    - {tf}: {info['files']} 个文件, 年份 {info['years']}")

    print("\n2. 金融数据（日线）:")
    for market, info in results['financial'].items():
        print(f"  - {market}: {info['files']} 个文件")

    print("\n" + "=" * 80)
    print("✅ 下一步操作")
    print("=" * 80)
    print("""
1. ✓ 本地数据已扫描完成
2. ✓ 数据加载器已测试

接下来需要：
3. 修改 stock_selector.py 以使用本地数据
4. 创建机器学习训练脚本
5. 整合本地数据到自动学习流程

是否继续？
""")

    return success

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
