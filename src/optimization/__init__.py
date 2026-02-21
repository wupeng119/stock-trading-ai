"""
优化模块初始化
"""

from .inference import (
    PredictionCache,
    BatchPredictor,
    OptimizedPredictor,
    optimize_model
)

__all__ = [
    'PredictionCache',
    'BatchPredictor',
    'OptimizedPredictor',
    'optimize_model'
]
