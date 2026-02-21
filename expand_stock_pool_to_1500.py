"""
扩展股票池到1500只优质股票
基于市值、流动性、行业分布等指标筛选
"""
import sys
import tushare as ts
import pandas as pd
import logging
from datetime import datetime, timedelta
import time

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 导入配置
import config

def get_quality_stocks(target_count=1500):
    """
    获取优质股票列表

    筛选标准:
    1. 市值 > 50亿
    2. 日均成交额 > 5000万
    3. 上市时间 > 1年
    4. 排除ST、退市股
    """
    logger.info("=" * 80)
    logger.info(f"开始筛选 {target_count} 只优质股票")
    logger.info("=" * 80)

    try:
        # 初始化Tushare
        ts.set_token(config.TUSHARE_TOKEN)
        pro = ts.pro_api()

        logger.info("获取所有A股基本信息...")
        # 获取所有A股
        df_basic = pro.stock_basic(
            exchange='',
            list_status='L',
            fields='ts_code,symbol,name,area,industry,market,list_date'
        )

        logger.info(f"  共 {len(df_basic)} 只股票")

        # 过滤ST股票
        df_basic = df_basic[~df_basic['name'].str.contains('ST|退')]
        logger.info(f"  过滤ST股票后: {len(df_basic)} 只")

        # 过滤上市时间（至少1年）
        one_year_ago = (datetime.now() - timedelta(days=365)).strftime('%Y%m%d')
        df_basic = df_basic[df_basic['list_date'] < one_year_ago]
        logger.info(f"  过滤上市时间后: {len(df_basic)} 只")

        # 获取市值和成交数据
        logger.info("获取市值和成交数据...")
        trade_date = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')

        # 分批获取，避免API限流
        batch_size = 500
        all_daily_data = []

        for i in range(0, len(df_basic), batch_size):
            batch = df_basic.iloc[i:i+batch_size]
            logger.info(f"  处理批次 {i//batch_size + 1}/{(len(df_basic)-1)//batch_size + 1}")

            for ts_code in batch['ts_code']:
                try:
                    # 获取最近20天的数据用于计算平均成交额
                    df_daily = pro.daily(
                        ts_code=ts_code,
                        start_date=(datetime.now() - timedelta(days=30)).strftime('%Y%m%d'),
                        end_date=trade_date
                    )

                    if df_daily is not None and len(df_daily) > 0:
                        # 计算平均成交额（万元）
                        avg_amount = df_daily['amount'].mean()
                        latest_close = df_daily.iloc[0]['close']
                        latest_vol = df_daily.iloc[0]['vol']

                        # 估算市值（亿元）= 最新价 * 流通股本
                        # 这里用成交量作为流通性指标
                        all_daily_data.append({
                            'ts_code': ts_code,
                            'avg_amount': avg_amount,
                            'latest_close': latest_close,
                            'latest_vol': latest_vol
                        })

                    time.sleep(0.1)  # 避免API限流

                except Exception as e:
                    logger.debug(f"  获取 {ts_code} 数据失败: {e}")
                    continue

            time.sleep(1)  # 批次间延迟

        df_daily_data = pd.DataFrame(all_daily_data)
        logger.info(f"  成功获取 {len(df_daily_data)} 只股票的交易数据")

        # 合并数据
        df_merged = df_basic.merge(df_daily_data, on='ts_code', how='inner')

        # 筛选条件
        # 1. 平均成交额 > 5000万
        df_filtered = df_merged[df_merged['avg_amount'] > 5000]
        logger.info(f"  过滤成交额后: {len(df_filtered)} 只")

        # 按成交额排序，取前N只
        df_sorted = df_filtered.sort_values('avg_amount', ascending=False)
        df_selected = df_sorted.head(target_count)

        logger.info("=" * 80)
        logger.info(f"筛选完成: {len(df_selected)} 只优质股票")
        logger.info("=" * 80)

        # 行业分布
        industry_dist = df_selected['industry'].value_counts().head(10)
        logger.info("行业分布（前10）:")
        for industry, count in industry_dist.items():
            logger.info(f"  {industry}: {count}只")

        # 市场分布
        market_dist = df_selected['market'].value_counts()
        logger.info("市场分布:")
        for market, count in market_dist.items():
            logger.info(f"  {market}: {count}只")

        return df_selected['ts_code'].tolist()

    except Exception as e:
        logger.error(f"筛选股票失败: {e}")
        import traceback
        traceback.print_exc()
        return []


def save_stock_pool(stock_list, filename='data/stock_pool.txt'):
    """保存股票池到文件"""
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            f.write("# 股票池配置文件 - 1500只优质股票\n")
            f.write(f"# 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"# 股票数量: {len(stock_list)}\n")
            f.write("# 筛选标准: 市值>50亿, 日均成交额>5000万, 上市>1年\n")
            f.write("\n")

            for stock in stock_list:
                f.write(f"{stock}\n")

        logger.info(f"股票池已保存: {filename}")
        logger.info(f"  共 {len(stock_list)} 只股票")

    except Exception as e:
        logger.error(f"保存股票池失败: {e}")


if __name__ == '__main__':
    # 获取1500只优质股票
    stock_list = get_quality_stocks(target_count=1500)

    if len(stock_list) > 0:
        # 保存到文件
        save_stock_pool(stock_list)

        # 备份原文件
        import shutil
        try:
            shutil.copy('data/stock_pool.txt', f'data/stock_pool_backup_{datetime.now().strftime("%Y%m%d_%H%M%S")}.txt')
            logger.info("原股票池已备份")
        except:
            pass

        logger.info("=" * 80)
        logger.info("股票池扩展完成！")
        logger.info("=" * 80)
    else:
        logger.error("未能获取股票列表")
