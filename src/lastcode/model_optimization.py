"""
量化交易系统 - 模型蒸馏与对抗训练模块

功能:
1. 知识蒸馏 - 将大模型知识迁移到小模型
2. 对抗训练 - 提高模型鲁棒性
3. 模型压缩 - 减少模型大小和推理时间
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
from pathlib import Path

from config import Config
from utils import logger

DEVICE = torch.device('cuda' if torch.cuda.is_available() else 'cpu')


# ================================================================
#  知识蒸馏
# ================================================================
class KnowledgeDistillation:
    """知识蒸馏 - 教师模型指导学生模型"""

    def __init__(self, teacher_model: nn.Module, student_model: nn.Module,
                 temperature: float = 3.0, alpha: float = 0.7):
        """
        teacher_model: 大型教师模型
        student_model: 小型学生模型
        temperature: 蒸馏温度，越高软标签越平滑
        alpha: 蒸馏损失权重 (1-alpha 为硬标签损失权重)
        """
        self.teacher = teacher_model.to(DEVICE)
        self.student = student_model.to(DEVICE)
        self.temperature = temperature
        self.alpha = alpha
        self.teacher.eval()
        logger.info(f"知识蒸馏初始化: T={temperature}, alpha={alpha}")

    def distillation_loss(self, student_logits, teacher_logits, labels):
        """计算蒸馏损失"""
        # 软标签损失 (KL散度)
        soft_loss = F.kl_div(
            F.log_softmax(student_logits / self.temperature, dim=1),
            F.softmax(teacher_logits / self.temperature, dim=1),
            reduction='batchmean'
        ) * (self.temperature ** 2)

        # 硬标签损失 (交叉熵)
        hard_loss = F.cross_entropy(student_logits, labels)

        # 组合损失
        total_loss = self.alpha * soft_loss + (1 - self.alpha) * hard_loss
        return total_loss

    def train_student(self, train_loader, epochs: int = 10, lr: float = 0.001):
        """训练学生模型"""
        optimizer = torch.optim.Adam(self.student.parameters(), lr=lr)
        self.student.train()

        for epoch in range(epochs):
            total_loss = 0
            for batch_x, batch_y in train_loader:
                batch_x = batch_x.to(DEVICE)
                batch_y = batch_y.to(DEVICE)

                # 教师模型预测
                with torch.no_grad():
                    teacher_logits = self.teacher(batch_x)

                # 学生模型预测
                student_logits = self.student(batch_x)

                # 计算蒸馏损失
                loss = self.distillation_loss(student_logits, teacher_logits, batch_y)

                optimizer.zero_grad()
                loss.backward()
                optimizer.step()

                total_loss += loss.item()

            avg_loss = total_loss / len(train_loader)
            logger.info(f"蒸馏 Epoch {epoch+1}/{epochs}, Loss: {avg_loss:.4f}")

        return self.student


class FeatureDistillation:
    """特征蒸馏 - 匹配中间层特征"""

    def __init__(self, teacher_model: nn.Module, student_model: nn.Module):
        self.teacher = teacher_model.to(DEVICE)
        self.student = student_model.to(DEVICE)
        self.teacher.eval()

    def feature_matching_loss(self, student_features, teacher_features):
        """特征匹配损失 (MSE)"""
        return F.mse_loss(student_features, teacher_features)

    def train_with_feature_matching(self, train_loader, epochs: int = 10, lr: float = 0.001):
        """使用特征匹配训练"""
        optimizer = torch.optim.Adam(self.student.parameters(), lr=lr)
        self.student.train()

        for epoch in range(epochs):
            total_loss = 0
            for batch_x, batch_y in train_loader:
                batch_x = batch_x.to(DEVICE)
                batch_y = batch_y.to(DEVICE)

                # 提取教师特征
                with torch.no_grad():
                    teacher_out, teacher_feat = self.teacher(batch_x, return_features=True)

                # 提取学生特征
                student_out, student_feat = self.student(batch_x, return_features=True)

                # 任务损失
                task_loss = F.cross_entropy(student_out, batch_y)

                # 特征匹配损失
                feat_loss = self.feature_matching_loss(student_feat, teacher_feat)

                # 总损失
                loss = task_loss + 0.5 * feat_loss

                optimizer.zero_grad()
                loss.backward()
                optimizer.step()

                total_loss += loss.item()

            avg_loss = total_loss / len(train_loader)
            logger.info(f"特征蒸馏 Epoch {epoch+1}/{epochs}, Loss: {avg_loss:.4f}")

        return self.student


# ================================================================
#  对抗训练
# ================================================================
class AdversarialTraining:
    """对抗训练 - 使用 FGSM/PGD 提高模型鲁棒性"""

    def __init__(self, model: nn.Module, epsilon: float = 0.01, attack_type: str = 'fgsm'):
        """
        model: 待训练模型
        epsilon: 扰动幅度
        attack_type: 'fgsm' 或 'pgd'
        """
        self.model = model.to(DEVICE)
        self.epsilon = epsilon
        self.attack_type = attack_type
        logger.info(f"对抗训练初始化: {attack_type}, epsilon={epsilon}")

    def fgsm_attack(self, x, y, loss_fn):
        """Fast Gradient Sign Method 攻击"""
        x.requires_grad = True
        output = self.model(x)
        loss = loss_fn(output, y)
        self.model.zero_grad()
        loss.backward()

        # 生成对抗样本
        x_adv = x + self.epsilon * x.grad.sign()
        x_adv = torch.clamp(x_adv, x.min(), x.max())  # 保持数据范围
        return x_adv.detach()

    def pgd_attack(self, x, y, loss_fn, num_steps: int = 7, step_size: float = 0.003):
        """Projected Gradient Descent 攻击"""
        x_adv = x.clone().detach()

        for _ in range(num_steps):
            x_adv.requires_grad = True
            output = self.model(x_adv)
            loss = loss_fn(output, y)
            self.model.zero_grad()
            loss.backward()

            # 更新对抗样本
            x_adv = x_adv + step_size * x_adv.grad.sign()
            # 投影到 epsilon 球内
            perturbation = torch.clamp(x_adv - x, -self.epsilon, self.epsilon)
            x_adv = torch.clamp(x + perturbation, x.min(), x.max()).detach()

        return x_adv

    def train_adversarial(self, train_loader, epochs: int = 10, lr: float = 0.001):
        """对抗训练"""
        optimizer = torch.optim.Adam(self.model.parameters(), lr=lr)
        loss_fn = nn.CrossEntropyLoss()
        self.model.train()

        for epoch in range(epochs):
            total_loss = 0
            total_clean_acc = 0
            total_adv_acc = 0

            for batch_x, batch_y in train_loader:
                batch_x = batch_x.to(DEVICE)
                batch_y = batch_y.to(DEVICE)

                # 生成对抗样本
                if self.attack_type == 'fgsm':
                    x_adv = self.fgsm_attack(batch_x, batch_y, loss_fn)
                else:
                    x_adv = self.pgd_attack(batch_x, batch_y, loss_fn)

                # 在干净样本和对抗样本上训练
                optimizer.zero_grad()

                # 干净样本损失
                clean_output = self.model(batch_x)
                clean_loss = loss_fn(clean_output, batch_y)

                # 对抗样本损失
                adv_output = self.model(x_adv)
                adv_loss = loss_fn(adv_output, batch_y)

                # 总损失
                loss = 0.5 * clean_loss + 0.5 * adv_loss
                loss.backward()
                optimizer.step()

                total_loss += loss.item()

                # 计算准确率
                clean_pred = clean_output.argmax(dim=1)
                adv_pred = adv_output.argmax(dim=1)
                total_clean_acc += (clean_pred == batch_y).float().mean().item()
                total_adv_acc += (adv_pred == batch_y).float().mean().item()

            avg_loss = total_loss / len(train_loader)
            avg_clean_acc = total_clean_acc / len(train_loader)
            avg_adv_acc = total_adv_acc / len(train_loader)

            logger.info(f"对抗训练 Epoch {epoch+1}/{epochs}, Loss: {avg_loss:.4f}, "
                       f"Clean Acc: {avg_clean_acc:.3f}, Adv Acc: {avg_adv_acc:.3f}")

        return self.model


# ================================================================
#  模型压缩
# ================================================================
class ModelPruning:
    """模型剪枝 - 移除不重要的权重"""

    def __init__(self, model: nn.Module):
        self.model = model

    def magnitude_pruning(self, pruning_ratio: float = 0.3):
        """基于权重幅度的剪枝"""
        for name, module in self.model.named_modules():
            if isinstance(module, nn.Linear):
                weight = module.weight.data
                threshold = torch.quantile(torch.abs(weight), pruning_ratio)
                mask = torch.abs(weight) > threshold
                module.weight.data *= mask.float()

        logger.info(f"完成幅度剪枝，剪枝率: {pruning_ratio:.1%}")
        return self.model

    def structured_pruning(self, pruning_ratio: float = 0.2):
        """结构化剪枝 - 移除整个神经元"""
        for name, module in self.model.named_modules():
            if isinstance(module, nn.Linear):
                weight = module.weight.data
                # 计算每个神经元的L2范数
                neuron_norms = torch.norm(weight, p=2, dim=1)
                num_prune = int(len(neuron_norms) * pruning_ratio)
                _, indices = torch.topk(neuron_norms, num_prune, largest=False)
                # 将权重置零
                weight[indices, :] = 0

        logger.info(f"完成结构化剪枝，剪枝率: {pruning_ratio:.1%}")
        return self.model


class ModelQuantization:
    """模型量化 - 降低权重精度"""

    @staticmethod
    def quantize_model(model: nn.Module, bits: int = 8):
        """动态量化"""
        if bits == 8:
            quantized_model = torch.quantization.quantize_dynamic(
                model, {nn.Linear, nn.LSTM}, dtype=torch.qint8
            )
            logger.info("完成 INT8 量化")
            return quantized_model
        else:
            logger.warning(f"不支持 {bits} 位量化")
            return model


# ================================================================
#  集成优化器
# ================================================================
class AdvancedOptimizer:
    """集成所有高级优化技术"""

    def __init__(self, model: nn.Module):
        self.model = model
        self.save_dir = Path(Config.DEEP_LEARNING['model_save_dir'])

    def apply_distillation(self, teacher_model, train_loader, epochs=10):
        """应用知识蒸馏"""
        distiller = KnowledgeDistillation(teacher_model, self.model)
        self.model = distiller.train_student(train_loader, epochs)
        return self.model

    def apply_adversarial_training(self, train_loader, epochs=10, epsilon=0.01):
        """应用对抗训练"""
        adv_trainer = AdversarialTraining(self.model, epsilon=epsilon)
        self.model = adv_trainer.train_adversarial(train_loader, epochs)
        return self.model

    def apply_pruning(self, pruning_ratio=0.3):
        """应用模型剪枝"""
        pruner = ModelPruning(self.model)
        self.model = pruner.magnitude_pruning(pruning_ratio)
        return self.model

    def apply_quantization(self, bits=8):
        """应用模型量化"""
        self.model = ModelQuantization.quantize_model(self.model, bits)
        return self.model

    def full_optimization_pipeline(self, teacher_model, train_loader):
        """完整优化流程"""
        logger.info("开始完整优化流程")

        # 1. 知识蒸馏
        logger.info("步骤 1/4: 知识蒸馏")
        self.apply_distillation(teacher_model, train_loader, epochs=5)

        # 2. 对抗训练
        logger.info("步骤 2/4: 对抗训练")
        self.apply_adversarial_training(train_loader, epochs=5, epsilon=0.01)

        # 3. 模型剪枝
        logger.info("步骤 3/4: 模型剪枝")
        self.apply_pruning(pruning_ratio=0.2)

        # 4. 模型量化
        logger.info("步骤 4/4: 模型量化")
        self.apply_quantization(bits=8)

        logger.info("完整优化流程完成")
        return self.model
