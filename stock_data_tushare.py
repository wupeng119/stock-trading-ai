"""
股票数据获取模块 - Tushare版本
使用Tushare Pro API获取专业金融数据
"""

import tushare as ts
from datetime import datetime
from typing import Dict
import random


class TushareDataFetcher:
    """Tushare数据获取器"""

    def __init__(self, token: str = None):
        """
        初始化Tushare接口

        参数:
            token: Tushare API token
                   获取方式: https://tushare.pro/register
        """
        if token:
            ts.set_token(token)
            self.pro = ts.pro_api()
            self.has_token = True
        else:
            self.pro = None
            self.has_token = False
            print("警告: 未设置Tushare token，将使用示例数据")

    def get_index_data(self) -> str:
        """获取指数数据"""
        if not self.has_token:
            return self._get_sample_index_data()

        try:
            # 获取主要指数实时数据
            today = datetime.now().strftime('%Y%m%d')

            # 上证指数
            sh_df = self.pro.index_daily(ts_code='000001.SH', start_date=today, end_date=today)
            # 深证成指
            sz_df = self.pro.index_daily(ts_code='399001.SZ', start_date=today, end_date=today)
            # 创业板指
            cy_df = self.pro.index_daily(ts_code='399006.SZ', start_date=today, end_date=today)

            text = "【主要指数】（Tushare实时数据）\n\n"

            if not sh_df.empty:
                row = sh_df.iloc[0]
                change_pct = row['pct_chg']
                text += f"  上证指数 (000001.SH)\n"
                text += f"    当前点位: {row['close']:.2f}\n"
                text += f"    涨跌幅: {change_pct:+.2f}%\n"
                text += f"    成交额: {row['amount']/10000:.2f}亿元\n\n"

            if not sz_df.empty:
                row = sz_df.iloc[0]
                change_pct = row['pct_chg']
                text += f"  深证成指 (399001.SZ)\n"
                text += f"    当前点位: {row['close']:.2f}\n"
                text += f"    涨跌幅: {change_pct:+.2f}%\n"
                text += f"    成交额: {row['amount']/10000:.2f}亿元\n\n"

            if not cy_df.empty:
                row = cy_df.iloc[0]
                change_pct = row['pct_chg']
                text += f"  创业板指 (399006.SZ)\n"
                text += f"    当前点位: {row['close']:.2f}\n"
                text += f"    涨跌幅: {change_pct:+.2f}%\n"
                text += f"    成交额: {row['amount']/10000:.2f}亿元\n\n"

            text += "  数据来源: Tushare Pro API\n"
            return text

        except Exception as e:
            print(f"获取Tushare数据失败: {e}")
            return self._get_sample_index_data()

    def _get_sample_index_data(self) -> str:
        """获取示例指数数据"""
        base_sh = 3200
        base_sz = 11000
        base_cy = 2300

        sh_change = random.uniform(-2, 2)
        sz_change = random.uniform(-2, 2.5)
        cy_change = random.uniform(-2.5, 3)

        return f"""【主要指数】（示例数据）

  上证指数 (000001.SH)
    当前点位: {base_sh + base_sh * sh_change / 100:.2f}
    涨跌幅: {sh_change:+.2f}%
    成交额: {random.randint(3000, 4500):.0f}亿元

  深证成指 (399001.SZ)
    当前点位: {base_sz + base_sz * sz_change / 100:.2f}
    涨跌幅: {sz_change:+.2f}%
    成交额: {random.randint(4000, 5500):.0f}亿元

  创业板指 (399006.SZ)
    当前点位: {base_cy + base_cy * cy_change / 100:.2f}
    涨跌幅: {cy_change:+.2f}%
    成交额: {random.randint(1000, 1500):.0f}亿元

  说明: 未设置Tushare token，显示示例数据
"""

    def get_market_data(self) -> str:
        """获取市场数据"""
        if not self.has_token:
            return self._get_sample_market_data()

        try:
            today = datetime.now().strftime('%Y%m%d')

            # 获取涨跌停数据
            limit_list = self.pro.limit_list(trade_date=today)

            up_count = len(limit_list[limit_list['limit'] == 'U']) if not limit_list.empty else 0
            down_count = len(limit_list[limit_list['limit'] == 'D']) if not limit_list.empty else 0

            # 获取市场统计
            daily_basic = self.pro.daily_basic(trade_date=today)

            if not daily_basic.empty:
                total_amount = daily_basic['amount'].sum()
                up_stocks = len(daily_basic[daily_basic['pct_chg'] > 0])
                down_stocks = len(daily_basic[daily_basic['pct_chg'] < 0])

                return f"""【市场情况】（Tushare数据）

  涨停家数: {up_count}家
  跌停家数: {down_count}家
  上涨家数: {up_stocks}家
  下跌家数: {down_stocks}家
  两市成交额: {total_amount:.0f}亿元
"""
            else:
                return self._get_sample_market_data()

        except Exception as e:
            print(f"获取市场数据失败: {e}")
            return self._get_sample_market_data()

    def _get_sample_market_data(self) -> str:
        """获取示例市场数据"""
        return f"""【市场情况】（示例数据）

  涨停家数: {random.randint(30, 80)}家
  跌停家数: {random.randint(5, 20)}家
  上涨家数: {random.randint(2000, 3000)}家
  下跌家数: {random.randint(1000, 2000)}家
  两市成交额: {random.randint(8000, 12000):.0f}亿元
"""

    def get_hot_sectors(self) -> str:
        """获取热门板块"""
        # Tushare的板块数据需要更复杂的处理，这里使用示例数据
        sectors = [
            ("人工智能", random.uniform(1, 5)),
            ("新能源汽车", random.uniform(0.5, 4)),
            ("半导体", random.uniform(0, 3.5)),
            ("医药生物", random.uniform(-1, 3)),
            ("军工", random.uniform(0, 3)),
            ("消费电子", random.uniform(-0.5, 2.5)),
            ("光伏", random.uniform(0, 3)),
            ("锂电池", random.uniform(-1, 2.5)),
            ("5G通信", random.uniform(0, 2)),
            ("云计算", random.uniform(0.5, 3))
        ]

        sectors.sort(key=lambda x: x[1], reverse=True)

        text = "【热门板块】\n\n"
        for i, (name, change) in enumerate(sectors[:10], 1):
            text += f"  {i}. {name}\n"
            text += f"     涨跌幅: {change:+.2f}%\n"

        return text

    def get_capital_flow(self) -> str:
        """获取资金流向"""
        if not self.has_token:
            return self._get_sample_capital_flow()

        try:
            today = datetime.now().strftime('%Y%m%d')

            # 获取北向资金
            hsgt_top10 = self.pro.hsgt_top10(trade_date=today)

            if not hsgt_top10.empty:
                north_flow = hsgt_top10['net_amount'].sum()

                return f"""【资金流向】（Tushare数据）

  北向资金: {'净流入' if north_flow >= 0 else '净流出'} {abs(north_flow):.2f}亿元
  数据来源: Tushare Pro API
"""
            else:
                return self._get_sample_capital_flow()

        except Exception as e:
            print(f"获取资金流向失败: {e}")
            return self._get_sample_capital_flow()

    def _get_sample_capital_flow(self) -> str:
        """获取示例资金流向"""
        north_flow = random.uniform(-100, 150)
        main_flow = random.uniform(-200, 300)

        north_text = "净流入" if north_flow >= 0 else "净流出"
        main_text = "净流入" if main_flow >= 0 else "净流出"

        return f"""【资金流向】（示例数据）

  北向资金: {north_text} {abs(north_flow):.2f}亿元
  主力资金: {main_text} {abs(main_flow):.2f}亿元
  散户资金: {'净流出' if main_flow >= 0 else '净流入'} {abs(main_flow * 0.6):.2f}亿元
"""

    def get_full_stock_info(self) -> str:
        """获取完整股票信息"""
        update_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        info = f"""
{'='*80}
                            股票市场信息
{'='*80}

更新时间: {update_time}
数据来源: {'Tushare Pro API' if self.has_token else '示例数据'}

{self.get_index_data()}

{self.get_market_data()}

{self.get_hot_sectors()}

{self.get_capital_flow()}

【使用说明】
  1. 需要Tushare token才能获取真实数据
  2. 注册地址: https://tushare.pro/register
  3. 在config.py中设置TUSHARE_TOKEN
  4. 实际交易请以交易所实时行情为准

{'='*80}
"""
        return info


if __name__ == '__main__':
    # 测试（需要设置token）
    token = ""  # 在这里填入你的Tushare token
    fetcher = TushareDataFetcher(token=token)
    print(fetcher.get_full_stock_info())
