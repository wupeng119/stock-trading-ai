"""
持续学习服务增强模块
为持续学习服务添加实时数据整合功能
"""

import json
import pandas as pd
from pathlib import Path
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


def load_realtime_data():
    """加载最新的实时数据"""
    try:
        realtime_file = Path('data/realtime_data/latest_realtime_data.json')

        if not realtime_file.exists():
            logger.info("未找到实时数据文件")
            return {}

        with open(realtime_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        realtime_data = data.get('data', {})
        logger.info(f"加载实时数据: {len(realtime_data)} 只股票")

        return realtime_data

    except Exception as e:
        logger.error(f"加载实时数据失败: {e}")
        return {}


def merge_realtime_data(historical_df, realtime_data_list):
    """将实时数据合并到历史数据中"""
    try:
        if not realtime_data_list or len(realtime_data_list) == 0:
            return historical_df

        # 转换实时数据为DataFrame
        realtime_df = pd.DataFrame(realtime_data_list)

        # 转换时间格式
        realtime_df['time'] = pd.to_datetime(realtime_df['time'])

        # 重命名列以匹配历史数据格式
        realtime_df = realtime_df.rename(columns={
            'time': 'date',
            'price': 'close'
        })

        # 添加缺失的列
        if 'open' not in realtime_df.columns:
            realtime_df['open'] = realtime_df['close']
        if 'high' not in realtime_df.columns:
            realtime_df['high'] = realtime_df['close']
        if 'low' not in realtime_df.columns:
            realtime_df['low'] = realtime_df['close']

        # 设置索引
        realtime_df.set_index('date', inplace=True)

        # 合并数据
        combined_df = pd.concat([historical_df, realtime_df])

        # 去重并排序
        combined_df = combined_df[~combined_df.index.duplicated(keep='last')]
        combined_df = combined_df.sort_index()

        logger.debug(f"合并数据: 历史{len(historical_df)}条 + 实时{len(realtime_df)}条 = 总计{len(combined_df)}条")

        return combined_df

    except Exception as e:
        logger.error(f"合并实时数据失败: {e}")
        return historical_df


def enhance_learning_service():
    """增强持续学习服务"""
    logger.info("=" * 80)
    logger.info("持续学习服务增强模块已加载")
    logger.info("=" * 80)
    logger.info("功能: 自动整合实时数据到学习过程")
    logger.info("实时数据源: data/realtime_data/latest_realtime_data.json")
    logger.info("=" * 80)
