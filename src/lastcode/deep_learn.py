"""
量化交易系统 - 持续深度学习优化模块
功能:
  1. 超参数自动搜索 (随机搜索)
  2. 滚动窗口训练 (Walk-Forward)
  3. 模型集成权重自适应
  4. 持续迭代训练循环

使用方法:
    from deep_learn import DeepLearningOptimizer
    opt = DeepLearningOptimizer()
    opt.run(price_df)
"""

import numpy as np
import pandas as pd
import json
import time
import copy
from datetime import datetime
from pathlib import Path

from config import Config
from utils import logger
from deep_model import DeepModelManager, DL_CFG, DEVICE

import torch


class DeepLearningOptimizer:
    """深度学习持续优化器"""

    def __init__(self):
        self.manager = DeepModelManager()
        self.iteration = 0
        self.history = []
        self.best_metrics = {'accuracy': 0, 'auc': 0.5}
        self.save_dir = Path(DL_CFG['model_save_dir'])
        self.history_path = self.save_dir / 'optimization_history.json'
        self._load_history()
        logger.info("DeepLearningOptimizer 初始化完成")

    def _load_history(self):
        if self.history_path.exists():
            try:
                with open(self.history_path, 'r', encoding='utf-8') as f:
                    self.history = json.load(f)
                self.iteration = len(self.history)
                logger.info(f"已加载 {self.iteration} 条历史记录")
            except Exception:
                pass

    def _save_history(self):
        with open(self.history_path, 'w', encoding='utf-8') as f:
            json.dump(self.history, f, ensure_ascii=False, indent=2)

    # ================================================================
    #  超参数随机搜索
    # ================================================================
    def hyperparameter_search(self, price_df: pd.DataFrame, n_trials: int = 8) -> dict:
        """随机搜索最佳超参数组合"""
        logger.info(f"开始超参数搜索 ({n_trials} 次试验)")

        search_space = {
            'lstm_hidden': [64, 128, 256],
            'lstm_layers': [1, 2, 3],
            'lstm_dropout': [0.2, 0.3, 0.4],
            'tf_d_model': [32, 64, 128],
            'tf_nhead': [2, 4],
            'tf_layers': [1, 2, 3],
            'seq_len': [15, 30, 45],
            'lr': [0.0005, 0.001, 0.002],
            'batch_size': [32, 64, 128],
        }

        best_score = -1
        best_config = None
        results = []

        for trial in range(n_trials):
            # 随机采样
            cfg = {}
            for k, v in search_space.items():
                cfg[k] = v[np.random.randint(len(v))]
            # nhead 必须整除 d_model
            if cfg['tf_d_model'] % cfg['tf_nhead'] != 0:
                cfg['tf_nhead'] = 2

            logger.info(f"  试验 {trial+1}/{n_trials}: {cfg}")

            # 临时修改配置
            old_cfg = self._snapshot_config()
            DL_CFG['lstm']['hidden_size'] = cfg['lstm_hidden']
            DL_CFG['lstm']['num_layers'] = cfg['lstm_layers']
            DL_CFG['lstm']['dropout'] = cfg['lstm_dropout']
            DL_CFG['transformer']['d_model'] = cfg['tf_d_model']
            DL_CFG['transformer']['nhead'] = cfg['tf_nhead']
            DL_CFG['transformer']['num_layers'] = cfg['tf_layers']
            DL_CFG['sequence_length'] = cfg['seq_len']
            DL_CFG['training']['learning_rate'] = cfg['lr']
            DL_CFG['training']['batch_size'] = cfg['batch_size']
            DL_CFG['training']['epochs'] = 30  # 搜索时用较少 epoch

            try:
                mgr = DeepModelManager()
                mgr.prepare_features(price_df)
                train_results = mgr.train(['lstm'])  # 搜索时只训练 LSTM
                score = train_results.get('lstm', {}).get('auc', 0.5)
                results.append({'config': cfg, 'score': score})
                if score > best_score:
                    best_score = score
                    best_config = cfg.copy()
            except Exception as e:
                logger.warning(f"  试验 {trial+1} 失败: {e}")
                results.append({'config': cfg, 'score': 0})
            finally:
                self._restore_config(old_cfg)

        if best_config:
            logger.info(f"最佳超参数: {best_config}, AUC={best_score:.4f}")
            self._apply_best_config(best_config)
        return {'best_config': best_config, 'best_score': best_score, 'all_results': results}

    # ================================================================
    #  滚动窗口训练 (Walk-Forward Optimization)
    # ================================================================
    def walk_forward_train(self, price_df: pd.DataFrame,
                           train_window: int = 500, test_window: int = 60) -> list:
        """滚动窗口训练，模拟真实场景下的模型表现"""
        logger.info(f"滚动窗口训练: train={train_window}, test={test_window}")
        n = len(price_df)
        fold_results = []
        fold = 0

        start = 0
        while start + train_window + test_window <= n:
            fold += 1
            train_end = start + train_window
            test_end = train_end + test_window

            train_data = price_df.iloc[start:train_end]
            test_data = price_df.iloc[start:test_end]  # 包含训练数据用于序列构建

            logger.info(f"  Fold {fold}: 训练 [{start}:{train_end}], 测试 [{train_end}:{test_end}]")

            try:
                mgr = DeepModelManager()
                mgr.prepare_features(train_data)
                results = mgr.train()

                # 在测试窗口上预测
                pred_df = mgr.predict(test_data)
                test_signals = pred_df.iloc[train_window:]
                if len(test_signals) > 0 and 'dl_signal' in test_signals.columns:
                    actual_returns = test_signals['close'].pct_change().shift(-1)
                    signal_returns = test_signals['dl_signal'] * actual_returns
                    fold_return = signal_returns.sum()
                    fold_results.append({
                        'fold': fold, 'return': float(fold_return),
                        'metrics': results,
                    })
                    logger.info(f"  Fold {fold} 收益: {fold_return:.4f}")
            except Exception as e:
                logger.warning(f"  Fold {fold} 失败: {e}")

            start += test_window  # 滑动窗口

        avg_return = np.mean([r['return'] for r in fold_results]) if fold_results else 0
        logger.info(f"滚动窗口完成: {len(fold_results)} 折, 平均收益={avg_return:.4f}")
        return fold_results

    # ================================================================
    #  自适应集成权重
    # ================================================================
    def adaptive_ensemble_weights(self):
        """根据各模型测试集表现自适应调整集成权重"""
        if not self.manager.train_metrics:
            return
        metrics = self.manager.train_metrics
        model_names = DL_CFG['ensemble']['models']
        scores = []
        for name in model_names:
            m = metrics.get(name, {})
            # 综合得分 = 0.5*AUC + 0.3*Accuracy + 0.2*F1
            s = m.get('auc', 0.5) * 0.5 + m.get('accuracy', 0.5) * 0.3 + m.get('f1', 0) * 0.2
            scores.append(max(s, 0.01))

        total = sum(scores)
        new_weights = [round(s / total, 3) for s in scores]
        DL_CFG['ensemble']['weights'] = new_weights
        logger.info(f"自适应集成权重: {dict(zip(model_names, new_weights))}")

    # ================================================================
    #  主运行入口
    # ================================================================
    def run(self, price_df: pd.DataFrame, mode: str = 'full') -> dict:
        """
        运行深度学习优化

        mode:
          'full'    - 超参搜索 + 训练全部模型 + 自适应权重 + 保存
          'train'   - 仅训练全部模型
          'search'  - 仅超参数搜索
          'walk'    - 滚动窗口验证
          'continuous' - 持续迭代训练
        """
        logger.info(f"深度学习优化启动, 模式: {mode}")
        start_time = time.time()
        result = {}

        if mode in ('full', 'search'):
            search_result = self.hyperparameter_search(price_df, n_trials=6)
            result['search'] = search_result

        if mode in ('full', 'train', 'continuous'):
            self.manager.prepare_features(price_df)
            train_result = self.manager.train()
            result['train'] = train_result

            # 自适应权重
            self.adaptive_ensemble_weights()

            # 保存模型
            self.manager.save_models()

        if mode == 'walk':
            walk_result = self.walk_forward_train(price_df)
            result['walk_forward'] = walk_result

        if mode == 'continuous':
            result['continuous'] = self._continuous_loop(price_df)

        elapsed = time.time() - start_time
        self.iteration += 1
        record = {
            'iteration': self.iteration,
            'mode': mode,
            'time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'elapsed_seconds': round(elapsed, 1),
            'metrics': {k: {mk: round(mv, 4) for mk, mv in v.items()}
                        for k, v in self.manager.train_metrics.items()},
        }
        self.history.append(record)
        self._save_history()

        logger.info(f"深度学习优化完成, 耗时 {elapsed:.1f}s")
        return result

    def _continuous_loop(self, price_df: pd.DataFrame) -> list:
        """持续迭代训练"""
        ccfg = DL_CFG['continuous']
        max_iter = ccfg.get('max_iterations', 50)
        min_acc = ccfg.get('min_accuracy_threshold', 0.52)
        results = []

        for i in range(max_iter):
            logger.info(f"持续训练迭代 {i+1}/{max_iter}")
            self.manager.prepare_features(price_df)
            train_result = self.manager.train()
            self.adaptive_ensemble_weights()

            # 检查是否达到阈值
            avg_acc = np.mean([v.get('accuracy', 0) for v in train_result.values()])
            results.append({'iteration': i + 1, 'avg_accuracy': avg_acc})

            if avg_acc >= min_acc:
                logger.info(f"达到准确率阈值 {min_acc}, 停止迭代")
                self.manager.save_models()
                break

            if i < max_iter - 1:
                # 微调学习率
                DL_CFG['training']['learning_rate'] *= 0.95

        return results

    # ================================================================
    #  配置快照 / 恢复
    # ================================================================
    def _snapshot_config(self) -> dict:
        return {
            'lstm': DL_CFG['lstm'].copy(),
            'transformer': DL_CFG['transformer'].copy(),
            'sequence_length': DL_CFG['sequence_length'],
            'training': DL_CFG['training'].copy(),
        }

    def _restore_config(self, snap: dict):
        DL_CFG['lstm'].update(snap['lstm'])
        DL_CFG['transformer'].update(snap['transformer'])
        DL_CFG['sequence_length'] = snap['sequence_length']
        DL_CFG['training'].update(snap['training'])

    def _apply_best_config(self, cfg: dict):
        DL_CFG['lstm']['hidden_size'] = cfg['lstm_hidden']
        DL_CFG['lstm']['num_layers'] = cfg['lstm_layers']
        DL_CFG['lstm']['dropout'] = cfg['lstm_dropout']
        DL_CFG['transformer']['d_model'] = cfg['tf_d_model']
        DL_CFG['transformer']['nhead'] = cfg['tf_nhead']
        DL_CFG['transformer']['num_layers'] = cfg['tf_layers']
        DL_CFG['sequence_length'] = cfg['seq_len']
        DL_CFG['training']['learning_rate'] = cfg['lr']
        DL_CFG['training']['batch_size'] = cfg['batch_size']
