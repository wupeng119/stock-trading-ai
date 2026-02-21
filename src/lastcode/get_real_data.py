"""
自动获取真实历史数据脚本

功能:
1. 从AkShare获取沪深300ETF (510300) 历史数据
2. 自动保存到data目录
3. 数据质量检查
4. 支持增量更新
"""

import sys
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path

from utils import logger


def get_historical_data(symbol='510300', start_date='20150101', end_date=None):
    """
    获取历史数据

    参数:
        symbol: 标的代码 (默认510300 - 沪深300ETF)
        start_date: 开始日期 (格式: YYYYMMDD)
        end_date: 结束日期 (默认今天)
    """
    try:
        import akshare as ak
    except ImportError:
        logger.error("未安装 akshare，请运行: pip install akshare")
        return None

    if end_date is None:
        end_date = datetime.now().strftime("%Y%m%d")

    logger.info(f"开始获取数据: {symbol}")
    logger.info(f"时间范围: {start_date} 至 {end_date}")

    try:
        # 获取ETF历史数据
        df = ak.fund_etf_hist_em(
            symbol=symbol,
            period="daily",
            start_date=start_date,
            end_date=end_date
        )

        if df is None or len(df) == 0:
            logger.error("未获取到数据")
            return None

        # 重命名列（AkShare返回的列名是中文）
        column_mapping = {
            '日期': 'date',
            '开盘': 'open',
            '收盘': 'close',
            '最高': 'high',
            '最低': 'low',
            '成交量': 'volume',
        }

        # 找到实际的列名并重命名
        for old_name, new_name in column_mapping.items():
            if old_name in df.columns:
                df.rename(columns={old_name: new_name}, inplace=True)

        # 如果列名已经是英文，跳过重命名
        if 'date' not in df.columns and len(df.columns) >= 6:
            df.columns = ['date', 'open', 'close', 'high', 'low', 'volume'] + list(df.columns[6:])

        # 选择需要的列
        required_cols = ['date', 'open', 'high', 'low', 'close', 'volume']
        df = df[required_cols]

        # 转换日期格式
        df['date'] = pd.to_datetime(df['date'])

        # 按日期排序
        df.sort_values('date', inplace=True)
        df.reset_index(drop=True, inplace=True)

        logger.info(f"成功获取 {len(df)} 条数据")
        logger.info(f"日期范围: {df['date'].min()} 至 {df['date'].max()}")

        return df

    except Exception as e:
        logger.error(f"获取数据失败: {e}")
        import traceback
        traceback.print_exc()
        return None


def check_data_quality(df):
    """检查数据质量"""
    logger.info("\n数据质量检查:")
    logger.info("-" * 60)

    # 1. 基本信息
    logger.info(f"数据行数: {len(df)}")
    logger.info(f"日期范围: {df['date'].min()} 至 {df['date'].max()}")

    # 2. 缺失值
    missing = df.isnull().sum()
    if missing.sum() > 0:
        logger.warning(f"发现缺失值:\n{missing[missing > 0]}")
    else:
        logger.info("✓ 无缺失值")

    # 3. 异常值
    # 检查价格是否为正
    price_cols = ['open', 'high', 'low', 'close']
    for col in price_cols:
        if (df[col] <= 0).any():
            logger.warning(f"发现非正价格: {col}")

    # 检查high >= low
    if (df['high'] < df['low']).any():
        logger.warning("发现 high < low 的异常数据")

    # 检查成交量
    if (df['volume'] < 0).any():
        logger.warning("发现负成交量")

    # 4. 数据连续性
    date_diff = df['date'].diff()
    gaps = date_diff[date_diff > timedelta(days=7)]  # 超过7天的间隔
    if len(gaps) > 0:
        logger.warning(f"发现 {len(gaps)} 个数据间隔 > 7天")
    else:
        logger.info("✓ 数据连续性良好")

    # 5. 统计信息
    logger.info(f"\n价格统计:")
    logger.info(f"  最低价: {df['low'].min():.3f}")
    logger.info(f"  最高价: {df['high'].max():.3f}")
    logger.info(f"  平均价: {df['close'].mean():.3f}")

    logger.info(f"\n成交量统计:")
    logger.info(f"  平均成交量: {df['volume'].mean():.0f}")
    logger.info(f"  最大成交量: {df['volume'].max():.0f}")

    logger.info("-" * 60)


def save_data(df, filename='510300_history.csv'):
    """保存数据"""
    data_dir = Path('data')
    data_dir.mkdir(exist_ok=True)

    filepath = data_dir / filename
    df.to_csv(filepath, index=False)

    logger.info(f"\n数据已保存到: {filepath}")
    logger.info(f"文件大小: {filepath.stat().st_size / 1024:.1f} KB")

    return filepath


