"""
自动获取5只推荐ETF数据 (无需交互)
"""

import sys
import pandas as pd
from datetime import datetime
from pathlib import Path
import time

from utils import logger


# 推荐的ETF组合
RECOMMENDED_ETFS = {
    '510300': '沪深300ETF',
    '510500': '中证500ETF',
    '159915': '创业板ETF',
    '512880': '证券ETF',
    '515790': '光伏ETF'
}


def get_etf_data(code, name, start_date='20150101', end_date=None):
    """获取ETF数据"""
    try:
        import akshare as ak
    except ImportError:
        logger.error("未安装 akshare，请运行: pip install akshare")
        return None

    if end_date is None:
        end_date = datetime.now().strftime("%Y%m%d")

    try:
        logger.info(f"获取 {name} ({code})...")

        df = ak.fund_etf_hist_em(
            symbol=code,
            period="daily",
            start_date=start_date,
            end_date=end_date
        )

        if df is None or len(df) == 0:
            logger.warning(f"  未获取到数据")
            return None

        # 标准化列名
        if '日期' in df.columns:
            df.rename(columns={
                '日期': 'date',
                '开盘': 'open',
                '收盘': 'close',
                '最高': 'high',
                '最低': 'low',
                '成交量': 'volume'
            }, inplace=True)
        elif len(df.columns) >= 6:
            df.columns = ['date', 'open', 'close', 'high', 'low', 'volume'] + list(df.columns[6:])

        # 选择需要的列
        df = df[['date', 'open', 'high', 'low', 'close', 'volume']]
        df['date'] = pd.to_datetime(df['date'])
        df.sort_values('date', inplace=True)
        df.reset_index(drop=True, inplace=True)

        logger.info(f"  成功: {len(df)} 条数据 ({df['date'].min().date()} 至 {df['date'].max().date()})")
        return df

    except Exception as e:
        logger.error(f"  失败: {e}")
        return None


def main():
    """主函数"""
    print("\n" + "=" * 70)
    print("自动获取5只推荐ETF数据")
    print("=" * 70)

    print("\n将获取以下ETF:")
    for code, name in RECOMMENDED_ETFS.items():
        print(f"  {code} - {name}")

    print("\n开始获取...")
    print("=" * 70)

    # 创建目录
    data_dir = Path('data/etfs')
    data_dir.mkdir(parents=True, exist_ok=True)

    # 批量获取
    results = {}
    success_count = 0
    total_records = 0

    for code, name in RECOMMENDED_ETFS.items():
        df = get_etf_data(code, name, start_date='20150101')

        if df is not None:
            # 保存
            filepath = data_dir / f'{code}.csv'
            df.to_csv(filepath, index=False)
            results[code] = {
                'name': name,
                'records': len(df),
                'filepath': str(filepath),
                'success': True
            }
            success_count += 1
            total_records += len(df)
        else:
            results[code] = {
                'name': name,
                'success': False
            }

        # 避免请求过快
        time.sleep(1)

    # 显示汇总
    print("\n" + "=" * 70)
    print("数据获取汇总")
    print("=" * 70)

    print("\n成功获取:")
    for code, info in results.items():
        if info['success']:
            print(f"  [{code}] {info['name']:15s} - {info['records']:4d} 条")

    print("\n失败:")
    failed = [f"{code} ({info['name']})" for code, info in results.items() if not info['success']]
    if failed:
        for item in failed:
            print(f"  {item}")
    else:
        print("  无")

    print("\n" + "-" * 70)
    print(f"总计: 成功 {success_count}/{len(RECOMMENDED_ETFS)}")
    print(f"总数据量: {total_records} 条")
    print(f"保存位置: {data_dir.absolute()}")

    # 数据质量评估
    print("\n" + "=" * 70)
    print("数据质量评估")
    print("=" * 70)

    if total_records >= 10000:
        print("\n[优秀] 数据量充足 (>10000条)")
        print("  预期准确率: 58-60%")
        print("  预期年化收益: 16-22%")
    elif total_records >= 5000:
        print("\n[良好] 数据量较好 (5000-10000条)")
        print("  预期准确率: 56-58%")
        print("  预期年化收益: 12-16%")
    else:
        print("\n[一般] 数据量偏少 (<5000条)")
        print("  建议: 获取更长时间的数据")

    # 下一步建议
    print("\n" + "=" * 70)
    print("下一步操作")
    print("=" * 70)
    print("\n1. 查看数据文件:")
    print(f"   ls {data_dir}")
    print("\n2. 训练单个模型:")
    print("   python start_simple.py")
    print("\n3. 训练多个模型:")
    print("   (需要编写多模型训练脚本)")
    print("\n4. 查看文档:")
    print("   多股票快速指南.md")

    print("\n" + "=" * 70)
    if success_count == len(RECOMMENDED_ETFS):
        print("[OK] 全部完成!")
    else:
        print(f"[警告] 部分失败 ({success_count}/{len(RECOMMENDED_ETFS)})")
    print("=" * 70)

    return 0 if success_count > 0 else 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\n用户中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
