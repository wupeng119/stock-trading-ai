"""
数据清洗模块 - 独立运行，保存清洗后数据
数据源：D:\BaiduNetdiskDownload\金融数据

清洗规则：
1. 退市/将退市股票（ST、*ST、退市整理期）
2. 上市时间不足（交易天数<250天）
3. 违规股票（证监会处罚、交易所谴责）
4. 异常股票（价格异常、成交量异常、财务异常）
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
import logging
import json
import time
import os
import glob

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class StockDataCleaner:
    """股票数据清洗器 - 基于本地金融数据"""

    # 数据源路径
    DATA_ROOT = r'D:\BaiduNetdiskDownload\金融数据'
    TRADE_DATA_DIR = os.path.join(DATA_ROOT, 'A股全股票交易数据（已解压）')
    INDEX_DATA_DIR = os.path.join(DATA_ROOT, 'A股指数')
    INDICATOR_DIR = os.path.join(DATA_ROOT, '股票指标')

    def __init__(self, output_dir: str = None):
        """
        初始化清洗器

        参数:
            output_dir: 清洗后数据保存目录
        """
        self.output_dir = Path(output_dir or 'data/cleaned')
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # 清洗统计
        self.stats = {
            'total_stocks': 0,
            'total_records': 0,
            'st_removed': 0,
            'insufficient_days_removed': 0,
            'violation_removed': 0,
            'abnormal_removed': 0,
            'passed_stocks': 0,
            'passed_records': 0
        }

        # 清洗记录
        self.clean_log = []

        # 违规股票列表（可从Tushare更新或手动维护）
        self.violation_stocks = self._load_violation_list()

        logger.info(f"数据清洗器初始化完成")
        logger.info(f"数据源: {self.DATA_ROOT}")
        logger.info(f"输出目录: {self.output_dir}")

    def _load_violation_list(self) -> set:
        """加载违规股票列表"""
        violation_file = self.output_dir / 'violation_stocks.json'
        if violation_file.exists():
            try:
                with open(violation_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    logger.info(f"加载违规股票列表: {len(data)} 只")
                    return set(data)
            except:
                pass
        return set()

    def update_violation_list_from_tushare(self):
        """从Tushare更新违规股票列表"""
        try:
            from tushare_data import TushareDataFetcher
            fetcher = TushareDataFetcher()
            if not fetcher.pro:
                logger.warning("Tushare未初始化，跳过违规列表更新")
                return

            violation_codes = set()

            # 获取近2年处罚记录
            end_date = datetime.now().strftime('%Y%m%d')
            start_date = (datetime.now() - timedelta(days=730)).strftime('%Y%m%d')

            # 尝试获取违规数据（需要较高积分）
            try:
                # 获取ST股票
                st_df = fetcher.pro.stock_basic(
                    exchange='',
                    list_status='L',
                    fields='ts_code,name'
                )
                if st_df is not None:
                    st_stocks = st_df[st_df['name'].str.contains('ST|退', na=False)]['ts_code'].tolist()
                    violation_codes.update(st_stocks)
                    logger.info(f"获取ST/退市股票: {len(st_stocks)} 只")
            except Exception as e:
                logger.warning(f"获取ST股票失败: {e}")

            # 保存违规列表
            if violation_codes:
                self.violation_stocks = violation_codes
                violation_file = self.output_dir / 'violation_stocks.json'
                with open(violation_file, 'w', encoding='utf-8') as f:
                    json.dump(list(violation_codes), f, ensure_ascii=False, indent=2)
                logger.info(f"违规股票列表已更新: {len(violation_codes)} 只")

        except ImportError:
            logger.warning("Tushare模块未安装，跳过违规列表更新")
        except Exception as e:
            logger.error(f"更新违规列表失败: {e}")

    def load_trade_data(self, years: list = None) -> pd.DataFrame:
        """
        加载交易数据

        参数:
            years: 要加载的年份列表，默认加载全部
        """
        logger.info("加载交易数据...")

        all_data = []

        # 获取所有CSV文件
        csv_files = glob.glob(os.path.join(self.TRADE_DATA_DIR, '*.csv'))

        if not csv_files:
            logger.error(f"未找到交易数据文件: {self.TRADE_DATA_DIR}")
            return pd.DataFrame()

        for csv_file in csv_files:
            filename = os.path.basename(csv_file)

            # 提取年份
            try:
                year = int(filename.split('-')[-1].replace('.csv', ''))
                if years and year not in years:
                    continue
            except:
                pass

            logger.info(f"加载: {filename}")

            try:
                df = pd.read_csv(csv_file, encoding='utf-8-sig')
                df['source_file'] = filename
                all_data.append(df)
            except Exception as e:
                logger.error(f"加载失败 {filename}: {e}")

        if not all_data:
            logger.error("未加载到任何数据")
            return pd.DataFrame()

        # 合并数据
        data = pd.concat(all_data, ignore_index=True)
        logger.info(f"加载完成: {len(data)} 条记录, {data['股票代码'].nunique()} 只股票")

        self.stats['total_records'] = len(data)
        self.stats['total_stocks'] = data['股票代码'].nunique()

        return data

    def clean_st_stocks(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        清洗ST/退市股票

        规则:
        - 股票名称包含 ST、*ST、退
        """
        logger.info("清洗ST/退市股票...")

        # ST/退市标记
        st_pattern = r'ST|st|\*ST|退'

        # 找出ST股票
        st_mask = data['股票名称'].str.contains(st_pattern, na=False, regex=True)
        st_stocks = data[st_mask]['股票代码'].unique()

        # 记录被清洗的股票
        for code in st_stocks:
            name = data[data['股票代码'] == code]['股票名称'].iloc[0]
            self.clean_log.append({
                'stock_code': code,
                'stock_name': name,
                'reason': 'ST/退市股票',
                'category': 'st_delisted'
            })

        self.stats['st_removed'] = len(st_stocks)

        # 过滤掉ST股票
        clean_data = data[~st_mask].copy()

        logger.info(f"清洗ST/退市股票: {len(st_stocks)} 只")
        logger.info(f"剩余: {clean_data['股票代码'].nunique()} 只股票, {len(clean_data)} 条记录")

        return clean_data

    def clean_insufficient_days(self, data: pd.DataFrame, min_days: int = 250) -> pd.DataFrame:
        """
        清洗交易天数不足的股票

        参数:
            min_days: 最少交易天数（默认250天=1年）
        """
        logger.info(f"清洗交易天数不足的股票（最少{min_days}天）...")

        # 统计每只股票的交易天数
        trade_days = data.groupby('股票代码').size()

        # 找出交易天数不足的股票
        insufficient_stocks = trade_days[trade_days < min_days].index.tolist()

        # 记录被清洗的股票
        for code in insufficient_stocks:
            days = trade_days[code]
            stock_data = data[data['股票代码'] == code]
            name = stock_data['股票名称'].iloc[0] if len(stock_data) > 0 else 'Unknown'
            self.clean_log.append({
                'stock_code': code,
                'stock_name': name,
                'reason': f'交易天数不足: {days}天 < {min_days}天',
                'category': 'insufficient_days'
            })

        self.stats['insufficient_days_removed'] = len(insufficient_stocks)

        # 过滤
        clean_data = data[~data['股票代码'].isin(insufficient_stocks)].copy()

        logger.info(f"清洗交易天数不足: {len(insufficient_stocks)} 只")
        logger.info(f"剩余: {clean_data['股票代码'].nunique()} 只股票, {len(clean_data)} 条记录")

        return clean_data

    def clean_violation_stocks(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        清洗违规股票

        规则:
        - 在违规列表中的股票
        - 可通过update_violation_list_from_tushare()更新列表
        """
        logger.info("清洗违规股票...")

        if not self.violation_stocks:
            logger.info("违规股票列表为空，跳过此步骤")
            return data

        # 转换股票代码格式进行匹配
        # 本地数据格式: sh600000, sz000001, bj920000
        # Tushare格式: 600000.SH, 000001.SZ

        violation_codes_local = set()
        for code in self.violation_stocks:
            if '.' in code:
                # Tushare格式转本地格式
                symbol, market = code.split('.')
                local_code = f"{market.lower()}{symbol}"
                violation_codes_local.add(local_code)
            else:
                violation_codes_local.add(code)

        # 找出违规股票
        violation_mask = data['股票代码'].isin(violation_codes_local)
        violation_in_data = data[violation_mask]['股票代码'].unique()

        # 记录
        for code in violation_in_data:
            stock_data = data[data['股票代码'] == code]
            name = stock_data['股票名称'].iloc[0] if len(stock_data) > 0 else 'Unknown'
            self.clean_log.append({
                'stock_code': code,
                'stock_name': name,
                'reason': '存在违规记录',
                'category': 'violation'
            })

        self.stats['violation_removed'] = len(violation_in_data)

        # 过滤
        clean_data = data[~violation_mask].copy()

        logger.info(f"清洗违规股票: {len(violation_in_data)} 只")
        logger.info(f"剩余: {clean_data['股票代码'].nunique()} 只股票, {len(clean_data)} 条记录")

        return clean_data

    def clean_abnormal_stocks(self, data: pd.DataFrame,
                               max_price_change: float = 50.0,
                               max_volume_ratio: float = 20.0,
                               min_price: float = 1.0) -> pd.DataFrame:
        """
        清洗异常股票

        参数:
            max_price_change: 最大单日涨跌幅（%），超过视为异常
            max_volume_ratio: 最大成交量倍数（相对均值），超过视为异常
            min_price: 最低股价，低于视为异常（可能面临退市）
        """
        logger.info("清洗异常股票...")

        abnormal_stocks = set()
        abnormal_reasons = {}

        # 按股票分组检查
        for code, group in data.groupby('股票代码'):
            reasons = []

            # 1. 检查价格异常涨跌
            if '涨幅(%)' in group.columns:
                max_change = group['涨幅(%)'].abs().max()
                if max_change > max_price_change:
                    reasons.append(f'单日涨跌幅异常: {max_change:.1f}%')

            # 2. 检查成交量异常
            if '成交量(手)' in group.columns:
                vol = group['成交量(手)']
                vol_mean = vol.mean()
                if vol_mean > 0:
                    vol_max_ratio = vol.max() / vol_mean
                    if vol_max_ratio > max_volume_ratio:
                        reasons.append(f'成交量异常: 最大值是均值的{vol_max_ratio:.1f}倍')

            # 3. 检查股价过低
            if '收盘价' in group.columns:
                min_close = group['收盘价'].min()
                if min_close < min_price:
                    reasons.append(f'股价过低: 最低{min_close:.2f}元')

            # 4. 检查振幅异常
            if '振幅%' in group.columns:
                max_amplitude = group['振幅%'].max()
                if max_amplitude > max_price_change * 2:
                    reasons.append(f'振幅异常: {max_amplitude:.1f}%')

            # 5. 检查连续涨停/跌停（可能存在操纵）
            if '涨幅(%)' in group.columns:
                changes = group['涨幅(%)'].values
                # 连续5天涨停或跌停
                consecutive_limit = 0
                for change in changes:
                    if abs(change) >= 9.5:  # 接近涨跌停
                        consecutive_limit += 1
                        if consecutive_limit >= 5:
                            reasons.append(f'连续涨跌停: {consecutive_limit}天')
                            break
                    else:
                        consecutive_limit = 0

            if reasons:
                abnormal_stocks.add(code)
                abnormal_reasons[code] = reasons

        # 记录
        for code in abnormal_stocks:
            stock_data = data[data['股票代码'] == code]
            name = stock_data['股票名称'].iloc[0] if len(stock_data) > 0 else 'Unknown'
            self.clean_log.append({
                'stock_code': code,
                'stock_name': name,
                'reason': '; '.join(abnormal_reasons[code]),
                'category': 'abnormal'
            })

        self.stats['abnormal_removed'] = len(abnormal_stocks)

        # 过滤
        clean_data = data[~data['股票代码'].isin(abnormal_stocks)].copy()

        logger.info(f"清洗异常股票: {len(abnormal_stocks)} 只")
        logger.info(f"剩余: {clean_data['股票代码'].nunique()} 只股票, {len(clean_data)} 条记录")

        return clean_data

    def clean(self, years: list = None,
              min_trading_days: int = 250,
              check_violations: bool = True,
              check_abnormal: bool = True,
              max_price_change: float = 50.0,
              max_volume_ratio: float = 20.0,
              min_price: float = 1.0) -> pd.DataFrame:
        """
        执行完整清洗流程

        参数:
            years: 要处理的年份列表
            min_trading_days: 最少交易天数
            check_violations: 是否检查违规
            check_abnormal: 是否检查异常
            max_price_change: 最大单日涨跌幅
            max_volume_ratio: 最大成交量倍数
            min_price: 最低股价
        """
        logger.info("=" * 60)
        logger.info("开始数据清洗流程")
        logger.info("=" * 60)

        # 重置统计
        self.stats = {k: 0 for k in self.stats}
        self.clean_log = []

        # 1. 加载数据
        data = self.load_trade_data(years)
        if data.empty:
            return pd.DataFrame()

        self.stats['total_stocks'] = data['股票代码'].nunique()
        self.stats['total_records'] = len(data)

        # 2. 清洗ST/退市股票
        data = self.clean_st_stocks(data)

        # 3. 清洗交易天数不足的股票
        data = self.clean_insufficient_days(data, min_trading_days)

        # 4. 清洗违规股票
        if check_violations:
            data = self.clean_violation_stocks(data)

        # 5. 清洗异常股票
        if check_abnormal:
            data = self.clean_abnormal_stocks(
                data,
                max_price_change=max_price_change,
                max_volume_ratio=max_volume_ratio,
                min_price=min_price
            )

        # 更新统计
        self.stats['passed_stocks'] = data['股票代码'].nunique()
        self.stats['passed_records'] = len(data)

        logger.info("=" * 60)
        logger.info("清洗完成!")
        logger.info(f"原始: {self.stats['total_stocks']} 只股票, {self.stats['total_records']} 条记录")
        logger.info(f"通过: {self.stats['passed_stocks']} 只股票, {self.stats['passed_records']} 条记录")
        logger.info("=" * 60)

        return data

    def save(self, data: pd.DataFrame, filename: str = 'cleaned_stocks'):
        """
        保存清洗后的数据

        参数:
            data: 清洗后的数据
            filename: 文件名（不含扩展名）
        """
        if data.empty:
            logger.warning("数据为空，跳过保存")
            return

        # 保存Parquet格式（高效）
        parquet_file = self.output_dir / f'{filename}.parquet'
        data.to_parquet(parquet_file, index=False)
        logger.info(f"保存Parquet: {parquet_file}")

        # 保存CSV格式（便于查看）
        csv_file = self.output_dir / f'{filename}.csv'
        data.to_csv(csv_file, index=False, encoding='utf-8-sig')
        logger.info(f"保存CSV: {csv_file}")

        # 保存股票列表
        stock_list = data[['股票代码', '股票名称']].drop_duplicates()
        stock_list_file = self.output_dir / 'clean_stock_list.csv'
        stock_list.to_csv(stock_list_file, index=False, encoding='utf-8-sig')
        logger.info(f"保存股票列表: {stock_list_file} ({len(stock_list)} 只)")

        # 保存清洗日志
        log_file = self.output_dir / 'clean_log.json'
        with open(log_file, 'w', encoding='utf-8') as f:
            json.dump(self.clean_log, f, ensure_ascii=False, indent=2)
        logger.info(f"保存清洗日志: {log_file}")

        # 保存清洗报告
        self._save_report()

    def _save_report(self):
        """保存清洗报告"""
        report_file = self.output_dir / 'clean_report.txt'

        # 按类别统计
        category_stats = {}
        for log in self.clean_log:
            cat = log['category']
            category_stats[cat] = category_stats.get(cat, 0) + 1

        report = f"""
{'=' * 60}
股票数据清洗报告
生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
{'=' * 60}

数据源: {self.DATA_ROOT}

【清洗统计】
原始股票数: {self.stats['total_stocks']}
原始记录数: {self.stats['total_records']}

清洗明细:
  - ST/退市股票: {self.stats['st_removed']} 只
  - 交易天数不足: {self.stats['insufficient_days_removed']} 只
  - 违规股票: {self.stats['violation_removed']} 只
  - 异常股票: {self.stats['abnormal_removed']} 只

通过清洗:
  - 股票数: {self.stats['passed_stocks']}
  - 记录数: {self.stats['passed_records']}
  - 通过率: {self.stats['passed_stocks']/max(self.stats['total_stocks'],1)*100:.1f}%

{'=' * 60}
【被清洗股票明细】
{'=' * 60}
"""
        # 按类别列出被清洗的股票
        categories = {
            'st_delisted': 'ST/退市股票',
            'insufficient_days': '交易天数不足',
            'violation': '违规股票',
            'abnormal': '异常股票'
        }

        for cat_key, cat_name in categories.items():
            cat_logs = [log for log in self.clean_log if log['category'] == cat_key]
            if cat_logs:
                report += f"\n【{cat_name}】({len(cat_logs)} 只)\n"
                report += "-" * 40 + "\n"
                for log in cat_logs[:50]:  # 最多显示50只
                    report += f"  {log['stock_code']} {log['stock_name']}: {log['reason']}\n"
                if len(cat_logs) > 50:
                    report += f"  ... 还有 {len(cat_logs) - 50} 只\n"

        report += f"\n{'=' * 60}\n"

        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report)

        logger.info(f"保存清洗报告: {report_file}")

        # 打印报告摘要
        print(report)

    def load_cleaned(self, filename: str = 'cleaned_stocks') -> pd.DataFrame:
        """加载已清洗的数据"""
        parquet_file = self.output_dir / f'{filename}.parquet'
        if parquet_file.exists():
            return pd.read_parquet(parquet_file)

        csv_file = self.output_dir / f'{filename}.csv'
        if csv_file.exists():
            return pd.read_csv(csv_file, encoding='utf-8-sig')

        logger.warning("未找到已清洗的数据文件")
        return pd.DataFrame()

    def get_clean_stock_list(self) -> list:
        """获取清洗后的股票代码列表"""
        list_file = self.output_dir / 'clean_stock_list.csv'
        if list_file.exists():
            df = pd.read_csv(list_file, encoding='utf-8-sig')
            return df['股票代码'].tolist()
        return []


def main():
    """主函数 - 独立运行清洗流程"""
    print("\n" + "=" * 60)
    print("📊 股票数据清洗模块")
    print("=" * 60)

    # 创建清洗器
    cleaner = StockDataCleaner()

    # 可选：从Tushare更新违规列表
    print("\n是否从Tushare更新违规股票列表？(需要配置Tushare Token)")
    print("输入 y 更新，其他跳过: ", end='')
    try:
        choice = input().strip().lower()
        if choice == 'y':
            cleaner.update_violation_list_from_tushare()
    except:
        pass

    # 执行清洗
    print("\n开始清洗...")
    cleaned_data = cleaner.clean(
        years=None,                # 处理所有年份
        min_trading_days=250,      # 最少交易250天
        check_violations=True,     # 检查违规
        check_abnormal=True,       # 检查异常
        max_price_change=50.0,     # 单日涨跌幅上限50%
        max_volume_ratio=20.0,     # 成交量异常倍数
        min_price=1.0              # 最低股价1元
    )

    if not cleaned_data.empty:
        # 保存结果
        cleaner.save(cleaned_data)

        print("\n" + "=" * 60)
        print("✅ 清洗完成!")
        print(f"通过清洗的股票: {cleaner.stats['passed_stocks']} 只")
        print(f"数据保存目录: {cleaner.output_dir}")
        print("=" * 60)
    else:
        print("\n❌ 清洗失败，无有效数据")


if __name__ == '__main__':
    main()
