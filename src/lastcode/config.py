"""
量化交易系统 - 配置模块
提供 Config 类，集中管理所有系统配置参数
"""

import os
from datetime import datetime


class Config:
    """系统配置类"""

    # ==================== 路径配置 ====================
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    DATA_DIR = os.path.join(BASE_DIR, 'data')
    LOGS_DIR = os.path.join(BASE_DIR, 'logs')
    REPORTS_DIR = os.path.join(BASE_DIR, 'results', 'reports')
    CHARTS_DIR = os.path.join(BASE_DIR, 'results', 'charts')

    # ==================== 交易标的 ====================
    SYMBOL = '510300'
    SYMBOL_NAME = '沪深300ETF'
    MARKET = 'sh'
    FULL_SYMBOL = 'sh510300'

    # ==================== 时间范围 ====================
    START_DATE = '2019-01-01'
    END_DATE = '2024-12-31'

    # ==================== 资金与费用 ====================
    INITIAL_CAPITAL = 100000.0
    COMMISSION_RATE = 0.0001
    SLIPPAGE_RATE = 0.001
    MIN_TRADE_UNIT = 100  # 每手100份

    # ==================== 策略参数 ====================
    STRATEGY_PARAMS = {
        'fast_period': 10,
        'slow_period': 15,
        'volume_ratio': 1.2,
        'stop_loss': 0.03,
        'stop_profit': 0.10,
    }

    # ==================== 风控参数 ====================
    RISK_CONTROL = {
        'max_position_per_trade': 0.05,
        'max_total_position': 0.70,
        'single_position_stop_loss': 0.10,
        'account_stop_loss': 0.15,
    }

    # ==================== 自学习配置 ====================
    AUTO_LEARN = {
        'enable': True,
        'use_genetic_algorithm': False,
    }

    # ==================== 实盘交易配置 ====================
    REAL_TRADE = {
        'enable': False,
        'broker': 'mock',
        'refresh_interval': 10,  # 分钟
    }

    # ==================== 可视化 ====================
    SHOW_CHARTS = True

    # ==================== 深度学习配置 ====================
    DEEP_LEARNING = {
        # 模型选择: 'lstm', 'transformer', 'lstm_attention', 'ensemble'
        'model_type': 'ensemble',

        # 序列参数
        'sequence_length': 30,       # 输入序列长度（交易日）
        'prediction_horizon': 1,     # 预测未来N天

        # 特征工程
        'features': [
            'returns', 'log_returns',           # 收益率
            'ma_5', 'ma_10', 'ma_20', 'ma_60',  # 均线
            'rsi_14',                            # RSI
            'macd', 'macd_signal', 'macd_hist',  # MACD
            'bb_upper', 'bb_lower', 'bb_width',  # 布林带
            'atr_14',                            # ATR
            'volume_ratio',                      # 量比
            'price_position',                    # 价格位置
        ],

        # LSTM 参数
        'lstm': {
            'hidden_size': 128,
            'num_layers': 2,
            'dropout': 0.3,
        },

        # Transformer 参数
        'transformer': {
            'd_model': 64,
            'nhead': 4,
            'num_layers': 2,
            'dim_feedforward': 256,
            'dropout': 0.1,
        },

        # 训练参数
        'training': {
            'epochs': 100,
            'batch_size': 64,
            'learning_rate': 0.001,
            'weight_decay': 1e-5,
            'early_stopping_patience': 15,
            'lr_scheduler_patience': 5,
            'lr_scheduler_factor': 0.5,
            'train_ratio': 0.7,
            'val_ratio': 0.15,
        },

        # 集成学习
        'ensemble': {
            'models': ['lstm', 'transformer', 'lstm_attention'],
            'voting': 'soft',       # 'soft' 或 'hard'
            'weights': [0.4, 0.3, 0.3],
        },

        # 持续学习
        'continuous': {
            'enable': True,
            'retrain_interval_days': 7,
            'max_iterations': 50,
            'min_accuracy_threshold': 0.52,
        },

        # 模型保存路径
        'model_save_dir': os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                        'data', 'dl_models'),
    }

    # ==================== 强化学习配置 ====================
    REINFORCEMENT_LEARNING = {
        'enable': True,
        'agent_type': 'dqn',  # 'dqn' 或 'dueling_dqn'
        'state_dim': 10,
        'action_dim': 3,  # 0=持有, 1=买入, 2=卖出
        'hidden_dim': 128,
        'buffer_size': 10000,
        'batch_size': 64,
        'gamma': 0.99,  # 折扣因子
        'epsilon_start': 1.0,
        'epsilon_end': 0.01,
        'epsilon_decay': 0.995,
        'learning_rate': 0.001,
        'target_update_freq': 10,
        'episodes': 100,
    }

    # ==================== 高级注意力机制配置 ====================
    ADVANCED_ATTENTION = {
        'enable': True,
        'multi_head_attention': {
            'num_heads': 8,
            'dropout': 0.1,
        },
        'temporal_attention': True,
        'channel_attention': True,
        'cross_attention': {
            'enable': False,
            'num_heads': 4,
        },
    }

    # ==================== 模型优化配置 ====================
    MODEL_OPTIMIZATION = {
        # 知识蒸馏
        'distillation': {
            'enable': True,
            'temperature': 3.0,
            'alpha': 0.7,  # 软标签权重
            'epochs': 10,
        },
        # 对抗训练
        'adversarial': {
            'enable': True,
            'attack_type': 'fgsm',  # 'fgsm' 或 'pgd'
            'epsilon': 0.01,
            'epochs': 15,
        },
        # 模型压缩
        'compression': {
            'pruning': {
                'enable': False,
                'amount': 0.3,  # 剪枝30%的参数
            },
            'quantization': {
                'enable': False,
                'dtype': 'qint8',
            },
        },
    }


# 确保目录存在
for _d in [Config.DATA_DIR, Config.LOGS_DIR, Config.REPORTS_DIR, Config.CHARTS_DIR,
           Config.DEEP_LEARNING['model_save_dir']]:
    os.makedirs(_d, exist_ok=True)
