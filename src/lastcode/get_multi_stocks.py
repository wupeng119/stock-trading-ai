"""
多股票数据批量获取脚本

支持:
1. 批量获取多只ETF数据
2. 批量获取个股数据
3. 数据质量检查
4. 自动保存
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

# 推荐的个股组合
RECOMMENDED_STOCKS = {
    '600036': '招商银行',
    '601318': '中国平安',
    '000063': '中兴通讯',
    '002415': '海康威视',
    '600519': '贵州茅台',
    '000858': '五粮液',
    '600276': '恒瑞医药',
    '300760': '迈瑞医疗',
    '300750': '宁德时代',
    '002594': '比亚迪'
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


def get_stock_data(code, name, start_date='20150101', end_date=None):
    """获取个股数据"""
    try:
        import akshare as ak
    except ImportError:
        logger.error("未安装 akshare")
        return None

    if end_date is None:
        end_date = datetime.now().strftime("%Y%m%d")

    try:
        logger.info(f"获取 {name} ({code})...")

        df = ak.stock_zh_a_hist(
            symbol=code,
            period="daily",
            start_date=start_date,
            end_date=end_date,
            adjust="qfq"  # 前复权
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

        df = df[['date', 'open', 'high', 'low', 'close', 'volume']]
        df['date'] = pd.to_datetime(df['date'])
        df.sort_values('date', inplace=True)
        df.reset_index(drop=True, inplace=True)

        logger.info(f"  成功: {len(df)} 条数据 ({df['date'].min().date()} 至 {df['date'].max().date()})")
        return df

    except Exception as e:
        logger.error(f"  失败: {e}")
        return None


def batch_get_etfs(etf_dict=None, start_date='20150101'):
    """批量获取ETF数据"""
    if etf_dict is None:
        etf_dict = RECOMMENDED_ETFS

    logger.info(f"\n批量获取 {len(etf_dict)} 只ETF数据")
    logger.info("=" * 70)

    data_dir = Path('data/etfs')
    data_dir.mkdir(parents=True, exist_ok=True)

    results = {}
    success_count = 0

    for code, name in etf_dict.items():
        df = get_etf_data(code, name, start_date)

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
        else:
            results[code] = {
                'name': name,
                'success': False
            }

        # 避免请求过快
        time.sleep(0.5)

    logger.info("\n" + "=" * 70)
    logger.info(f"完成: 成功 {success_count}/{len(etf_dict)}")

    return results


def batch_get_stocks(stock_dict=None, start_date='20150101'):
    """批量获取个股数据"""
    if stock_dict is None:
        stock_dict = RECOMMENDED_STOCKS

    logger.info(f"\n批量获取 {len(stock_dict)} 只个股数据")
    logger.info("=" * 70)

    data_dir = Path('data/stocks')
    data_dir.mkdir(parents=True, exist_ok=True)

    results = {}
    success_count = 0

    for code, name in stock_dict.items():
        df = get_stock_data(code, name, start_date)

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
        else:
            results[code] = {
                'name': name,
                'success': False
            }

        # 避免请求过快
        time.sleep(0.5)

    logger.info("\n" + "=" * 70)
    logger.info(f"完成: 成功 {success_count}/{len(stock_dict)}")

    return results


def show_summary(results):
    """显示汇总信息"""
    logger.info("\n" + "=" * 70)
    logger.info("数据获取汇总")
    logger.info("=" * 70)

    total_records = 0
    success_list = []
    failed_list = []

    for code, info in results.items():
        if info['success']:
            success_list.append((code, info['name'], info['records']))
            total_records += info['records']
        else:
            failed_list.append((code, info['name']))

    if success_list:
        logger.info(f"\n成功获取 ({len(success_list)}只):")
        for code, name, records in success_list:
            logger.info(f"  {code} - {name:15s}: {records:5d} 条")

    if failed_list:
        logger.info(f"\n获取失败 ({len(failed_list)}只):")
        for code, name in failed_list:
            logger.info(f"  {code} - {name}")

    logger.info(f"\n总数据量: {total_records:,} 条")
    logger.info(f"成功率: {len(success_list)}/{len(results)} ({len(success_list)/len(results)*100:.1f}%)")


def main():
    """主函数"""
    print("\n" + "=" * 70)
    print("多股票数据批量获取")
    print("=" * 70)

    print("\n请选择获取方案:")
    print("1. 推荐ETF组合 (5只) - 最简单，推荐新手 [推荐]")
    print("2. 推荐个股组合 (10只) - 进阶")
    print("3. 自定义")

    choice = input("\n请输入选择 (1/2/3): ").strip()

    if choice == '1':
        # 方案1: ETF组合
        print("\n将获取以下ETF:")
        for code, name in RECOMMENDED_ETFS.items():
            print(f"  {code} - {name}")

        confirm = input("\n确认获取? (y/n): ").strip().lower()
        if confirm == 'y':
            results = batch_get_etfs()
            show_summary(results)

            print("\n" + "=" * 70)
            print("数据已保存到: data/etfs/")
            print("\n下一步:")
            print("1. 查看数据: ls data/etfs/")
            print("2. 训练模型: python train_multi_stocks.py")
            print("=" * 70)

    elif choice == '2':
        # 方案2: 个股组合
        print("\n将获取以下个股:")
        for code, name in RECOMMENDED_STOCKS.items():
            print(f"  {code} - {name}")

        confirm = input("\n确认获取? (y/n): ").strip().lower()
        if confirm == 'y':
            results = batch_get_stocks()
            show_summary(results)

            print("\n" + "=" * 70)
            print("数据已保存到: data/stocks/")
            print("\n下一步:")
            print("1. 查看数据: ls data/stocks/")
            print("2. 训练模型: python train_multi_stocks.py")
            print("=" * 70)

    elif choice == '3':
        # 方案3: 自定义
        print("\n自定义获取 (格式: 代码1,代码2,代码3)")
        print("示例: 510300,510500,159915")
        codes_input = input("请输入代码: ").strip()

        if codes_input:
            codes = [c.strip() for c in codes_input.split(',')]
            etf_dict = {code: f'ETF_{code}' for code in codes}

            results = batch_get_etfs(etf_dict)
            show_summary(results)

    else:
        print("无效选择")
        return 1

    return 0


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