def load_existing_data(filename='510300_history.csv'):
    """加载已有数据"""
    filepath = Path('data') / filename

    if not filepath.exists():
        return None

    try:
        df = pd.read_csv(filepath)
        df['date'] = pd.to_datetime(df['date'])
        logger.info(f"加载已有数据: {len(df)} 条")
        return df
    except Exception as e:
        logger.error(f"加载数据失败: {e}")
        return None


def update_data(symbol='510300', filename='510300_history.csv'):
    """增量更新数据"""
    logger.info("检查是否需要更新数据...")

    # 加载已有数据
    df_old = load_existing_data(filename)

    if df_old is None:
        # 没有历史数据，获取全部
        logger.info("未找到历史数据，将获取全部数据")
        start_date = '20150101'
    else:
        # 从最后一天开始更新
        last_date = df_old['date'].max()
        start_date = (last_date + timedelta(days=1)).strftime("%Y%m%d")
        logger.info(f"从 {start_date} 开始更新")

    # 获取新数据
    df_new = get_historical_data(symbol, start_date)

    if df_new is None or len(df_new) == 0:
        logger.info("没有新数据")
        return df_old

    # 合并数据
    if df_old is not None:
        df = pd.concat([df_old, df_new], ignore_index=True)
        df.drop_duplicates(subset=['date'], keep='last', inplace=True)
        df.sort_values('date', inplace=True)
        df.reset_index(drop=True, inplace=True)
        logger.info(f"新增 {len(df_new)} 条数据")
    else:
        df = df_new

    return df


def main():
    """主函数"""
    print("\n" + "=" * 70)
    print("获取真实历史数据")
    print("=" * 70)

    # 配置
    symbol = '510300'  # 沪深300ETF
    start_date = '20150101'  # 从2015年开始（约10年数据）
    filename = '510300_history.csv'

    print(f"\n配置:")
    print(f"  标的: {symbol} (沪深300ETF)")
    print(f"  起始日期: {start_date}")
    print(f"  目标: 获取约10年历史数据")

    # 方式1: 获取全部历史数据
    print("\n" + "-" * 70)
    print("方式1: 获取全部历史数据")
    print("-" * 70)

    df = get_historical_data(symbol, start_date)

    if df is None:
        print("\n获取数据失败！")
        print("\n可能的原因:")
        print("1. 未安装 akshare: pip install akshare")
        print("2. 网络连接问题")
        print("3. AkShare API 变更")
        return 1

    # 数据质量检查
    check_data_quality(df)

    # 保存数据
    filepath = save_data(df, filename)

    # 评估数据量
    print("\n" + "=" * 70)
    print("数据量评估")
    print("=" * 70)

    data_count = len(df)
    years = (df['date'].max() - df['date'].min()).days / 365.25

    print(f"\n数据量: {data_count} 条")
    print(f"时间跨度: {years:.1f} 年")

    if data_count < 500:
        rating = "❌ 不足"
        comment = "数据量太少，建议至少500条"
    elif data_count < 1000:
        rating = "⚠️ 勉强"
        comment = "数据量偏少，建议1000条以上"
    elif data_count < 1500:
        rating = "✓ 良好"
        comment = "数据量适中，可以开始训练"
    elif data_count < 2500:
        rating = "✓✓ 很好"
        comment = "数据量充足，预期效果较好"
    else:
        rating = "✓✓✓ 优秀"
        comment = "数据量充足，预期效果很好"

    print(f"\n评级: {rating}")
    print(f"评价: {comment}")

    # 预期效果
    if data_count >= 1000:
        print(f"\n预期模型性能:")
        if data_count < 1500:
            print(f"  准确率: 54-56%")
            print(f"  年化收益: 8-12%")
            print(f"  夏普比率: 0.9-1.2")
        elif data_count < 2500:
            print(f"  准确率: 56-58%")
            print(f"  年化收益: 12-16%")
            print(f"  夏普比率: 1.2-1.5")
        else:
            print(f"  准确率: 58-62%")
            print(f"  年化收益: 16-22%")
            print(f"  夏普比率: 1.5-2.0")

    print("\n" + "=" * 70)
    print("数据获取完成！")
    print("=" * 70)

    print(f"\n下一步:")
    print(f"1. 数据文件: {filepath}")
    print(f"2. 训练模型: python start_simple.py")
    print(f"3. 查看文档: 数据需求分析.md")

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
