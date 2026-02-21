"""
量化交易系统 - 工具模块
提供 logger、file_manager、data_processor 三个核心工具
"""

import os
import logging
import json
import pandas as pd
import numpy as np
from datetime import datetime

# ==================== 日志工具 ====================
_log_fmt = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
logging.basicConfig(level=logging.INFO, format=_log_fmt,
                    datefmt='%Y-%m-%d %H:%M:%S')
logger = logging.getLogger('QuantTrading')


# ==================== 文件管理器 ====================
class FileManager:
    """文件管理工具类"""

    def __init__(self):
        from config import Config
        self.data_dir = Config.DATA_DIR
        self.reports_dir = Config.REPORTS_DIR

    def save_data(self, data, filename, format='csv'):
        """保存数据到文件"""
        if format == 'csv' and isinstance(data, pd.DataFrame):
            path = os.path.join(self.data_dir, filename)
            data.to_csv(path, encoding='utf-8-sig')
            logger.info(f"数据已保存: {path}")
        elif format == 'excel':
            path = os.path.join(self.reports_dir, filename)
            if isinstance(data, dict):
                with pd.ExcelWriter(path, engine='openpyxl') as w:
                    for sheet, content in data.items():
                        if isinstance(content, pd.DataFrame):
                            content.to_excel(w, sheet_name=sheet[:31])
                        elif isinstance(content, dict):
                            pd.DataFrame([content]).to_excel(w, sheet_name=sheet[:31])
            elif isinstance(data, pd.DataFrame):
                data.to_excel(path)
            logger.info(f"报告已保存: {path}")

    def load_data(self, filename, format='csv'):
        """从文件加载数据"""
        path = os.path.join(self.data_dir, filename)
        if not os.path.exists(path):
            return None
        try:
            if format == 'csv':
                df = pd.read_csv(path, index_col=0, parse_dates=True)
                return df
        except Exception as e:
            logger.error(f"加载数据失败: {e}")
            return None


# ==================== 数据处理器 ====================
class DataProcessor:
    """数据处理工具类"""

    @staticmethod
    def calculate_technical_indicators(data: pd.DataFrame, params: dict) -> pd.DataFrame:
        """计算技术指标"""
        df = data.copy()
        fast = params.get('fast_period', 10)
        slow = params.get('slow_period', 15)

        # 均线
        df['ma_fast'] = df['close'].rolling(window=fast).mean()
        df['ma_slow'] = df['close'].rolling(window=slow).mean()
        df[f'ma_{fast}'] = df['ma_fast']
        df[f'ma_{slow}'] = df['ma_slow']
        df['ma_short'] = df['ma_fast']
        df['ma_long'] = df['ma_slow']

        # 成交量均线
        if 'volume' in df.columns:
            df['volume_ma'] = df['volume'].rolling(window=5).mean()
            df['volume_5'] = df['volume_ma']

        # RSI
        delta = df['close'].diff()
        gain = delta.where(delta > 0, 0).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs = gain / loss.replace(0, np.nan)
        df['rsi'] = 100 - (100 / (1 + rs))

        # MACD
        ema12 = df['close'].ewm(span=12).mean()
        ema26 = df['close'].ewm(span=26).mean()
        df['macd'] = ema12 - ema26
        df['macd_signal'] = df['macd'].ewm(span=9).mean()
        df['macd_hist'] = df['macd'] - df['macd_signal']

        df.dropna(inplace=True)
        return df


# ==================== 单例实例 ====================
file_manager = FileManager()
data_processor = DataProcessor()
