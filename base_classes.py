"""
统一基类模块
提供策略、模型、数据加载器的基类接口
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
import pandas as pd
import numpy as np
import logging
from pathlib import Path
from datetime import datetime

logger = logging.getLogger(__name__)


class BaseStrategy(ABC):
    """策略基类"""

    def __init__(self, name: str, params: Dict = None):
        self.name = name
        self.params = params or {}
        self.signals = []
        self.positions = []

    @abstractmethod
    def generate_signal(self, data: pd.DataFrame) -> int:
        """
        生成交易信号

        返回:
            1: 买入, -1: 卖出, 0: 持有
        """
        pass

    @abstractmethod
    def calculate_position_size(self, capital: float, price: float) -> int:
        """计算仓位大小"""
        pass

    def validate_params(self) -> bool:
        """验证参数"""
        return True

    def get_params(self) -> Dict:
        """获取参数"""
        return self.params.copy()

    def set_params(self, params: Dict):
        """设置参数"""
        self.params.update(params)


class BasePredictor(ABC):
    """预测模型基类"""

    def __init__(self, name: str, model_dir: str = 'data/models'):
        self.name = name
        self.model_dir = Path(model_dir)
        self.model_dir.mkdir(parents=True, exist_ok=True)
        self.model = None
        self.scaler = None
        self.is_trained = False

    @abstractmethod
    def build_model(self, input_shape: tuple) -> Any:
        """构建模型"""
        pass

    @abstractmethod
    def train(self, X_train: np.ndarray, y_train: np.ndarray,
              X_val: np.ndarray = None, y_val: np.ndarray = None) -> Dict:
        """训练模型"""
        pass

    @abstractmethod
    def predict(self, X: np.ndarray) -> np.ndarray:
        """预测"""
        pass

    def save(self, filename: str = None):
        """保存模型"""
        pass

    def load(self, filename: str = None):
        """加载模型"""
        pass

    def evaluate(self, X_test: np.ndarray, y_test: np.ndarray) -> Dict:
        """评估模型"""
        from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score

        y_pred = self.predict(X_test)
        y_pred_binary = (y_pred > 0.5).astype(int)

        return {
            'accuracy': accuracy_score(y_test, y_pred_binary),
            'precision': precision_score(y_test, y_pred_binary, zero_division=0),
            'recall': recall_score(y_test, y_pred_binary, zero_division=0),
            'f1': f1_score(y_test, y_pred_binary, zero_division=0),
            'auc': roc_auc_score(y_test, y_pred) if len(np.unique(y_test)) > 1 else 0
        }


class BaseDataLoader(ABC):
    """数据加载器基类"""

    def __init__(self, data_source: str = 'local'):
        self.data_source = data_source
        self.cache = {}

    @abstractmethod
    def load(self, symbol: str, start_date: str = None, end_date: str = None) -> pd.DataFrame:
        """加载数据"""
        pass

    @abstractmethod
    def preprocess(self, df: pd.DataFrame) -> pd.DataFrame:
        """预处理数据"""
        pass

    def validate(self, df: pd.DataFrame) -> bool:
        """验证数据"""
        if df is None or df.empty:
            return False
        required_cols = ['开盘价', '最高价', '最低价', '收盘价', '成交量(手)']
        return all(col in df.columns for col in required_cols)

    def cache_data(self, key: str, data: pd.DataFrame):
        """缓存数据"""
        self.cache[key] = data

    def get_cached(self, key: str) -> Optional[pd.DataFrame]:
        """获取缓存"""
        return self.cache.get(key)


class BaseRiskController(ABC):
    """风控基类"""

    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.max_position = self.config.get('max_position', 0.7)
        self.max_single = self.config.get('max_single', 0.05)
        self.stop_loss = self.config.get('stop_loss', 0.05)
        self.take_profit = self.config.get('take_profit', 0.15)

    @abstractmethod
    def check_pre_trade(self, order: Dict) -> tuple:
        """
        事前风控检查

        返回:
            (通过, 原因)
        """
        pass

    @abstractmethod
    def check_position(self, position: Dict) -> Dict:
        """
        持仓风控检查

        返回:
            {'action': 'hold'/'close', 'reason': '...'}
        """
        pass

    def calculate_stop_loss(self, entry_price: float, atr: float = None) -> float:
        """计算止损价"""
        if atr:
            # 动态止损：2倍ATR
            return entry_price * (1 - min(2 * atr / entry_price, self.stop_loss))
        return entry_price * (1 - self.stop_loss)

    def calculate_take_profit(self, entry_price: float, atr: float = None) -> float:
        """计算止盈价"""
        if atr:
            # 动态止盈：4倍ATR
            return entry_price * (1 + min(4 * atr / entry_price, self.take_profit))
        return entry_price * (1 + self.take_profit)


class BaseNotifier(ABC):
    """通知基类"""

    def __init__(self, name: str, enabled: bool = True):
        self.name = name
        self.enabled = enabled

    @abstractmethod
    def send(self, title: str, content: str) -> bool:
        """发送通知"""
        pass

    def format_message(self, data: Dict) -> str:
        """格式化消息"""
        lines = []
        for key, value in data.items():
            lines.append(f"{key}: {value}")
        return "\n".join(lines)


class BaseBroker(ABC):
    """券商接口基类"""

    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.connected = False
        self.account_info = {}

    @abstractmethod
    def connect(self) -> bool:
        """连接券商"""
        pass

    @abstractmethod
    def disconnect(self):
        """断开连接"""
        pass

    @abstractmethod
    def get_balance(self) -> Dict:
        """获取账户余额"""
        pass

    @abstractmethod
    def get_positions(self) -> List[Dict]:
        """获取持仓"""
        pass

    @abstractmethod
    def place_order(self, symbol: str, side: str, quantity: int, price: float = None) -> Dict:
        """下单"""
        pass

    @abstractmethod
    def cancel_order(self, order_id: str) -> bool:
        """撤单"""
        pass

    def is_connected(self) -> bool:
        """检查连接状态"""
        return self.connected


# 工厂类
class StrategyFactory:
    """策略工厂"""

    _strategies = {}

    @classmethod
    def register(cls, name: str, strategy_class):
        """注册策略"""
        cls._strategies[name] = strategy_class

    @classmethod
    def create(cls, name: str, params: Dict = None) -> BaseStrategy:
        """创建策略"""
        if name not in cls._strategies:
            raise ValueError(f"未知策略: {name}")
        return cls._strategies[name](name, params)

    @classmethod
    def list_strategies(cls) -> List[str]:
        """列出所有策略"""
        return list(cls._strategies.keys())


class PredictorFactory:
    """预测器工厂"""

    _predictors = {}

    @classmethod
    def register(cls, name: str, predictor_class):
        """注册预测器"""
        cls._predictors[name] = predictor_class

    @classmethod
    def create(cls, name: str, **kwargs) -> BasePredictor:
        """创建预测器"""
        if name not in cls._predictors:
            raise ValueError(f"未知预测器: {name}")
        return cls._predictors[name](name, **kwargs)

    @classmethod
    def list_predictors(cls) -> List[str]:
        """列出所有预测器"""
        return list(cls._predictors.keys())


if __name__ == '__main__':
    print("基类模块加载成功")
    print(f"BaseStrategy: {BaseStrategy.__doc__}")
    print(f"BasePredictor: {BasePredictor.__doc__}")
    print(f"BaseDataLoader: {BaseDataLoader.__doc__}")
    print(f"BaseRiskController: {BaseRiskController.__doc__}")
