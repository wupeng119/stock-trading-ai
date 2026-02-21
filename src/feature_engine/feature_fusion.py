"""
文件: src/feature_engine/feature_fusion.py
目标: 融合所有维度的特征 (PDF第2页表格)
要求: 将非结构化数据转化为结构化特征
版本: v2.0 - 补充数据对齐方法
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)

class MultiDimensionFeatureFusion:
    def __init__(self, time_lag_days: int = 5):
        self.time_lag = time_lag_days  # 政策滞后效应（PDF第8页）
        logger.info(f"初始化多维度特征融合器，滞后天数: {time_lag_days}")

    def fuse_all_features(self,
                         financial_data: pd.DataFrame,
                         policy_scores: List[Dict],
                         macro_data: pd.DataFrame,
                         sentiment_data: pd.DataFrame,
                         tech_data: pd.DataFrame) -> pd.DataFrame:
        """融合所有维度的特征"""

        logger.info("开始融合多维度特征...")

        # 1. 对齐时间索引
        aligned_data = self.align_time_series(
            financial_data,
            policy_scores,
            macro_data,
            sentiment_data,
            tech_data
        )

        # 2. 创建特征DataFrame
        features = pd.DataFrame(index=aligned_data['financial'].index)

        # 3. 金融维度特征 (PDF第1页)
        features = self.add_financial_features(features, aligned_data['financial'])

        # 4. 政策维度特征
        features = self.add_policy_features(features, aligned_data['policy'])

        # 5. 宏观维度特征
        features = self.add_macro_features(features, aligned_data['macro'])

        # 6. 情绪维度特征
        features = self.add_sentiment_features(features, aligned_data['sentiment'])

        # 7. 科技维度特征
        features = self.add_tech_features(features, aligned_data['tech'])

        # 8. 交互特征和衍生特征
        features = self.create_interaction_features(features)

        # 9. 滞后特征 (考虑政策滞后效应)
        features = self.add_lag_features(features)

        logger.info(f"特征融合完成，总特征数: {len(features.columns)}")

        return features

    def align_time_series(self, financial_data, policy_data,
                         macro_data, sentiment_data, tech_data):
        """对齐所有数据的时间序列"""

        logger.info("开始对齐时间序列...")

        # 以金融数据的时间为基准
        base_index = financial_data.index

        # 对每个数据源进行时间对齐
        aligned = {
            'financial': financial_data,
            'policy': self.align_policy_data(policy_data, base_index),
            'macro': self.align_macro_data(macro_data, base_index),
            'sentiment': self.align_sentiment_data(sentiment_data, base_index),
            'tech': self.align_tech_data(tech_data, base_index)
        }

        logger.info("时间序列对齐完成")

        return aligned

    def align_policy_data(self, policy_data: List[Dict],
                         base_index: pd.DatetimeIndex) -> pd.DataFrame:
        """
        对齐政策数据到基准时间索引

        政策数据特点：
        - 不规则发布（可能几天一次）
        - 需要前向填充（政策持续生效）
        - 考虑滞后效应
        """
        logger.info("对齐政策数据...")

        # 1. 将政策列表转换为DataFrame
        if not policy_data:
            # 如果没有政策数据，返回空DataFrame
            return pd.DataFrame(index=base_index, columns=[
                'policy_bullish_score', 'industry_match', 'sentiment_score',
                'policy_length', 'industry_coverage'
            ]).fillna(0)

        policy_df = pd.DataFrame(policy_data)

        # 2. 确保有日期列
        if 'date' in policy_df.columns:
            policy_df['date'] = pd.to_datetime(policy_df['date'])
            policy_df = policy_df.set_index('date')

        # 3. 重采样到基准索引（前向填充）
        aligned_policy = policy_df.reindex(base_index, method='ffill')

        # 4. 填充缺失值（政策发布前的日期）
        aligned_policy = aligned_policy.fillna(0)

        logger.info(f"政策数据对齐完成，数据点: {len(aligned_policy)}")

        return aligned_policy

    def align_macro_data(self, macro_data: pd.DataFrame,
                        base_index: pd.DatetimeIndex) -> pd.DataFrame:
        """
        对齐宏观数据到基准时间索引

        宏观数据特点：
        - 月度或季度发布
        - 需要前向填充（数据持续有效）
        - 可能需要插值
        """
        logger.info("对齐宏观数据...")

        if macro_data.empty:
            # 返回空DataFrame
            return pd.DataFrame(index=base_index, columns=[
                'economic_score', 'cpi_norm', 'pmi_norm',
                'gdp_growth', 'social_financing', 'global_risk'
            ]).fillna(0)

        # 1. 确保索引是日期类型
        if not isinstance(macro_data.index, pd.DatetimeIndex):
            if 'date' in macro_data.columns:
                macro_data['date'] = pd.to_datetime(macro_data['date'])
                macro_data = macro_data.set_index('date')

        # 2. 重采样到基准索引（前向填充）
        aligned_macro = macro_data.reindex(base_index, method='ffill')

        # 3. 对于仍然缺失的值，使用后向填充
        aligned_macro = aligned_macro.fillna(method='bfill')

        # 4. 如果还有缺失，填充0
        aligned_macro = aligned_macro.fillna(0)

        logger.info(f"宏观数据对齐完成，数据点: {len(aligned_macro)}")

        return aligned_macro

    def align_sentiment_data(self, sentiment_data: pd.DataFrame,
                            base_index: pd.DatetimeIndex) -> pd.DataFrame:
        """
        对齐情绪数据到基准时间索引

        情绪数据特点：
        - 每日更新
        - 可能有缺失（节假日）
        - 需要插值处理
        """
        logger.info("对齐情绪数据...")

        if sentiment_data.empty:
            return pd.DataFrame(index=base_index, columns=[
                'hotness', 'news_score', 'social_score',
                'rating', 'search_index'
            ]).fillna(0)

        # 1. 确保索引是日期类型
        if not isinstance(sentiment_data.index, pd.DatetimeIndex):
            if 'date' in sentiment_data.columns:
                sentiment_data['date'] = pd.to_datetime(sentiment_data['date'])
                sentiment_data = sentiment_data.set_index('date')

        # 2. 重采样到基准索引
        aligned_sentiment = sentiment_data.reindex(base_index)

        # 3. 线性插值填充缺失值（情绪数据适合插值）
        aligned_sentiment = aligned_sentiment.interpolate(method='linear', limit_direction='both')

        # 4. 填充剩余缺失值
        aligned_sentiment = aligned_sentiment.fillna(0)

        logger.info(f"情绪数据对齐完成，数据点: {len(aligned_sentiment)}")

        return aligned_sentiment

    def align_tech_data(self, tech_data: pd.DataFrame,
                       base_index: pd.DatetimeIndex) -> pd.DataFrame:
        """
        对齐科技数据到基准时间索引

        科技数据特点：
        - 不规则发布
        - 需要前向填充（技术进展持续有效）
        - 可能长期无更新
        """
        logger.info("对齐科技数据...")

        if tech_data.empty:
            return pd.DataFrame(index=base_index, columns=[
                'achievement_score', 'patent_count',
                'breakthrough_level', 'progress'
            ]).fillna(0)

        # 1. 确保索引是日期类型
        if not isinstance(tech_data.index, pd.DatetimeIndex):
            if 'date' in tech_data.columns:
                tech_data['date'] = pd.to_datetime(tech_data['date'])
                tech_data = tech_data.set_index('date')

        # 2. 重采样到基准索引（前向填充）
        aligned_tech = tech_data.reindex(base_index, method='ffill')

        # 3. 填充缺失值
        aligned_tech = aligned_tech.fillna(0)

        logger.info(f"科技数据对齐完成，数据点: {len(aligned_tech)}")

        return aligned_tech

    def add_financial_features(self, features_df: pd.DataFrame,
                              financial_data: pd.DataFrame) -> pd.DataFrame:
        """添加金融维度特征 (PDF第1页)"""

        logger.info("添加金融维度特征...")

        # 直接复制金融数据的所有列
        for col in financial_data.columns:
            features_df[col] = financial_data[col]

        return features_df

    def add_policy_features(self, features_df: pd.DataFrame,
                           policy_data: pd.DataFrame) -> pd.DataFrame:
        """添加政策维度特征 (PDF第2页)"""

        logger.info("添加政策维度特征...")

        # 1. 政策利好度
        if 'policy_bullish_score' in policy_data.columns:
            features_df['policy_bullish'] = policy_data['policy_bullish_score']

        # 2. 行业匹配度
        if 'industry_match' in policy_data.columns:
            features_df['industry_match'] = policy_data['industry_match']

        # 3. 情感得分
        if 'sentiment_score' in policy_data.columns:
            features_df['policy_sentiment'] = policy_data['sentiment_score']

        # 4. 政策长度（代表政策重要性）
        if 'policy_length' in policy_data.columns:
            max_length = policy_data['policy_length'].max()
            if max_length > 0:
                features_df['policy_length_norm'] = policy_data['policy_length'] / max_length
            else:
                features_df['policy_length_norm'] = 0

        # 5. 主要受益行业数
        if 'industry_coverage' in policy_data.columns:
            features_df['policy_industry_count'] = policy_data['industry_coverage'].apply(
                lambda x: sum(1 for v in x.values() if v > 0.1) if isinstance(x, dict) else 0
            )

        return features_df

    def add_macro_features(self, features_df: pd.DataFrame,
                          macro_data: pd.DataFrame) -> pd.DataFrame:
        """添加宏观经济特征 (PDF第2页)"""

        logger.info("添加宏观经济特征...")

        # 1. 经济景气度得分
        if 'economic_score' in macro_data.columns:
            features_df['economic_score'] = macro_data['economic_score']

        # 2. CPI标准化
        if 'cpi_norm' in macro_data.columns:
            features_df['cpi_normalized'] = macro_data['cpi_norm']

        # 3. PMI标准化
        if 'pmi_norm' in macro_data.columns:
            features_df['pmi_normalized'] = macro_data['pmi_norm']

        # 4. GDP增速
        if 'gdp_growth' in macro_data.columns:
            features_df['gdp_growth'] = macro_data['gdp_growth']

        # 5. 社融数据
        if 'social_financing' in macro_data.columns:
            features_df['social_financing'] = macro_data['social_financing']

        # 6. 国际环境风险分
        if 'global_risk' in macro_data.columns:
            features_df['global_risk_score'] = macro_data['global_risk']

        return features_df

    def add_tech_features(self, features_df: pd.DataFrame,
                         tech_data: pd.DataFrame) -> pd.DataFrame:
        """添加科技维度特征 (PDF第2页)"""

        logger.info("添加科技维度特征...")

        # 1. 科技成果落地预期分
        if 'achievement_score' in tech_data.columns:
            features_df['tech_achievement_score'] = tech_data['achievement_score']

        # 2. 专利数量（标准化）
        if 'patent_count' in tech_data.columns:
            max_patents = tech_data['patent_count'].max()
            if max_patents > 0:
                features_df['patent_count_norm'] = tech_data['patent_count'] / max_patents
            else:
                features_df['patent_count_norm'] = 0

        # 3. 技术突破等级
        if 'breakthrough_level' in tech_data.columns:
            features_df['tech_breakthrough_level'] = tech_data['breakthrough_level']

        # 4. 产业化进度
        if 'progress' in tech_data.columns:
            features_df['industrialization_progress'] = tech_data['progress']

        return features_df

    def add_sentiment_features(self, features_df: pd.DataFrame,
                              sentiment_data: pd.DataFrame) -> pd.DataFrame:
        """添加市场情绪特征 (PDF第2页)"""

        logger.info("添加市场情绪特征...")

        # 1. 情绪热度值
        if 'hotness' in sentiment_data.columns:
            features_df['sentiment_hotness'] = sentiment_data['hotness']

        # 2. 新闻情感得分
        if 'news_score' in sentiment_data.columns:
            features_df['news_sentiment'] = sentiment_data['news_score']

        # 3. 社交媒体情感
        if 'social_score' in sentiment_data.columns:
            features_df['social_media_sentiment'] = sentiment_data['social_score']

        # 4. 研报评级
        if 'rating' in sentiment_data.columns:
            features_df['research_report_rating'] = sentiment_data['rating']

        # 5. 搜索热度
        if 'search_index' in sentiment_data.columns:
            features_df['search_hotness'] = sentiment_data['search_index']

        return features_df

    def add_lag_features(self, features_df: pd.DataFrame) -> pd.DataFrame:
        """添加滞后特征 (考虑政策滞后效应)"""

        logger.info(f"添加滞后特征，滞后天数: {self.time_lag}...")

        for col in features_df.columns:
            if col.startswith('policy_'):
                # 创建滞后1-5天的特征
                for lag in range(1, self.time_lag + 1):
                    features_df[f'{col}_lag{lag}'] = features_df[col].shift(lag)

        return features_df

    def create_interaction_features(self, features_df: pd.DataFrame) -> pd.DataFrame:
        """创建交互特征"""

        logger.info("创建交互特征...")

        # 1. 政策与情绪的交互
        if 'policy_bullish' in features_df.columns and 'sentiment_hotness' in features_df.columns:
            features_df['policy_sentiment_interaction'] = (
                features_df['policy_bullish'] * features_df['sentiment_hotness']
            )

        # 2. 宏观与资金的交互
        if 'economic_score' in features_df.columns and '主力资金占比' in features_df.columns:
            features_df['macro_money_interaction'] = (
                features_df['economic_score'] * features_df['主力资金占比']
            )

        # 3. 科技与政策的交互
        if 'tech_achievement_score' in features_df.columns and 'policy_bullish' in features_df.columns:
            features_df['tech_policy_interaction'] = (
                features_df['tech_achievement_score'] * features_df['policy_bullish']
            )

        return features_df
