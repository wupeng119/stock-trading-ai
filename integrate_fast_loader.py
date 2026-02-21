"""
集成快速加载器到现有系统
将Parquet优化应用到实际训练和选股流程
"""
import sys
from pathlib import Path
import time
import logging
from fast_data_loader import FastDataLoader

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def integrate_fast_loader():
    """集成快速加载器到现有系统"""

    print("\n" + "=" * 80)
    print("🔧 集成快速加载器到现有系统")
    print("=" * 80)
    print()

    # 1. 更新自主学习服务
    print("[步骤1/4] 更新自主学习服务...")
    update_auto_learning_service()

    # 2. 更新模型训练脚本
    print("\n[步骤2/4] 更新模型训练脚本...")
    update_training_script()

    # 3. 更新选股系统
    print("\n[步骤3/4] 更新选股系统...")
    update_stock_selector()

    # 4. 验证测试
    print("\n[步骤4/4] 运行验证测试...")
    run_validation_test()

    print("\n" + "=" * 80)
    print("✅ 集成完成！")
    print("=" * 80)

def update_auto_learning_service():
    """更新自主学习服务使用快速加载器"""

    service_file = Path('ml_auto_learning_service.py')

    if not service_file.exists():
        logger.warning(f"文件不存在: {service_file}")
        return

    # 读取原文件
    with open(service_file, 'r', encoding='utf-8') as f:
        content = f.read()

    # 检查是否已经集成
    if 'FastDataLoader' in content:
        print("  ✓ 已经集成快速加载器")
        return

    # 添加导入
    if 'from ml_continuous_learning import IntraDayDataLoader' in content:
        content = content.replace(
            'from ml_continuous_learning import IntraDayDataLoader',
            'from fast_data_loader import FastDataLoader'
        )

        # 替换加载器使用
        content = content.replace(
            'IntraDayDataLoader(str(self.data_root))',
            'FastDataLoader(str(self.data_root))'
        )

        content = content.replace(
            'loader.load_data(',
            'loader.load_intraday_data_fast('
        )

        # 保存
        with open(service_file, 'w', encoding='utf-8') as f:
            f.write(content)

        print("  ✓ 自主学习服务已更新")
    else:
        print("  ⚠ 未找到需要替换的代码")

def update_training_script():
    """更新训练脚本使用快速加载器"""

    training_file = Path('train_ml_with_local_data.py')

    if not training_file.exists():
        logger.warning(f"文件不存在: {training_file}")
        return

    # 读取原文件
    with open(training_file, 'r', encoding='utf-8') as f:
        content = f.read()

    # 检查是否已经集成
    if 'FastDataLoader' in content:
        print("  ✓ 已经集成快速加载器")
        return

    # 添加导入和替换
    if 'from ml_continuous_learning import IntraDayDataLoader' in content:
        content = content.replace(
            'from ml_continuous_learning import IntraDayDataLoader',
            'from fast_data_loader import FastDataLoader'
        )

        content = content.replace(
            'IntraDayDataLoader(str(self.intraday_data_root))',
            'FastDataLoader(str(self.intraday_data_root))'
        )

        content = content.replace(
            'loader.load_data(',
            'loader.load_intraday_data_fast('
        )

        # 保存
        with open(training_file, 'w', encoding='utf-8') as f:
            f.write(content)

        print("  ✓ 训练脚本已更新")
    else:
        print("  ⚠ 未找到需要替换的代码")

def update_stock_selector():
    """更新选股系统（如果使用本地数据）"""
    print("  ℹ 选股系统当前使用在线API，暂不需要更新")

def run_validation_test():
    """运行验证测试"""

    print("\n  运行性能验证测试...")
    print("  " + "-" * 76)

    # 测试快速加载
    loader = FastDataLoader(r'D:\BaiduNetdiskDownload\A股分时数据\A股_分时数据_沪深')

    start = time.time()
    data = loader.load_intraday_data_fast(
        timeframe='60分钟',
        years=[2023, 2024],
        max_stocks=200
    )
    load_time = time.time() - start

    if not data.empty:
        memory_mb = data.memory_usage(deep=True).sum() / 1024 / 1024

        print(f"\n  ✅ 验证测试通过！")
        print(f"     加载时间: {load_time:.2f}秒")
        print(f"     数据量: {len(data):,}行")
        print(f"     内存占用: {memory_mb:.1f}MB")
        print(f"     股票数: {data['代码'].nunique()}只")

        # 检查是否达标
        if load_time < 10 and memory_mb < 2048:
            print(f"\n  🎯 性能指标:")
            print(f"     ✓ 加载时间 {load_time:.2f}秒 < 10秒")
            print(f"     ✓ 内存占用 {memory_mb:.1f}MB < 2GB")
        else:
            print(f"\n  ⚠ 性能警告:")
            if load_time >= 10:
                print(f"     ✗ 加载时间 {load_time:.2f}秒 >= 10秒")
            if memory_mb >= 2048:
                print(f"     ✗ 内存占用 {memory_mb:.1f}MB >= 2GB")
    else:
        print(f"  ❌ 验证失败：数据加载为空")

def main():
    """主函数"""
    integrate_fast_loader()

if __name__ == '__main__':
    main()
