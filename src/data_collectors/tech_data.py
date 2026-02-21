"""
文件: src/data_collectors/tech_data.py
目标: 采集科技数据（专利、技术突破、产业化进度）
要求: 支持多数据源，计算科技指标
版本: v1.0
"""

import pandas as pd
import numpy as np
import tushare as ts
from typing import Dict, List, Optional
import logging
from datetime import datetime, timedelta
import requests
from bs4 import BeautifulSoup
import re

logger = logging.getLogger(__name__)

class TechDataCollector:
    """科技数据采集器"""

    def __init__(self, tushare_token: Optional[str] = None):
        """
        初始化科技数据采集器

        参数:
            tushare_token: Tushare API token
        """
        # 初始化Tushare
        if tushare_token:
            ts.set_token(tushare_token)
        self.ts_pro = ts.pro_api()

        # 科技关键词（用于识别技术突破）
        self.tech_keywords = set([
            '人工智能', 'AI', '机器学习', '深度学习', '5G', '6G',
            '芯片', '半导体', '量子计算', '区块链', '物联网', 'IoT',
            '新能源', '电池', '光伏', '风电', '储能',
            '生物医药', '基因', '疫苗', '抗体',
            '新材料', '碳纤维', '石墨烯',
            '自动驾驶', '无人机', '机器人'
        ])

        logger.info("=" * 80)
        logger.info("初始化科技数据采集器")
        logger.info("=" * 80)

    def get_all_tech_data(self,
                         stock_code: str,
                         start_date: str,
                         end_date: str) -> pd.DataFrame:
        """
        获取所有科技数据

        参数:
            stock_code: 股票代码
            start_date: 开始日期 (YYYY-MM-DD)
            end_date: 结束日期 (YYYY-MM-DD)

        返回:
            包含所有科技指标的DataFrame
        """
        logger.info(f"获取科技数据: {stock_code}, {start_date} - {end_date}")

        try:
            # 1. 专利数据
            patent_data = self.get_patent_data(stock_code, start_date, end_date)

            # 2. 技术突破数据
            tech_breakthrough = self.get_tech_breakthrough(stock_code, start_date, end_date)

            # 3. 产业化进度数据
            industrialization = self.get_industrialization_progress(stock_code, start_date, end_date)

            # 合并所有数据
            tech_data = self._merge_tech_data([
                patent_data,
                tech_breakthrough,
                industrialization
            ])

            # 计算科技指标
            tech_data = self.calculate_tech_indicators(tech_data)

            logger.info(f"科技数据获取完成，数据点: {len(tech_data)}, 指标数: {len(tech_data.columns)}")

            return tech_data

        except Exception as e:
            logger.error(f"获取科技数据失败: {e}")
            import traceback
            traceback.print_exc()
            return pd.DataFrame()

    def get_patent_data(self,
                       stock_code: str,
                       start_date: str,
                       end_date: str) -> pd.DataFrame:
        """
        获取专利数据

        参数:
            stock_code: 股票代码
            start_date: 开始日期
            end_date: 结束日期

        返回:
            专利数据DataFrame
        """
        logger.info(f"获取专利数据: {stock_code}")

        try:
            # 注意：实际应用中可以使用国家知识产权局API或专利数据库
            # 这里使用模拟数据
            return self._generate_mock_patent_data(start_date, end_date)

        except Exception as e:
            logger.warning(f"专利数据获取失败: {e}，使用模拟数据")
            return self._generate_mock_patent_data(start_date, end_date)

    def _generate_mock_patent_data(self,
                                   start_date: str,
                                   end_date: str) -> pd.DataFrame:
        """生成模拟专利数据"""

        dates = pd.date_range(start_date, end_date, freq='D')

        # 专利申请通常是不定期的，这里模拟每月1-3次
        np.random.seed(42)

        # 生成专利申请事件（不是每天都有）
        patent_events = []
        current_date = pd.to_datetime(start_date)
        end = pd.to_datetime(end_date)

        while current_date <= end:
            # 每月1-3次专利申请
            if np.random.random() < 0.1:  # 10%概率有专利申请
                patent_events.append(current_date)
            current_date += timedelta(days=1)

        # 创建专利数据
        patent_df = pd.DataFrame({
            'patent_count': np.random.randint(1, 5, len(patent_events)),
            'patent_type': np.random.choice(['发明', '实用新型', '外观设计'], len(patent_events))
        }, index=patent_events)

        # 扩展到所有日期
        result = pd.DataFrame(index=dates)
        result = result.join(patent_df, how='left')

        # 累计专利数
        result['patent_count'] = result['patent_count'].fillna(0)
        result['patent_cumsum'] = result['patent_count'].cumsum()

        # 专利增长率（30天）
        result['patent_growth'] = result['patent_cumsum'].pct_change(30)

        return result[['patent_count', 'patent_cumsum', 'patent_growth']]

    def get_tech_breakthrough(self,
                             stock_code: str,
                             start_date: str,
                             end_date: str) -> pd.DataFrame:
        """
        获取技术突破数据

        参数:
            stock_code: 股票代码
            start_date: 开始日期
            end_date: 结束日期

        返回:
            技术突破DataFrame
        """
        logger.info(f"获取技术突破数据: {stock_code}")

        try:
            # 尝试从新闻中识别技术突破
            # 实际应用中可以使用NLP模型识别技术突破新闻
            return self._generate_mock_tech_breakthrough(start_date, end_date)

        except Exception as e:
            logger.warning(f"技术突破数据获取失败: {e}，使用模拟数据")
            return self._generate_mock_tech_breakthrough(start_date, end_date)

    def _generate_mock_tech_breakthrough(self,
                                        start_date: str,
                                        end_date: str) -> pd.DataFrame:
        """生成模拟技术突破数据"""

        dates = pd.date_range(start_date, end_date, freq='D')

        np.random.seed(42)

        # 技术突破是罕见事件
        breakthrough_events = []
        current_date = pd.to_datetime(start_date)
        end = pd.to_datetime(end_date)

        while current_date <= end:
            # 每季度0-2次技术突破
            if np.random.random() < 0.02:  # 2%概率
                breakthrough_events.append(current_date)
            current_date += timedelta(days=1)

        # 创建技术突破数据
        breakthrough_df = pd.DataFrame({
            'breakthrough_score': np.random.uniform(0.5, 1.0, len(breakthrough_events)),
            'breakthrough_type': np.random.choice(['产品', '工艺', '材料', '算法'], len(breakthrough_events))
        }, index=breakthrough_events)

        # 扩展到所有日期
        result = pd.DataFrame(index=dates)
        result = result.join(breakthrough_df, how='left')

        # 技术突破得分（前向填充，技术突破效应持续）
        result['breakthrough_score'] = result['breakthrough_score'].fillna(0)

        # 技术突破累计数
        result['breakthrough_count'] = (result['breakthrough_score'] > 0).astype(int).cumsum()

        return result[['breakthrough_score', 'breakthrough_count']]

    def get_industrialization_progress(self,
                                      stock_code: str,
                                      start_date: str,
                                      end_date: str) -> pd.DataFrame:
        """
        获取产业化进度数据

        参数:
            stock_code: 股票代码
            start_date: 开始日期
            end_date: 结束日期

        返回:
            产业化进度DataFrame
        """
        logger.info(f"获取产业化进度数据: {stock_code}")

        try:
            # 实际应用中可以从公司公告、研报中提取产业化进度
            return self._generate_mock_industrialization(start_date, end_date)

        except Exception as e:
            logger.warning(f"产业化进度数据获取失败: {e}，使用模拟数据")
            return self._generate_mock_industrialization(start_date, end_date)

    def _generate_mock_industrialization(self,
                                        start_date: str,
                                        end_date: str) -> pd.DataFrame:
        """生成模拟产业化进度数据"""

        dates = pd.date_range(start_date, end_date, freq='D')

        np.random.seed(42)

        # 产业化进度是渐进的
        # 从0（研发阶段）到1（量产阶段）
        t = np.arange(len(dates))

        # 使用S曲线模拟产业化进度
        progress = 1 / (1 + np.exp(-(t - len(dates)/2) / (len(dates)/10)))

        # 添加噪声
        noise = np.random.normal(0, 0.05, len(dates))
        progress = np.clip(progress + noise, 0, 1)

        df = pd.DataFrame({
            'industrialization_progress': progress,
            'industrialization_stage': pd.cut(progress,
                                             bins=[0, 0.3, 0.6, 1.0],
                                             labels=['研发', '试产', '量产'])
        }, index=dates)

        return df

    def _merge_tech_data(self, data_list: List[pd.DataFrame]) -> pd.DataFrame:
        """
        合并多个科技数据DataFrame

        参数:
            data_list: DataFrame列表

        返回:
            合并后的DataFrame
        """
        logger.info("合并科技数据...")

        # 过滤空DataFrame
        valid_data = [df for df in data_list if not df.empty]

        if not valid_data:
            logger.warning("没有有效的科技数据")
            return pd.DataFrame()

        # 合并所有数据
        result = valid_data[0]
        for df in valid_data[1:]:
            result = result.join(df, how='outer')

        # 前向填充缺失值（科技进展持续生效）
        result = result.ffill()

        # 后向填充剩余缺失值
        result = result.bfill()

        # 填充仍然缺失的值为0（排除Categorical列）
        for col in result.columns:
            if result[col].dtype.name != 'category':
                result[col] = result[col].fillna(0)

        logger.info(f"科技数据合并完成，总指标数: {len(result.columns)}")

        return result

    def calculate_tech_indicators(self,
                                  tech_data: pd.DataFrame) -> pd.DataFrame:
        """
        计算科技指标

        参数:
            tech_data: 原始科技数据

        返回:
            添加了计算指标的DataFrame
        """
        logger.info("计算科技指标...")

        try:
            df = tech_data.copy()

            # 1. 科技创新强度（综合指标）
            if 'patent_growth' in df.columns and 'breakthrough_score' in df.columns:
                df['tech_innovation_intensity'] = (
                    df['patent_growth'].fillna(0) * 0.4 +
                    df['breakthrough_score'] * 0.6
                )

            # 2. 专利活跃度（30日移动平均）
            if 'patent_count' in df.columns:
                df['patent_activity'] = df['patent_count'].rolling(window=30).mean()

            # 3. 技术成熟度（基于产业化进度）
            if 'industrialization_progress' in df.columns:
                df['tech_maturity'] = df['industrialization_progress']

            # 4. 技术突破动量（技术突破的变化率）
            if 'breakthrough_count' in df.columns:
                df['breakthrough_momentum'] = df['breakthrough_count'].diff()

            # 5. 科技综合得分
            if all(col in df.columns for col in ['patent_cumsum', 'breakthrough_count', 'industrialization_progress']):
                # 标准化各指标
                patent_norm = (df['patent_cumsum'] - df['patent_cumsum'].min()) / (df['patent_cumsum'].max() - df['patent_cumsum'].min() + 1e-10)
                breakthrough_norm = (df['breakthrough_count'] - df['breakthrough_count'].min()) / (df['breakthrough_count'].max() - df['breakthrough_count'].min() + 1e-10)
                industrial_norm = df['industrialization_progress']

                # 综合得分
                df['tech_score'] = (
                    patent_norm * 0.3 +
                    breakthrough_norm * 0.4 +
                    industrial_norm * 0.3
                )

            logger.info(f"科技指标计算完成，新增指标: {len(df.columns) - len(tech_data.columns)}个")

            return df

        except Exception as e:
            logger.error(f"科技指标计算失败: {e}")
            import traceback
            traceback.print_exc()
            return tech_data

    def get_tech_summary(self, tech_data: pd.DataFrame) -> Dict:
        """
        获取科技数据摘要

        参数:
            tech_data: 科技数据DataFrame

        返回:
            摘要字典
        """
        if tech_data.empty:
            return {}

        summary = {
            'data_points': len(tech_data),
            'indicators': len(tech_data.columns),
            'date_range': f"{tech_data.index.min()} - {tech_data.index.max()}",
        }

        # 最新值
        latest = tech_data.iloc[-1]
        summary['latest_values'] = {
            '累计专利': latest.get('patent_cumsum', None),
            '技术突破数': latest.get('breakthrough_count', None),
            '产业化进度': latest.get('industrialization_progress', None),
            '科技综合得分': latest.get('tech_score', None)
        }

        # 统计信息
        if 'tech_score' in tech_data.columns:
            summary['statistics'] = {
                '平均科技得分': tech_data['tech_score'].mean(),
                '科技得分波动': tech_data['tech_score'].std(),
                '最高科技得分': tech_data['tech_score'].max(),
                '最低科技得分': tech_data['tech_score'].min()
            }

        return summary
