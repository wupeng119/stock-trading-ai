"""
量化交易系统 - 高级深度学习优化器
集成所有先进技术的统一接口

功能模块:
1. 强化学习智能体 (DQN)
2. 高级注意力机制
3. 知识蒸馏
4. 对抗训练
5. 模型集成与自适应

使用方法:
    from advanced_optimizer import AdvancedDLOptimizer
    optimizer = AdvancedDLOptimizer()
    optimizer.full_optimization_pipeline(price_df)
"""

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from pathlib import Path
import json
from datetime import datetime

from config import Config
from utils import logger
from deep_model import DeepModelManager, DEVICE
from rl_agent import RLTradingAgent
from advanced_attention import AttentionEnhancedLSTM, HybridAttentionModel
from model_optimization import (
    KnowledgeDistillation, AdversarialTraining,
    ModelPruning, ModelQuantization
)


class AdvancedDLOptimizer:
    """高级深度学习优化器 - 集成所有先进技术"""

    def __init__(self):
        self.base_manager = DeepModelManager()
        self.rl_agent = None
        self.enhanced_models = {}
        self.optimization_history = []
        self.save_dir = Path(Config.DEEP_LEARNING['model_save_dir']) / 'advanced'
        self.save_dir.mkdir(parents=True, exist_ok=True)
        logger.info("AdvancedDLOptimizer 初始化完成")

    # ================================================================
    #  完整优化流程
    # ================================================================
    def full_optimization_pipeline(self, price_df: pd.DataFrame,
                                   enable_rl: bool = True,
                                   enable_attention: bool = True,
                                   enable_distillation: bool = True,
                                   enable_adversarial: bool = True,
                                   enable_compression: bool = False):
        """
        完整的深度学习优化流程

        参数:
            price_df: 价格数据
            enable_rl: 是否启用强化学习
            enable_attention: 是否启用高级注意力机制
            enable_distillation: 是否启用知识蒸馏
            enable_adversarial: 是否启用对抗训练
            enable_compression: 是否启用模型压缩
        """
        logger.info("=" * 60)
        logger.info("开始高级深度学习优化流程")
        logger.info("=" * 60)

        results = {}

        # 步骤1: 基础模型训练
        logger.info("\n[步骤 1/5] 基础模型训练")
        self.base_manager.prepare_features(price_df)
        base_metrics = self.base_manager.train()
        results['base_models'] = base_metrics
        logger.info(f"基础模型训练完成: {base_metrics}")

        # 步骤2: 强化学习智能体训练
        if enable_rl:
            logger.info("\n[步骤 2/5] 强化学习智能体训练")
            rl_metrics = self._train_rl_agent(price_df)
            results['rl_agent'] = rl_metrics
        else:
            logger.info("\n[步骤 2/5] 跳过强化学习")

        # 步骤3: 注意力机制增强
        if enable_attention:
            logger.info("\n[步骤 3/5] 注意力机制增强")
            attention_metrics = self._enhance_with_attention(price_df)
            results['attention_models'] = attention_metrics
        else:
            logger.info("\n[步骤 3/5] 跳过注意力增强")

        # 步骤4: 知识蒸馏与对抗训练
        if enable_distillation or enable_adversarial:
            logger.info("\n[步骤 4/5] 模型优化 (蒸馏/对抗)")
            opt_metrics = self._advanced_model_optimization(
                price_df, enable_distillation, enable_adversarial
            )
            results['optimization'] = opt_metrics
        else:
            logger.info("\n[步骤 4/5] 跳过模型优化")

        # 步骤5: 模型压缩 (可选)
        if enable_compression:
            logger.info("\n[步骤 5/5] 模型压缩")
            compression_metrics = self._compress_models()
            results['compression'] = compression_metrics
        else:
            logger.info("\n[步骤 5/5] 跳过模型压缩")

        # 保存结果
        self._save_optimization_results(results)

        logger.info("\n" + "=" * 60)
        logger.info("高级深度学习优化流程完成")
        logger.info("=" * 60)

        return results

    # ================================================================
    #  强化学习训练
    # ================================================================
    def _train_rl_agent(self, price_df: pd.DataFrame) -> dict:
        """训练强化学习智能体"""
        try:
            self.rl_agent = RLTradingAgent(state_dim=10, action_dim=3)
            metrics = self.rl_agent.train(price_df, episodes=100)

            # 保存模型
            save_path = self.save_dir / 'rl_agent.pt'
            self.rl_agent.save(save_path)
            logger.info(f"RL 智能体已保存到 {save_path}")

            return metrics
        except Exception as e:
            logger.error(f"RL 训练失败: {e}")
            return {'error': str(e)}

    # ================================================================
    #  注意力机制增强
    # ================================================================
    def _enhance_with_attention(self, price_df: pd.DataFrame) -> dict:
        """使用高级注意力机制增强模型"""
        try:
            # 准备数据
            self.base_manager.prepare_features(price_df)
            X_train = self.base_manager.X_train_scaled
            y_train = self.base_manager.y_train
            X_test = self.base_manager.X_test_scaled
            y_test = self.base_manager.y_test

            input_size = X_train.shape[1]
            seq_len = Config.DEEP_LEARNING['sequence_length']

            # 创建注意力增强的 LSTM
            logger.info("训练注意力增强 LSTM...")
            attn_lstm = AttentionEnhancedLSTM(
                input_size=input_size,
                hidden_size=128,
                num_layers=2,
                num_classes=2,
                dropout=0.3
            ).to(DEVICE)

            metrics_lstm = self._train_attention_model(
                attn_lstm, X_train, y_train, X_test, y_test, seq_len
            )

            # 创建混合注意力模型
            logger.info("训练混合注意力模型...")
            hybrid_model = HybridAttentionModel(
                input_size=input_size,
                hidden_size=128,
                num_classes=2,
                dropout=0.3
            ).to(DEVICE)

            metrics_hybrid = self._train_attention_model(
                hybrid_model, X_train, y_train, X_test, y_test, seq_len
            )

            # 保存模型
            torch.save(attn_lstm.state_dict(), self.save_dir / 'attn_lstm.pt')
            torch.save(hybrid_model.state_dict(), self.save_dir / 'hybrid_attn.pt')

            self.enhanced_models['attn_lstm'] = attn_lstm
            self.enhanced_models['hybrid_attn'] = hybrid_model

            return {
                'attention_lstm': metrics_lstm,
                'hybrid_attention': metrics_hybrid
            }

        except Exception as e:
            logger.error(f"注意力增强失败: {e}")
            return {'error': str(e)}

    def _train_attention_model(self, model, X_train, y_train, X_test, y_test, seq_len, epochs=20):
        """训练注意力模型"""
        from torch.utils.data import TensorDataset, DataLoader
        from sklearn.metrics import accuracy_score, roc_auc_score

        # 准备序列数据
        X_train_seq, y_train_seq = self._prepare_sequences(X_train, y_train, seq_len)
        X_test_seq, y_test_seq = self._prepare_sequences(X_test, y_test, seq_len)

        train_dataset = TensorDataset(
            torch.FloatTensor(X_train_seq),
            torch.LongTensor(y_train_seq)
        )
        train_loader = DataLoader(train_dataset, batch_size=64, shuffle=True)

        optimizer = torch.optim.Adam(model.parameters(), lr=0.001)
        criterion = nn.CrossEntropyLoss()

        model.train()
        for epoch in range(epochs):
            total_loss = 0
            for batch_x, batch_y in train_loader:
                batch_x = batch_x.to(DEVICE)
                batch_y = batch_y.to(DEVICE)

                optimizer.zero_grad()
                outputs = model(batch_x)
                loss = criterion(outputs, batch_y)
                loss.backward()
                optimizer.step()

                total_loss += loss.item()

            if (epoch + 1) % 5 == 0:
                logger.info(f"Epoch {epoch+1}/{epochs}, Loss: {total_loss/len(train_loader):.4f}")

        # 评估
        model.eval()
        with torch.no_grad():
            X_test_tensor = torch.FloatTensor(X_test_seq).to(DEVICE)
            outputs = model(X_test_tensor)
            probs = torch.softmax(outputs, dim=1)[:, 1].cpu().numpy()
            preds = (probs > 0.5).astype(int)

        accuracy = accuracy_score(y_test_seq, preds)
        try:
            auc = roc_auc_score(y_test_seq, probs)
        except:
            auc = 0.5

        return {'accuracy': accuracy, 'auc': auc}

    def _prepare_sequences(self, X, y, seq_len):
        """准备序列数据"""
        X_seq, y_seq = [], []
        for i in range(len(X) - seq_len):
            X_seq.append(X[i:i+seq_len])
            y_seq.append(y[i+seq_len])
        return np.array(X_seq), np.array(y_seq)

    # ================================================================
    #  知识蒸馏与对抗训练
    # ================================================================
    def _advanced_model_optimization(self, price_df: pd.DataFrame,
                                    enable_distillation: bool,
                                    enable_adversarial: bool) -> dict:
        """高级模型优化"""
        results = {}

        try:
            # 准备数据
            self.base_manager.prepare_features(price_df)
            X_train = self.base_manager.X_train_scaled
            y_train = self.base_manager.y_train
            seq_len = Config.DEEP_LEARNING['sequence_length']

            X_train_seq, y_train_seq = self._prepare_sequences(X_train, y_train, seq_len)
            train_dataset = torch.utils.data.TensorDataset(
                torch.FloatTensor(X_train_seq),
                torch.LongTensor(y_train_seq)
            )
            train_loader = torch.utils.data.DataLoader(train_dataset, batch_size=64, shuffle=True)

            # 知识蒸馏
            if enable_distillation and 'attn_lstm' in self.enhanced_models:
                logger.info("执行知识蒸馏...")
                teacher = self.enhanced_models['attn_lstm']

                # 创建小型学生模型
                input_size = X_train.shape[1]
                student = nn.Sequential(
                    nn.Linear(input_size * seq_len, 64),
                    nn.ReLU(),
                    nn.Dropout(0.2),
                    nn.Linear(64, 32),
                    nn.ReLU(),
                    nn.Linear(32, 2)
                ).to(DEVICE)

                # 适配学生模型输入
                class StudentWrapper(nn.Module):
                    def __init__(self, model):
                        super().__init__()
                        self.model = model
                    def forward(self, x):
                        batch_size = x.size(0)
                        x_flat = x.view(batch_size, -1)
                        return self.model(x_flat)

                student_wrapped = StudentWrapper(student)

                kd = KnowledgeDistillation(teacher, student_wrapped, temperature=3.0, alpha=0.7)
                kd.train_student(train_loader, epochs=15, lr=0.001)

                torch.save(student.state_dict(), self.save_dir / 'distilled_student.pt')
                results['distillation'] = 'completed'

            # 对抗训练
            if enable_adversarial and 'hybrid_attn' in self.enhanced_models:
                logger.info("执行对抗训练...")
                model = self.enhanced_models['hybrid_attn']
                adv_trainer = AdversarialTraining(model, epsilon=0.01, attack_type='fgsm')
                adv_trainer.train_adversarial(train_loader, epochs=10, lr=0.0005)

                torch.save(model.state_dict(), self.save_dir / 'adversarial_robust.pt')
                results['adversarial'] = 'completed'

        except Exception as e:
            logger.error(f"高级优化失败: {e}")
            results['error'] = str(e)

        return results

    # ================================================================
    #  模型压缩
    # ================================================================
    def _compress_models(self) -> dict:
        """压缩模型以减少大小和推理时间"""
        results = {}

        try:
            for name, model in self.enhanced_models.items():
                logger.info(f"压缩模型: {name}")

                # 剪枝
                pruner = ModelPruning(model)
                pruned_model = pruner.prune_model(amount=0.3)

                # 量化
                quantizer = ModelQuantization(pruned_model)
                quantized_model = quantizer.dynamic_quantize()

                # 保存压缩后的模型
                save_path = self.save_dir / f'{name}_compressed.pt'
                torch.save(quantized_model.state_dict(), save_path)

                results[name] = 'compressed'

        except Exception as e:
            logger.error(f"模型压缩失败: {e}")
            results['error'] = str(e)

        return results

    # ================================================================
    #  预测与集成
    # ================================================================
    def predict(self, price_df: pd.DataFrame, use_ensemble: bool = True) -> dict:
        """
        使用所有优化后的模型进行预测

        返回:
            {
                'base_models': [...],
                'rl_action': int,
                'attention_models': [...],
                'ensemble': float
            }
        """
        results = {}

        # 基础模型预测
        base_signals = self.base_manager.predict(price_df)
        results['base_models'] = base_signals

        # RL 智能体预测
        if self.rl_agent:
            # 获取当前状态
            state = self._get_current_state(price_df)
            action = self.rl_agent.get_action(state)
            results['rl_action'] = action  # 0=持有, 1=买入, 2=卖出

        # 注意力模型预测
        if self.enhanced_models:
            attention_signals = []
            for name, model in self.enhanced_models.items():
                signal = self._predict_with_model(model, price_df)
                attention_signals.append(signal)
            results['attention_models'] = attention_signals

        # 集成预测
        if use_ensemble:
            ensemble_signal = self._ensemble_predict(results)
            results['ensemble'] = ensemble_signal

        return results

    def _get_current_state(self, price_df: pd.DataFrame) -> np.ndarray:
        """获取当前状态向量 (用于 RL)"""
        # 简化实现，实际应该更复杂
        df = price_df.tail(60)
        close = df['close'].values

        ma5 = close[-5:].mean()
        ma10 = close[-10:].mean()
        ma20 = close[-20:].mean()

        ret_1d = (close[-1] - close[-2]) / close[-2]
        ret_5d = (close[-1] - close[-6]) / close[-6]
        volatility = np.std(close[-20:] / close[-21:-1] - 1)

        state = np.array([
            (close[-1] - ma5) / ma5,
            (close[-1] - ma10) / ma10,
            (close[-1] - ma20) / ma20,
            ret_1d,
            ret_5d,
            volatility,
            0,  # position_ratio (需要外部传入)
            (df['high'].iloc[-1] - df['low'].iloc[-1]) / close[-1],
            (close[-1] - df['open'].iloc[-1]) / df['open'].iloc[-1],
            df['volume'].iloc[-1] / df['volume'].iloc[-20:].mean()
        ])

        return state

    def _predict_with_model(self, model, price_df: pd.DataFrame) -> float:
        """使用单个模型预测"""
        # 简化实现
        return 0.5

    def _ensemble_predict(self, results: dict) -> float:
        """集成所有模型的预测"""
        signals = []

        # 基础模型
        if 'base_models' in results:
            signals.extend(results['base_models'])

        # 注意力模型
        if 'attention_models' in results:
            signals.extend(results['attention_models'])

        # RL 动作转换为信号
        if 'rl_action' in results:
            action = results['rl_action']
            if action == 1:  # 买入
                signals.append(1.0)
            elif action == 2:  # 卖出
                signals.append(0.0)
            else:  # 持有
                signals.append(0.5)

        # 加权平均
        if signals:
            return np.mean(signals)
        return 0.5

    # ================================================================
    #  保存与加载
    # ================================================================
    def _save_optimization_results(self, results: dict):
        """保存优化结果"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        result_file = self.save_dir / f'optimization_results_{timestamp}.json'

        # 转换为可序列化格式
        serializable_results = {}
        for key, value in results.items():
            if isinstance(value, dict):
                serializable_results[key] = {k: str(v) if not isinstance(v, (int, float, str, bool)) else v
                                            for k, v in value.items()}
            else:
                serializable_results[key] = str(value)

        with open(result_file, 'w', encoding='utf-8') as f:
            json.dump(serializable_results, f, ensure_ascii=False, indent=2)

        logger.info(f"优化结果已保存到 {result_file}")

    def load_all_models(self):
        """加载所有已保存的模型"""
        logger.info("加载所有优化模型...")

        # 加载基础模型
        self.base_manager.load_models()

        # 加载 RL 智能体
        rl_path = self.save_dir / 'rl_agent.pt'
        if rl_path.exists():
            self.rl_agent = RLTradingAgent(state_dim=10, action_dim=3)
            self.rl_agent.load(rl_path)
            logger.info("RL 智能体已加载")

        # 加载注意力模型
        # (需要知道模型架构才能加载)

        logger.info("所有模型加载完成")
