"""
券商接口层
提供统一的券商API抽象，支持多种券商接入
"""

from .base_broker import BrokerInterface, BrokerType, ConnectionStatus
from .easytrader_broker import EasyTraderBroker

__all__ = [
    'BrokerInterface',
    'BrokerType',
    'ConnectionStatus',
    'EasyTraderBroker',
]

# QMT broker conditionally imported
try:
    from .qmt_broker import QMTBroker
    __all__.append('QMTBroker')
except ImportError:
    pass
