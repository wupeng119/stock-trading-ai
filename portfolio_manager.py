"""
股票持仓管理系统
支持添加、查询、管理股票持仓
"""

import sys
sys.path.append('C:/Users/55155/quant_trading_pdf')

import json
import pandas as pd
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
import logging

from src.realtime.stock_data_fetcher import RealTimeStockData

logger = logging.getLogger(__name__)


class PortfolioManager:
    """持仓管理器"""

    def __init__(self, portfolio_file: str = 'portfolio.json'):
        """
        初始化持仓管理器

        参数:
            portfolio_file: 持仓数据文件路径
        """
        self.portfolio_file = Path(portfolio_file)
        self.portfolio = self._load_portfolio()
        self.fetcher_akshare = RealTimeStockData(source='akshare')
        self.fetcher_yfinance = RealTimeStockData(source='yfinance')

        logger.info(f"持仓管理器初始化完成，持仓数量: {len(self.portfolio)}")

    def _load_portfolio(self) -> List[Dict]:
        """加载持仓数据"""
        if self.portfolio_file.exists():
            with open(self.portfolio_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return []

    def _save_portfolio(self):
        """保存持仓数据"""
        with open(self.portfolio_file, 'w', encoding='utf-8') as f:
            json.dump(self.portfolio, f, ensure_ascii=False, indent=2)
        logger.info("持仓数据已保存")

    def add_stock(self, symbol: str, name: str, shares: float,
                  cost_price: float, market: str = 'A股'):
        """
        添加持仓股票

        参数:
            symbol: 股票代码
            name: 股票名称
            shares: 持有股数
            cost_price: 成本价
            market: 市场类型（A股/美股/港股）
        """
        stock = {
            'symbol': symbol,
            'name': name,
            'shares': shares,
            'cost_price': cost_price,
            'market': market,
            'add_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }

        self.portfolio.append(stock)
        self._save_portfolio()

        logger.info(f"添加持仓: {name}({symbol}), {shares}股, 成本价¥{cost_price}")
        print(f"✓ 已添加: {name}({symbol})")

    def remove_stock(self, symbol: str):
        """删除持仓股票"""
        self.portfolio = [s for s in self.portfolio if s['symbol'] != symbol]
        self._save_portfolio()
        logger.info(f"删除持仓: {symbol}")
        print(f"✓ 已删除: {symbol}")

    def update_stock(self, symbol: str, shares: float = None, cost_price: float = None):
        """更新持仓信息"""
        for stock in self.portfolio:
            if stock['symbol'] == symbol:
                if shares is not None:
                    stock['shares'] = shares
                if cost_price is not None:
                    stock['cost_price'] = cost_price
                self._save_portfolio()
                logger.info(f"更新持仓: {symbol}")
                print(f"✓ 已更新: {symbol}")
                return
        print(f"✗ 未找到: {symbol}")

    def get_realtime_data(self, symbol: str, market: str) -> Optional[Dict]:
        """获取实时行情"""
        try:
            if market == 'A股':
                return self.fetcher_akshare.get_stock_realtime(symbol)
            else:
                return self.fetcher_yfinance.get_stock_realtime(symbol)
        except Exception as e:
            logger.error(f"获取行情失败 {symbol}: {e}")
            return None

    def get_portfolio_summary(self) -> Dict:
        """获取持仓汇总"""
        if not self.portfolio:
            return {
                'total_stocks': 0,
                'total_market_value': 0,
                'total_cost': 0,
                'total_profit': 0,
                'total_profit_pct': 0,
                'stocks': []
            }

        stocks_data = []
        total_market_value = 0
        total_cost = 0

        print("\n正在获取实时行情...")
        print("-" * 100)

        for stock in self.portfolio:
            symbol = stock['symbol']
            name = stock['name']
            shares = stock['shares']
            cost_price = stock['cost_price']
            market = stock['market']

            print(f"查询: {name}({symbol})...", end=' ')

            # 获取实时数据
            realtime = self.get_realtime_data(symbol, market)

            if realtime:
                current_price = realtime['close']
                change_pct = realtime.get('change_pct', 0)

                # 计算持仓数据
                cost_value = shares * cost_price
                market_value = shares * current_price
                profit = market_value - cost_value
                profit_pct = (profit / cost_value * 100) if cost_value > 0 else 0

                stock_data = {
                    'symbol': symbol,
                    'name': name,
                    'market': market,
                    'shares': shares,
                    'cost_price': cost_price,
                    'current_price': current_price,
                    'cost_value': cost_value,
                    'market_value': market_value,
                    'profit': profit,
                    'profit_pct': profit_pct,
                    'change_pct': change_pct,
                    'update_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                }

                stocks_data.append(stock_data)
                total_market_value += market_value
                total_cost += cost_value

                print(f"✓ ¥{current_price:.2f} ({change_pct:+.2f}%)")
            else:
                print("✗ 获取失败")

        total_profit = total_market_value - total_cost
        total_profit_pct = (total_profit / total_cost * 100) if total_cost > 0 else 0

        return {
            'total_stocks': len(stocks_data),
            'total_market_value': total_market_value,
            'total_cost': total_cost,
            'total_profit': total_profit,
            'total_profit_pct': total_profit_pct,
            'stocks': stocks_data,
            'update_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }

    def display_portfolio(self):
        """显示持仓信息"""
        summary = self.get_portfolio_summary()

        if summary['total_stocks'] == 0:
            print("\n暂无持仓")
            return

        print("\n" + "=" * 100)
        print("持仓汇总")
        print("=" * 100)
        print(f"持仓数量: {summary['total_stocks']}只")
        print(f"总市值:   ¥{summary['total_market_value']:,.2f}")
        print(f"总成本:   ¥{summary['total_cost']:,.2f}")
        print(f"总盈亏:   ¥{summary['total_profit']:,.2f} ({summary['total_profit_pct']:+.2f}%)")
        print("=" * 100)
        print()

        # 显示详细持仓
        print("持仓明细")
        print("-" * 100)
        print(f"{'股票代码':<10} {'股票名称':<12} {'持股数':<10} {'成本价':<10} "
              f"{'现价':<10} {'市值':<12} {'盈亏':<12} {'盈亏率':<10}")
        print("-" * 100)

        for stock in summary['stocks']:
            profit_sign = '+' if stock['profit'] >= 0 else ''
            print(f"{stock['symbol']:<10} {stock['name']:<12} {stock['shares']:<10.0f} "
                  f"¥{stock['cost_price']:<9.2f} ¥{stock['current_price']:<9.2f} "
                  f"¥{stock['market_value']:<11,.2f} {profit_sign}¥{stock['profit']:<11,.2f} "
                  f"{stock['profit_pct']:+.2f}%")

        print("-" * 100)
        print(f"更新时间: {summary['update_time']}")
        print()

    def export_to_excel(self, filename: str = 'portfolio_report.xlsx'):
        """导出持仓报告到Excel"""
        summary = self.get_portfolio_summary()

        if summary['total_stocks'] == 0:
            print("暂无持仓数据")
            return

        # 创建DataFrame
        df = pd.DataFrame(summary['stocks'])

        # 重命名列
        df = df.rename(columns={
            'symbol': '股票代码',
            'name': '股票名称',
            'market': '市场',
            'shares': '持股数',
            'cost_price': '成本价',
            'current_price': '现价',
            'cost_value': '成本',
            'market_value': '市值',
            'profit': '盈亏',
            'profit_pct': '盈亏率(%)',
            'change_pct': '涨跌幅(%)',
            'update_time': '更新时间'
        })

        # 保存到Excel
        df.to_excel(filename, index=False)
        print(f"✓ 持仓报告已导出: {filename}")


def interactive_menu():
    """交互式菜单"""
    manager = PortfolioManager()

    while True:
        print("\n" + "=" * 60)
        print("股票持仓管理系统")
        print("=" * 60)
        print("1. 查看持仓")
        print("2. 添加持仓")
        print("3. 删除持仓")
        print("4. 更新持仓")
        print("5. 导出报告")
        print("0. 退出")
        print("=" * 60)

        choice = input("\n请选择操作 (0-5): ").strip()

        if choice == '1':
            manager.display_portfolio()

        elif choice == '2':
            print("\n添加持仓")
            print("-" * 60)
            symbol = input("股票代码: ").strip()
            name = input("股票名称: ").strip()
            shares = float(input("持股数: ").strip())
            cost_price = float(input("成本价: ").strip())
            market = input("市场 (A股/美股/港股, 默认A股): ").strip() or "A股"

            manager.add_stock(symbol, name, shares, cost_price, market)

        elif choice == '3':
            print("\n删除持仓")
            print("-" * 60)
            symbol = input("股票代码: ").strip()
            manager.remove_stock(symbol)

        elif choice == '4':
            print("\n更新持仓")
            print("-" * 60)
            symbol = input("股票代码: ").strip()
            shares_input = input("新持股数 (直接回车跳过): ").strip()
            price_input = input("新成本价 (直接回车跳过): ").strip()

            shares = float(shares_input) if shares_input else None
            cost_price = float(price_input) if price_input else None

            manager.update_stock(symbol, shares, cost_price)

        elif choice == '5':
            print("\n导出报告")
            print("-" * 60)
            filename = input("文件名 (默认portfolio_report.xlsx): ").strip()
            filename = filename or "portfolio_report.xlsx"
            manager.export_to_excel(filename)

        elif choice == '0':
            print("\n再见！")
            break

        else:
            print("\n无效选择，请重试")


if __name__ == '__main__':
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )

    interactive_menu()
