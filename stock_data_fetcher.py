"""
股票数据获取模块
使用akshare获取真实的股票市场数据
"""

import akshare as ak
from datetime import datetime
from typing import Dict, List, Optional


class StockDataFetcher:
    """股票数据获取器"""

    def __init__(self):
        self.cache = {}
        self.cache_time = None

    def get_index_realtime(self) -> Dict:
        """获取主要指数实时数据"""
        try:
            # 获取A股主要指数实时行情
            result = {
                'success': True,
                'data': {},
                'update_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }

            # 获取所有指数数据
            try:
                index_data = ak.stock_zh_index_spot()

                # 上证指数
                sh = index_data[index_data['代码'] == '000001']
                if not sh.empty:
                    row = sh.iloc[0]
                    result['data']['上证指数'] = {
                        'code': '000001',
                        'price': float(row['最新价']),
                        'change_pct': float(row['涨跌幅']),
                        'change': float(row['涨跌额']),
                        'volume': float(row['成交量']),
                        'amount': float(row['成交额'])
                    }

                # 深证成指
                sz = index_data[index_data['代码'] == '399001']
                if not sz.empty:
                    row = sz.iloc[0]
                    result['data']['深证成指'] = {
                        'code': '399001',
                        'price': float(row['最新价']),
                        'change_pct': float(row['涨跌幅']),
                        'change': float(row['涨跌额']),
                        'volume': float(row['成交量']),
                        'amount': float(row['成交额'])
                    }

                # 创业板指
                cy = index_data[index_data['代码'] == '399006']
                if not cy.empty:
                    row = cy.iloc[0]
                    result['data']['创业板指'] = {
                        'code': '399006',
                        'price': float(row['最新价']),
                        'change_pct': float(row['涨跌幅']),
                        'change': float(row['涨跌额']),
                        'volume': float(row['成交量']),
                        'amount': float(row['成交额'])
                    }

            except Exception as e:
                print(f"获取指数数据失败: {e}")

            return result

        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'data': {}
            }

    def get_market_overview(self) -> Dict:
        """获取市场概览数据"""
        try:
            result = {
                'success': True,
                'data': {},
                'update_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }

            # 获取涨跌停数据
            try:
                limit_up = ak.stock_zt_pool_em(date=datetime.now().strftime('%Y%m%d'))
                result['data']['涨停数'] = len(limit_up) if not limit_up.empty else 0
            except:
                result['data']['涨停数'] = 0

            try:
                limit_down = ak.stock_zt_pool_dtgc_em(date=datetime.now().strftime('%Y%m%d'))
                result['data']['跌停数'] = len(limit_down) if not limit_down.empty else 0
            except:
                result['data']['跌停数'] = 0

            # 获取两市成交额
            try:
                market_data = ak.stock_zh_a_spot_em()
                if not market_data.empty:
                    total_amount = market_data['成交额'].sum() / 100000000  # 转换为亿元
                    result['data']['两市成交额'] = total_amount
                    result['data']['上涨家数'] = len(market_data[market_data['涨跌幅'] > 0])
                    result['data']['下跌家数'] = len(market_data[market_data['涨跌幅'] < 0])
            except Exception as e:
                print(f"获取市场数据失败: {e}")

            return result

        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'data': {}
            }

    def get_hot_sectors(self) -> Dict:
        """获取热门板块数据"""
        try:
            result = {
                'success': True,
                'data': [],
                'update_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }

            # 获取板块行情
            try:
                sector_data = ak.stock_board_industry_name_em()
                if not sector_data.empty:
                    # 按涨跌幅排序，取前10
                    top_sectors = sector_data.nlargest(10, '涨跌幅')

                    for _, row in top_sectors.iterrows():
                        result['data'].append({
                            'name': row['板块名称'],
                            'change_pct': float(row['涨跌幅']),
                            'leader': row.get('领涨股票', '-'),
                            'leader_change': float(row.get('领涨股票涨跌幅', 0))
                        })
            except Exception as e:
                print(f"获取板块数据失败: {e}")

            return result

        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'data': []
            }

    def get_capital_flow(self) -> Dict:
        """获取资金流向数据"""
        try:
            result = {
                'success': True,
                'data': {},
                'update_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }

            # 获取北向资金流向
            try:
                north_flow = ak.stock_hsgt_fund_flow_summary_em()
                if not north_flow.empty:
                    latest = north_flow.iloc[-1]
                    result['data']['北向资金'] = {
                        'net_flow': float(latest['北上资金']),
                        'date': str(latest['日期'])
                    }
            except Exception as e:
                print(f"获取北向资金失败: {e}")

            # 获取主力资金流向
            try:
                main_flow = ak.stock_individual_fund_flow_rank(indicator="今日")
                if not main_flow.empty:
                    total_main = main_flow['主力净流入-净额'].sum() / 100000000  # 转换为亿元
                    result['data']['主力资金'] = {
                        'net_flow': total_main
                    }
            except Exception as e:
                print(f"获取主力资金失败: {e}")

            return result

        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'data': {}
            }

    def get_stock_info(self, symbol: str) -> Optional[Dict]:
        """获取个股信息"""
        try:
            stock_data = ak.stock_zh_a_spot_em()
            stock = stock_data[stock_data['代码'] == symbol]

            if stock.empty:
                return None

            row = stock.iloc[0]
            return {
                'code': symbol,
                'name': row['名称'],
                'price': float(row['最新价']),
                'change_pct': float(row['涨跌幅']),
                'change': float(row['涨跌额']),
                'volume': float(row['成交量']),
                'amount': float(row['成交额']),
                'high': float(row['最高']),
                'low': float(row['最低']),
                'open': float(row['今开']),
                'pre_close': float(row['昨收'])
            }

        except Exception as e:
            print(f"获取个股信息失败: {e}")
            return None

    def format_index_data(self, index_data: Dict) -> str:
        """格式化指数数据为文本"""
        if not index_data.get('success'):
            return f"获取数据失败: {index_data.get('error', '未知错误')}"

        text = f"更新时间: {index_data['update_time']}\n\n"

        for name, data in index_data['data'].items():
            change_symbol = '+' if data['change_pct'] >= 0 else ''
            text += f"{name} ({data['code']})\n"
            text += f"  当前点位: {data['price']:.2f}\n"
            text += f"  涨跌幅: {change_symbol}{data['change_pct']:.2f}%\n"
            text += f"  涨跌额: {change_symbol}{data['change']:.2f}\n"
            text += f"  成交额: {data['amount']/100000000:.2f}亿元\n\n"

        return text

    def format_market_overview(self, market_data: Dict) -> str:
        """格式化市场概览数据"""
        if not market_data.get('success'):
            return f"获取数据失败: {market_data.get('error', '未知错误')}"

        text = f"更新时间: {market_data['update_time']}\n\n"
        data = market_data['data']

        if '两市成交额' in data:
            text += f"两市成交额: {data['两市成交额']:.2f}亿元\n"
        if '上涨家数' in data:
            text += f"上涨家数: {data['上涨家数']}家\n"
        if '下跌家数' in data:
            text += f"下跌家数: {data['下跌家数']}家\n"
        if '涨停数' in data:
            text += f"涨停家数: {data['涨停数']}家\n"
        if '跌停数' in data:
            text += f"跌停家数: {data['跌停数']}家\n"

        return text

    def format_hot_sectors(self, sector_data: Dict) -> str:
        """格式化热门板块数据"""
        if not sector_data.get('success'):
            return f"获取数据失败: {sector_data.get('error', '未知错误')}"

        text = f"更新时间: {sector_data['update_time']}\n\n"

        for i, sector in enumerate(sector_data['data'][:10], 1):
            change_symbol = '+' if sector['change_pct'] >= 0 else ''
            text += f"{i}. {sector['name']}\n"
            text += f"   涨跌幅: {change_symbol}{sector['change_pct']:.2f}%\n"
            if sector['leader'] != '-':
                text += f"   领涨股: {sector['leader']} ({change_symbol}{sector['leader_change']:.2f}%)\n"
            text += "\n"

        return text

    def format_capital_flow(self, flow_data: Dict) -> str:
        """格式化资金流向数据"""
        if not flow_data.get('success'):
            return f"获取数据失败: {flow_data.get('error', '未知错误')}"

        text = f"更新时间: {flow_data['update_time']}\n\n"
        data = flow_data['data']

        if '北向资金' in data:
            north = data['北向资金']
            flow_symbol = '净流入' if north['net_flow'] >= 0 else '净流出'
            text += f"北向资金: {flow_symbol} {abs(north['net_flow'])/100000000:.2f}亿元\n"

        if '主力资金' in data:
            main = data['主力资金']
            flow_symbol = '净流入' if main['net_flow'] >= 0 else '净流出'
            text += f"主力资金: {flow_symbol} {abs(main['net_flow']):.2f}亿元\n"

        return text


if __name__ == '__main__':
    # 测试
    fetcher = StockDataFetcher()

    print("测试指数数据:")
    index_data = fetcher.get_index_realtime()
    print(fetcher.format_index_data(index_data))

    print("\n测试市场概览:")
    market_data = fetcher.get_market_overview()
    print(fetcher.format_market_overview(market_data))

    print("\n测试热门板块:")
    sector_data = fetcher.get_hot_sectors()
    print(fetcher.format_hot_sectors(sector_data))

    print("\n测试资金流向:")
    flow_data = fetcher.get_capital_flow()
    print(fetcher.format_capital_flow(flow_data))
