"""
量化交易系统 - 智能选股引擎 V2
改进功能：
1. 详细的日志输出，方便定位问题
2. 支持断点续跑，避免重复失败
3. 数据缓存机制
4. 进度条显示
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging
import json
import os
from pathlib import Path
import time

import config

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/stock_selector_v2.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class StockSelectorV2:
    """智能选股引擎 V2 - 支持断点续跑"""

    def __init__(self, cache_dir='data/cache'):
        """
        初始化选股引擎

        参数:
            cache_dir: 缓存目录
        """
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

        self.progress_file = self.cache_dir / 'selection_progress.json'
        self.results_file = self.cache_dir / 'selection_results.json'

        # 使用Tushare数据源
        try:
            from tushare_data import TushareDataFetcher
            self.data_fetcher = TushareDataFetcher()
            logger.info("✓ 使用 Tushare 数据源")
        except Exception as e:
            logger.error(f"✗ Tushare 初始化失败: {e}")
            self.data_fetcher = None

        logger.info("=" * 60)
        logger.info("智能选股引擎 V2 初始化完成")
        logger.info("=" * 60)

    def load_progress(self):
        """加载进度"""
        if self.progress_file.exists():
            try:
                with open(self.progress_file, 'r', encoding='utf-8') as f:
                    progress = json.load(f)
                logger.info(f"✓ 加载进度: 已处理 {len(progress.get('processed', []))} 只股票")
                return progress
            except Exception as e:
                logger.warning(f"加载进度失败: {e}")
        return {'processed': [], 'failed': [], 'succeeded': []}

    def save_progress(self, progress):
        """保存进度"""
        try:
            with open(self.progress_file, 'w', encoding='utf-8') as f:
                json.dump(progress, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"保存进度失败: {e}")

    def load_cached_results(self):
        """加载缓存的结果"""
        if self.results_file.exists():
            try:
                with open(self.results_file, 'r', encoding='utf-8') as f:
                    results = json.load(f)
                logger.info(f"✓ 加载缓存结果: {len(results)} 只股票")
                return results
            except Exception as e:
                logger.warning(f"加载缓存结果失败: {e}")
        return []

    def save_results(self, results):
        """保存结果"""
        try:
            with open(self.results_file, 'w', encoding='utf-8') as f:
                json.dump(results, f, ensure_ascii=False, indent=2)
            logger.info(f"✓ 保存结果: {len(results)} 只股票")
        except Exception as e:
            logger.error(f"保存结果失败: {e}")

    def get_stock_pool(self, pool_size=50):
        """
        获取股票池

        参数:
            pool_size: 股票池大小

        返回:
            list: 股票代码列表
        """
        logger.info("-" * 60)
        logger.info(f"获取股票池 (目标: {pool_size}只)")

        try:
            if self.data_fetcher:
                # 获取沪深300成分股
                stock_list = self.data_fetcher.get_stock_pool(pool_type='hs300')
                # 限制数量
                stock_list = stock_list[:pool_size]
                logger.info(f"✓ 获取股票池成功: {len(stock_list)} 只")
                return stock_list
            else:
                logger.error("✗ 数据获取器未初始化")
                return []
        except Exception as e:
            logger.error(f"✗ 获取股票池失败: {e}")
            import traceback
            traceback.print_exc()
            return []

    def analyze_stock(self, ts_code, stock_name=''):
        """
        分析单只股票

        参数:
            ts_code: 股票代码
            stock_name: 股票名称

        返回:
            dict: 分析结果
        """
        logger.info(f"  [{ts_code}] {stock_name} - 开始分析...")

        try:
            # 获取数据
            df = self.data_fetcher.fetch_stock_data(ts_code, days=60)

            if df is None or len(df) < 20:
                logger.warning(f"  [{ts_code}] ✗ 数据不足 (仅{len(df) if df is not None else 0}条)")
                return None

            # 计算指标
            indicators = self._calculate_indicators(df)

            # 计算得分
            score = self._calculate_score(indicators)

            # 获取最新价格
            latest = df.iloc[-1]

            result = {
                'code': ts_code,
                'name': stock_name,
                'close': float(latest['close']),
                'change_pct': float(latest.get('pct_chg', 0)),
                'total_score': score,
                'indicators': indicators,
                'signals': self._get_signals(indicators),
                'date': datetime.now().strftime('%Y-%m-%d')
            }

            logger.info(f"  [{ts_code}] ✓ 分析完成 - 得分: {score}分")
            return result

        except Exception as e:
            logger.error(f"  [{ts_code}] ✗ 分析失败: {e}")
            return None

    def _calculate_indicators(self, df):
        """计算技术指标"""
        indicators = {}

        try:
            # 均线
            df['ma5'] = df['close'].rolling(window=5).mean()
            df['ma10'] = df['close'].rolling(window=10).mean()
            df['ma20'] = df['close'].rolling(window=20).mean()

            # MACD
            ema12 = df['close'].ewm(span=12, adjust=False).mean()
            ema26 = df['close'].ewm(span=26, adjust=False).mean()
            df['macd'] = ema12 - ema26
            df['signal'] = df['macd'].ewm(span=9, adjust=False).mean()

            # RSI
            delta = df['close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / loss
            df['rsi'] = 100 - (100 / (1 + rs))

            # 布林带
            df['bb_middle'] = df['close'].rolling(window=20).mean()
            std = df['close'].rolling(window=20).std()
            df['bb_upper'] = df['bb_middle'] + 2 * std
            df['bb_lower'] = df['bb_middle'] - 2 * std

            latest = df.iloc[-1]
            prev = df.iloc[-2]

            # 技术指标
            indicators['ma5'] = float(latest['ma5'])
            indicators['ma10'] = float(latest['ma10'])
            indicators['ma20'] = float(latest['ma20'])
            indicators['macd'] = float(latest['macd'])
            indicators['signal'] = float(latest['signal'])
            indicators['rsi'] = float(latest['rsi'])

            # 信号
            indicators['ma_golden_cross'] = bool(latest['ma5'] > latest['ma10'] > latest['ma20'])
            indicators['macd_golden_cross'] = bool(latest['macd'] > latest['signal'] and prev['macd'] <= prev['signal'])
            indicators['rsi_oversold'] = bool(latest['rsi'] < 30)
            indicators['boll_lower_touch'] = bool(latest['close'] < latest['bb_lower'] * 1.02)

            # 成交量
            if 'vol' in df.columns:
                df['vol_ma5'] = df['vol'].rolling(window=5).mean()
                indicators['volume_ratio'] = float(latest['vol'] / latest['vol_ma5']) if latest['vol_ma5'] > 0 else 0
            else:
                # Tushare可能使用不同的列名
                indicators['volume_ratio'] = 1.0

            return indicators

        except Exception as e:
            logger.error(f"计算指标失败: {e}")
            return {}

    def _calculate_score(self, indicators):
        """计算综合得分"""
        score = 0

        # 技术指标得分 (最高70分)
        if indicators.get('ma_golden_cross'):
            score += 20
        if indicators.get('macd_golden_cross'):
            score += 20
        if indicators.get('rsi_oversold'):
            score += 15
        if indicators.get('boll_lower_touch'):
            score += 15

        # 量价配合 (最高30分)
        volume_ratio = indicators.get('volume_ratio', 0)
        if volume_ratio > 1.5:
            score += 20
        elif volume_ratio > 1.2:
            score += 10

        return score

    def _get_signals(self, indicators):
        """获取买入信号列表"""
        signals = []

        if indicators.get('ma_golden_cross'):
            signals.append('均线金叉')
        if indicators.get('macd_golden_cross'):
            signals.append('MACD金叉')
        if indicators.get('rsi_oversold'):
            signals.append('RSI超卖')
        if indicators.get('boll_lower_touch'):
            signals.append('触及布林下轨')
        if indicators.get('volume_ratio', 0) > 1.5:
            signals.append('放量')

        return signals

    def select_stocks(self, pool_size=50, min_score=30, resume=True):
        """
        执行选股

        参数:
            pool_size: 股票池大小
            min_score: 最低得分
            resume: 是否从断点继续

        返回:
            list: 符合条件的股票列表
        """
        logger.info("=" * 60)
        logger.info("开始选股分析")
        logger.info(f"参数: 股票池={pool_size}, 最低得分={min_score}, 断点续跑={resume}")
        logger.info("=" * 60)

        # 加载进度
        progress = self.load_progress() if resume else {'processed': [], 'failed': [], 'succeeded': []}
        results = self.load_cached_results() if resume else []

        # 获取股票池（返回股票代码列表）
        stock_list = self.get_stock_pool(pool_size=pool_size)

        if not stock_list:
            logger.error("✗ 股票池为空，无法继续")
            return []

        # 过滤已处理的股票
        processed_codes = set(progress['processed'])
        remaining_stocks = [code for code in stock_list if code not in processed_codes]

        logger.info("-" * 60)
        logger.info(f"总股票数: {len(stock_list)}")
        logger.info(f"已处理: {len(processed_codes)}")
        logger.info(f"待处理: {len(remaining_stocks)}")
        logger.info("-" * 60)

        # 分析股票
        for i, ts_code in enumerate(remaining_stocks, 1):
            # 从代码中提取简单名称（实际应该从API获取）
            name = ts_code.split('.')[0]

            logger.info(f"\n[{i}/{len(remaining_stocks)}] 处理: {ts_code}")

            # 分析
            result = self.analyze_stock(ts_code, name)

            # 更新进度
            progress['processed'].append(ts_code)

            if result:
                progress['succeeded'].append(ts_code)
                if result['total_score'] >= min_score:
                    results.append(result)
                    logger.info(f"  ✓ 符合条件 (得分: {result['total_score']})")
            else:
                progress['failed'].append(ts_code)

            # 每处理5只股票保存一次进度
            if i % 5 == 0:
                self.save_progress(progress)
                self.save_results(results)
                logger.info(f"  >> 进度已保存 ({i}/{len(remaining_stocks)})")

            # 添加延迟，避免API限流
            time.sleep(0.5)

        # 最终保存
        self.save_progress(progress)
        self.save_results(results)

        # 统计
        logger.info("=" * 60)
        logger.info("选股完成")
        logger.info(f"总处理: {len(progress['processed'])} 只")
        logger.info(f"成功: {len(progress['succeeded'])} 只")
        logger.info(f"失败: {len(progress['failed'])} 只")
        logger.info(f"符合条件: {len(results)} 只")
        logger.info("=" * 60)

        # 按得分排序
        results.sort(key=lambda x: x['total_score'], reverse=True)

        return results

    def generate_report(self, results, top_n=10):
        """
        生成选股报告

        参数:
            results: 选股结果
            top_n: 显示前N只

        返回:
            str: 报告内容
        """
        report = f"# 选股报告 - {datetime.now().strftime('%Y年%m月%d日')}\n\n"
        report += "## 概况\n\n"
        report += f"- 分析时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        report += f"- 符合条件股票数: {len(results)} 只\n"
        report += f"- 推荐股票数: {min(top_n, len(results))} 只\n\n"

        report += "## Top 推荐\n\n"

        for i, stock in enumerate(results[:top_n], 1):
            report += f"### {i}. {stock['name']} ({stock['code']})\n\n"
            report += f"- **综合得分**: {stock['total_score']} 分\n"
            report += f"- **当前价格**: ¥{stock['close']:.2f}\n"
            report += f"- **涨跌幅**: {stock['change_pct']:+.2f}%\n"

            if stock['signals']:
                report += f"- **买入信号**: {', '.join(stock['signals'])}\n"

            report += f"- **技术指标**:\n"
            indicators = stock['indicators']
            report += f"  - MA5: {indicators.get('ma5', 0):.2f}\n"
            report += f"  - RSI: {indicators.get('rsi', 0):.2f}\n"
            report += f"  - 量比: {indicators.get('volume_ratio', 0):.2f}\n"
            report += "\n"

        return report


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description='智能选股 V2')
    parser.add_argument('--pool-size', type=int, default=50, help='股票池大小')
    parser.add_argument('--min-score', type=int, default=30, help='最低得分')
    parser.add_argument('--no-resume', action='store_true', help='不使用断点续跑')
    parser.add_argument('--clear-cache', action='store_true', help='清除缓存')

    args = parser.parse_args()

    # 创建选股器
    selector = StockSelectorV2()

    # 清除缓存
    if args.clear_cache:
        logger.info("清除缓存...")
        if selector.progress_file.exists():
            selector.progress_file.unlink()
        if selector.results_file.exists():
            selector.results_file.unlink()

    # 执行选股
    results = selector.select_stocks(
        pool_size=args.pool_size,
        min_score=args.min_score,
        resume=not args.no_resume
    )

    # 生成报告
    if results:
        report = selector.generate_report(results, top_n=10)

        # 保存报告
        report_file = f"reports/stock_selection_v2_{datetime.now().strftime('%Y%m%d')}.md"
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report)

        logger.info(f"\n✓ 报告已保存: {report_file}")

        # 显示Top 3
        logger.info("\n" + "=" * 60)
        logger.info("Top 3 推荐:")
        logger.info("=" * 60)
        for i, stock in enumerate(results[:3], 1):
            logger.info(f"{i}. {stock['name']} ({stock['code']}) - {stock['total_score']}分")
            logger.info(f"   价格: ¥{stock['close']:.2f} ({stock['change_pct']:+.2f}%)")
            if stock['signals']:
                logger.info(f"   信号: {', '.join(stock['signals'])}")
            logger.info("")
    else:
        logger.warning("未找到符合条件的股票")


if __name__ == '__main__':
    main()
