"""
文件: src/data_collectors/macro_data.py
目标: 采集宏观经济数据（CPI、PMI、GDP、M2、利率等）
要求: 支持多数据源，计算宏观指标
版本: v1.0
"""

import pandas as pd
import numpy as np
import tushare as ts
from typing import Dict, List, Optional, Tuple
import logging
from datetime import datetime, timedelta
import requests
from bs4 import BeautifulSoup
import time

logger = logging.getLogger(__name__)

class MacroDataCollector:
    """宏观经济数据采集器"""

    def __init__(self, tushare_token: Optional[str] = None):
        """
        初始化宏观数据采集器

        参数:
            tushare_token: Tushare API token
        """
        # 初始化Tushare
        if tushare_token:
            ts.set_token(tushare_token)
        self.ts_pro = ts.pro_api()

        logger.info("=" * 80)
        logger.info("初始化宏观数据采集器")
        logger.info("=" * 80)

    def get_all_macro_data(self,
                          start_date: str,
                          end_date: str) -> pd.DataFrame:
        """
        获取所有宏观数据

        参数:
            start_date: 开始日期 (YYYY-MM-DD)
            end_date: 结束日期 (YYYY-MM-DD)

        返回:
            包含所有宏观指标的DataFrame
        """
        logger.info(f"获取宏观数据: {start_date} - {end_date}")

        try:
            # 1. CPI数据
            cpi_data = self.get_cpi_data(start_date, end_date)

            # 2. PMI数据
            pmi_data = self.get_pmi_data(start_date, end_date)

            # 3. GDP数据
            gdp_data = self.get_gdp_data(start_date, end_date)

            # 4. M2货币供应量
            m2_data = self.get_m2_data(start_date, end_date)

            # 5. 利率数据
            interest_data = self.get_interest_rate(start_date, end_date)

            # 6. 社会融资规模
            social_financing = self.get_social_financing(start_date, end_date)

            # 合并所有数据
            macro_data = self._merge_macro_data([
                cpi_data,
                pmi_data,
                gdp_data,
                m2_data,
                interest_data,
                social_financing
            ])

            # 计算宏观指标
            macro_data = self.calculate_macro_indicators(macro_data)

            logger.info(f"宏观数据获取完成，数据点: {len(macro_data)}, 指标数: {len(macro_data.columns)}")

            return macro_data

        except Exception as e:
            logger.error(f"获取宏观数据失败: {e}")
            import traceback
            traceback.print_exc()
            return pd.DataFrame()

    def get_cpi_data(self,
                     start_date: str,
                     end_date: str) -> pd.DataFrame:
        """
        获取CPI（居民消费价格指数）数据

        参数:
            start_date: 开始日期
            end_date: 结束日期

        返回:
            CPI数据DataFrame
        """
        logger.info("获取CPI数据...")

        try:
            # 使用Tushare获取CPI数据
            df = self.ts_pro.cn_cpi(
                start_date=start_date.replace('-', ''),
                end_date=end_date.replace('-', '')
            )

            if df.empty:
                logger.warning("CPI数据为空")
                return pd.DataFrame()

            # 处理数据
            df['month'] = pd.to_datetime(df['month'], format='%Y%m')
            df = df.set_index('month')
            df = df.sort_index()

            # 重命名列
            df = df.rename(columns={
                'nt_val': 'cpi_national',      # 全国CPI
                'nt_yoy': 'cpi_yoy',            # 同比增长
                'nt_mom': 'cpi_mom',            # 环比增长
                'nt_accu': 'cpi_accu'           # 累计值
            })

            # 选择需要的列
            result = df[['cpi_national', 'cpi_yoy', 'cpi_mom', 'cpi_accu']].copy()

            logger.info(f"CPI数据获取成功，数据点: {len(result)}")

            return result

        except Exception as e:
            logger.error(f"CPI数据获取失败: {e}")
            return pd.DataFrame()

    def get_pmi_data(self,
                     start_date: str,
                     end_date: str) -> pd.DataFrame:
        """
        获取PMI（采购经理指数）数据

        参数:
            start_date: 开始日期
            end_date: 结束日期

        返回:
            PMI数据DataFrame
        """
        logger.info("获取PMI数据...")

        try:
            # 使用Tushare获取PMI数据
            df = self.ts_pro.cn_ppi(
                start_date=start_date.replace('-', ''),
                end_date=end_date.replace('-', '')
            )

            if df.empty:
                logger.warning("PMI数据为空")
                return pd.DataFrame()

            # 处理数据
            df['month'] = pd.to_datetime(df['month'], format='%Y%m')
            df = df.set_index('month')
            df = df.sort_index()

            # 重命名列
            df = df.rename(columns={
                'ppi_yoy': 'pmi_yoy',           # 同比
                'ppi_mom': 'pmi_mom',           # 环比
                'ppi_accu': 'pmi_accu'          # 累计
            })

            # 选择需要的列
            result = df[['pmi_yoy', 'pmi_mom', 'pmi_accu']].copy()

            # 添加制造业PMI（如果有）
            try:
                pmi_mfg = self.ts_pro.cn_m(
                    start_date=start_date.replace('-', ''),
                    end_date=end_date.replace('-', '')
                )
                if not pmi_mfg.empty:
                    pmi_mfg['month'] = pd.to_datetime(pmi_mfg['month'], format='%Y%m')
                    pmi_mfg = pmi_mfg.set_index('month')
                    result = result.join(pmi_mfg[['pmi']], how='left')
                    result = result.rename(columns={'pmi': 'pmi_manufacturing'})
            except:
                pass

            logger.info(f"PMI数据获取成功，数据点: {len(result)}")

            return result

        except Exception as e:
            logger.error(f"PMI数据获取失败: {e}")
            return pd.DataFrame()

    def get_gdp_data(self,
                     start_date: str,
                     end_date: str) -> pd.DataFrame:
        """
        获取GDP（国内生产总值）数据

        参数:
            start_date: 开始日期
            end_date: 结束日期

        返回:
            GDP数据DataFrame
        """
        logger.info("获取GDP数据...")

        try:
            # 使用Tushare获取GDP数据
            df = self.ts_pro.cn_gdp(
                start_date=start_date.replace('-', '')[:6],  # GDP是季度数据
                end_date=end_date.replace('-', '')[:6]
            )

            if df.empty:
                logger.warning("GDP数据为空")
                return pd.DataFrame()

            # 处理数据
            # GDP数据的quarter格式可能是 "2025Q4"，需要特殊处理
            def parse_quarter(q_str):
                """解析季度字符串，如 "2025Q4" """
                try:
                    year = int(q_str[:4])
                    quarter = int(q_str[-1])
                    month = quarter * 3
                    return pd.Timestamp(year=year, month=month, day=1)
                except:
                    return pd.to_datetime(q_str, format='%Y%m')

            df['quarter'] = df['quarter'].apply(parse_quarter)
            df = df.set_index('quarter')
            df = df.sort_index()

            # 重命名列
            df = df.rename(columns={
                'gdp': 'gdp_value',             # GDP值
                'gdp_yoy': 'gdp_growth',        # GDP增长率
                'pi': 'gdp_primary',            # 第一产业
                'si': 'gdp_secondary',          # 第二产业
                'ti': 'gdp_tertiary'            # 第三产业
            })

            # 选择需要的列
            result = df[['gdp_value', 'gdp_growth', 'gdp_primary', 'gdp_secondary', 'gdp_tertiary']].copy()

            logger.info(f"GDP数据获取成功，数据点: {len(result)}")

            return result

        except Exception as e:
            logger.error(f"GDP数据获取失败: {e}")
            return pd.DataFrame()

    def get_m2_data(self,
                    start_date: str,
                    end_date: str) -> pd.DataFrame:
        """
        获取M2（货币供应量）数据

        参数:
            start_date: 开始日期
            end_date: 结束日期

        返回:
            M2数据DataFrame
        """
        logger.info("获取M2数据...")

        try:
            # 使用Tushare获取货币供应量数据
            df = self.ts_pro.cn_m(
                start_date=start_date.replace('-', ''),
                end_date=end_date.replace('-', '')
            )

            if df.empty:
                logger.warning("M2数据为空")
                return pd.DataFrame()

            # 处理数据
            df['month'] = pd.to_datetime(df['month'], format='%Y%m')
            df = df.set_index('month')
            df = df.sort_index()

            # 重命名列
            df = df.rename(columns={
                'm0': 'm0_value',               # M0
                'm0_yoy': 'm0_growth',          # M0同比
                'm1': 'm1_value',               # M1
                'm1_yoy': 'm1_growth',          # M1同比
                'm2': 'm2_value',               # M2
                'm2_yoy': 'm2_growth'           # M2同比
            })

            # 选择需要的列
            result = df[['m0_value', 'm0_growth', 'm1_value', 'm1_growth', 'm2_value', 'm2_growth']].copy()

            logger.info(f"M2数据获取成功，数据点: {len(result)}")

            return result

        except Exception as e:
            logger.error(f"M2数据获取失败: {e}")
            return pd.DataFrame()

    def get_interest_rate(self,
                         start_date: str,
                         end_date: str) -> pd.DataFrame:
        """
        获取利率数据（存款利率、贷款利率、Shibor等）

        参数:
            start_date: 开始日期
            end_date: 结束日期

        返回:
            利率数据DataFrame
        """
        logger.info("获取利率数据...")

        try:
            # 获取Shibor利率
            df = self.ts_pro.shibor(
                start_date=start_date.replace('-', ''),
                end_date=end_date.replace('-', '')
            )

            if df.empty:
                logger.warning("利率数据为空")
                return pd.DataFrame()

            # 处理数据
            df['date'] = pd.to_datetime(df['date'])
            df = df.set_index('date')
            df = df.sort_index()

            # 选择主要期限的利率
            result = df[['on', '1w', '2w', '1m', '3m', '6m', '9m', '1y']].copy()

            # 重命名列
            result = result.rename(columns={
                'on': 'shibor_on',              # 隔夜
                '1w': 'shibor_1w',              # 1周
                '2w': 'shibor_2w',              # 2周
                '1m': 'shibor_1m',              # 1月
                '3m': 'shibor_3m',              # 3月
                '6m': 'shibor_6m',              # 6月
                '9m': 'shibor_9m',              # 9月
                '1y': 'shibor_1y'               # 1年
            })

            logger.info(f"利率数据获取成功，数据点: {len(result)}")

            return result

        except Exception as e:
            logger.error(f"利率数据获取失败: {e}")
            return pd.DataFrame()

    def get_social_financing(self,
                            start_date: str,
                            end_date: str) -> pd.DataFrame:
        """
        获取社会融资规模数据

        参数:
            start_date: 开始日期
            end_date: 结束日期

        返回:
            社会融资规模DataFrame
        """
        logger.info("获取社会融资规模数据...")

        try:
            # 使用Tushare获取社会融资规模
            df = self.ts_pro.cn_sf(
                start_date=start_date.replace('-', ''),
                end_date=end_date.replace('-', '')
            )

            if df.empty:
                logger.warning("社会融资规模数据为空")
                return pd.DataFrame()

            # 处理数据
            df['month'] = pd.to_datetime(df['month'], format='%Y%m')
            df = df.set_index('month')
            df = df.sort_index()

            # 重命名列
            df = df.rename(columns={
                'rmb_loan': 'sf_rmb_loan',      # 人民币贷款
                'fx_loan': 'sf_fx_loan',        # 外币贷款
                'trust_loan': 'sf_trust',       # 信托贷款
                'bank_acc': 'sf_bank_acc',      # 银行承兑汇票
                'corp_bond': 'sf_corp_bond',    # 企业债券
                'stock': 'sf_stock',            # 股票融资
                'total': 'sf_total'             # 社融总量
            })

            # 选择需要的列
            result = df[['sf_rmb_loan', 'sf_fx_loan', 'sf_trust', 'sf_bank_acc',
                        'sf_corp_bond', 'sf_stock', 'sf_total']].copy()

            logger.info(f"社会融资规模数据获取成功，数据点: {len(result)}")

            return result

        except Exception as e:
            logger.error(f"社会融资规模数据获取失败: {e}")
            return pd.DataFrame()

    def _merge_macro_data(self, data_list: List[pd.DataFrame]) -> pd.DataFrame:
        """
        合并多个宏观数据DataFrame

        参数:
            data_list: DataFrame列表

        返回:
            合并后的DataFrame
        """
        logger.info("合并宏观数据...")

        # 过滤空DataFrame
        valid_data = [df for df in data_list if not df.empty]

        if not valid_data:
            logger.warning("没有有效的宏观数据")
            return pd.DataFrame()

        # 合并所有数据
        result = valid_data[0]
        for df in valid_data[1:]:
            result = result.join(df, how='outer')

        # 前向填充缺失值（宏观数据通常是月度或季度）
        result = result.fillna(method='ffill')

        # 后向填充剩余缺失值
        result = result.fillna(method='bfill')

        # 填充仍然缺失的值为0
        result = result.fillna(0)

        logger.info(f"宏观数据合并完成，总指标数: {len(result.columns)}")

        return result

    def calculate_macro_indicators(self, macro_data: pd.DataFrame) -> pd.DataFrame:
        """
        计算宏观指标

        参数:
            macro_data: 原始宏观数据

        返回:
            添加了计算指标的DataFrame
        """
        logger.info("计算宏观指标...")

        try:
            df = macro_data.copy()

            # 1. 经济景气度得分（综合指标）
            # 基于CPI、PMI、GDP增长率的加权平均
            if 'cpi_yoy' in df.columns and 'gdp_growth' in df.columns:
                # CPI标准化（2-3%为最优）
                cpi_score = 1 - np.abs(df['cpi_yoy'] - 2.5) / 5
                cpi_score = cpi_score.clip(0, 1)

                # GDP增长率标准化（6-8%为最优）
                gdp_score = 1 - np.abs(df['gdp_growth'] - 7) / 10
                gdp_score = gdp_score.clip(0, 1)

                # PMI标准化（50以上为扩张）
                if 'pmi_manufacturing' in df.columns:
                    pmi_score = (df['pmi_manufacturing'] - 45) / 10
                    pmi_score = pmi_score.clip(0, 1)
                else:
                    pmi_score = 0.5

                # 综合得分
                df['economic_score'] = (cpi_score * 0.3 + gdp_score * 0.4 + pmi_score * 0.3)

            # 2. CPI标准化（0-1范围）
            if 'cpi_yoy' in df.columns:
                df['cpi_norm'] = (df['cpi_yoy'] - df['cpi_yoy'].min()) / (df['cpi_yoy'].max() - df['cpi_yoy'].min() + 1e-10)

            # 3. PMI标准化
            if 'pmi_yoy' in df.columns:
                df['pmi_norm'] = (df['pmi_yoy'] - df['pmi_yoy'].min()) / (df['pmi_yoy'].max() - df['pmi_yoy'].min() + 1e-10)

            # 4. M2增速（同比）
            if 'm2_value' in df.columns:
                df['m2_growth_rate'] = df['m2_value'].pct_change(12) * 100  # 年度同比

            # 5. 利率趋势（3个月移动平均）
            if 'shibor_3m' in df.columns:
                df['interest_trend'] = df['shibor_3m'].rolling(window=3).mean()

            # 6. 社融增速
            if 'sf_total' in df.columns:
                df['social_financing'] = df['sf_total']
                df['sf_growth_rate'] = df['sf_total'].pct_change(12) * 100

            # 7. 国际环境风险分（简化版，基于利率波动）
            if 'shibor_3m' in df.columns:
                volatility = df['shibor_3m'].rolling(window=12).std()
                df['global_risk'] = (volatility - volatility.min()) / (volatility.max() - volatility.min() + 1e-10)

            # 8. 货币政策宽松度（M2增速 - GDP增速）
            if 'm2_growth_rate' in df.columns and 'gdp_growth' in df.columns:
                df['monetary_policy_ease'] = df['m2_growth_rate'] - df['gdp_growth']

            # 9. 通胀压力指数
            if 'cpi_yoy' in df.columns and 'pmi_yoy' in df.columns:
                df['inflation_pressure'] = (df['cpi_yoy'] + df['pmi_yoy']) / 2

            logger.info(f"宏观指标计算完成，新增指标: {len(df.columns) - len(macro_data.columns)}个")

            return df

        except Exception as e:
            logger.error(f"宏观指标计算失败: {e}")
            import traceback
            traceback.print_exc()
            return macro_data

    def get_macro_summary(self, macro_data: pd.DataFrame) -> Dict:
        """
        获取宏观数据摘要

        参数:
            macro_data: 宏观数据DataFrame

        返回:
            摘要字典
        """
        if macro_data.empty:
            return {}

        summary = {
            'data_points': len(macro_data),
            'indicators': len(macro_data.columns),
            'date_range': f"{macro_data.index.min()} - {macro_data.index.max()}",
            'completeness': (1 - macro_data.isnull().sum().sum() / (len(macro_data) * len(macro_data.columns))) * 100
        }

        # 最新值
        latest = macro_data.iloc[-1]
        summary['latest_values'] = {
            'CPI同比': latest.get('cpi_yoy', None),
            'GDP增长': latest.get('gdp_growth', None),
            'M2增长': latest.get('m2_growth', None),
            '经济景气度': latest.get('economic_score', None)
        }

        return summary
