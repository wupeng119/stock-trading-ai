"""
文件: src/models/lstm_transformer.py
目标: LSTM+Transformer混合模型
要求: 结合LSTM的序列记忆能力和Transformer的全局注意力机制
版本: v1.0
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np
import math
from typing import Optional, Tuple
import logging

logger = logging.getLogger(__name__)


class PositionalEncoding(nn.Module):
    """位置编码模块"""

    def __init__(self, d_model: int, max_len: int = 5000, dropout: float = 0.1):
        """
        初始化位置编码

        参数:
            d_model: 模型维度
            max_len: 最大序列长度
            dropout: Dropout比率
        """
        super(PositionalEncoding, self).__init__()
        self.dropout = nn.Dropout(p=dropout)

        # 创建位置编码矩阵
        pe = torch.zeros(max_len, d_model)
        position = torch.arange(0, max_len, dtype=torch.float).unsqueeze(1)
        div_term = torch.exp(torch.arange(0, d_model, 2).float() * (-math.log(10000.0) / d_model))

        pe[:, 0::2] = torch.sin(position * div_term)
        pe[:, 1::2] = torch.cos(position * div_term)
        pe = pe.unsqueeze(0)  # [1, max_len, d_model]

        self.register_buffer('pe', pe)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        前向传播

        参数:
            x: 输入张量 [batch_size, seq_len, d_model]

        返回:
            添加位置编码后的张量
        """
        x = x + self.pe[:, :x.size(1), :]
        return self.dropout(x)


class MultiHeadAttention(nn.Module):
    """多头注意力机制"""

    def __init__(self, d_model: int, num_heads: int, dropout: float = 0.1):
        """
        初始化多头注意力

        参数:
            d_model: 模型维度
            num_heads: 注意力头数
            dropout: Dropout比率
        """
        super(MultiHeadAttention, self).__init__()
        assert d_model % num_heads == 0, "d_model必须能被num_heads整除"

        self.d_model = d_model
        self.num_heads = num_heads
        self.d_k = d_model // num_heads

        # Q, K, V的线性变换
        self.W_q = nn.Linear(d_model, d_model)
        self.W_k = nn.Linear(d_model, d_model)
        self.W_v = nn.Linear(d_model, d_model)

        # 输出线性变换
        self.W_o = nn.Linear(d_model, d_model)

        self.dropout = nn.Dropout(dropout)
        self.scale = math.sqrt(self.d_k)

    def forward(self, query: torch.Tensor, key: torch.Tensor, value: torch.Tensor,
                mask: Optional[torch.Tensor] = None) -> Tuple[torch.Tensor, torch.Tensor]:
        """
        前向传播

        参数:
            query: 查询张量 [batch_size, seq_len, d_model]
            key: 键张量 [batch_size, seq_len, d_model]
            value: 值张量 [batch_size, seq_len, d_model]
            mask: 掩码张量

        返回:
            输出张量和注意力权重
        """
        batch_size = query.size(0)

        # 线性变换并分割成多头
        Q = self.W_q(query).view(batch_size, -1, self.num_heads, self.d_k).transpose(1, 2)
        K = self.W_k(key).view(batch_size, -1, self.num_heads, self.d_k).transpose(1, 2)
        V = self.W_v(value).view(batch_size, -1, self.num_heads, self.d_k).transpose(1, 2)

        # 计算注意力分数
        scores = torch.matmul(Q, K.transpose(-2, -1)) / self.scale

        # 应用掩码
        if mask is not None:
            scores = scores.masked_fill(mask == 0, -1e9)

        # Softmax归一化
        attn_weights = F.softmax(scores, dim=-1)
        attn_weights = self.dropout(attn_weights)

        # 加权求和
        context = torch.matmul(attn_weights, V)

        # 合并多头
        context = context.transpose(1, 2).contiguous().view(batch_size, -1, self.d_model)

        # 输出线性变换
        output = self.W_o(context)

        return output, attn_weights


class FeedForward(nn.Module):
    """前馈神经网络"""

    def __init__(self, d_model: int, d_ff: int, dropout: float = 0.1):
        """
        初始化前馈网络

        参数:
            d_model: 模型维度
            d_ff: 前馈网络隐藏层维度
            dropout: Dropout比率
        """
        super(FeedForward, self).__init__()
        self.linear1 = nn.Linear(d_model, d_ff)
        self.linear2 = nn.Linear(d_ff, d_model)
        self.dropout = nn.Dropout(dropout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """前向传播"""
        return self.linear2(self.dropout(F.relu(self.linear1(x))))


class TransformerEncoderLayer(nn.Module):
    """Transformer编码器层"""

    def __init__(self, d_model: int, num_heads: int, d_ff: int, dropout: float = 0.1):
        """
        初始化Transformer编码器层

        参数:
            d_model: 模型维度
            num_heads: 注意力头数
            d_ff: 前馈网络隐藏层维度
            dropout: Dropout比率
        """
        super(TransformerEncoderLayer, self).__init__()

        self.self_attn = MultiHeadAttention(d_model, num_heads, dropout)
        self.feed_forward = FeedForward(d_model, d_ff, dropout)

        self.norm1 = nn.LayerNorm(d_model)
        self.norm2 = nn.LayerNorm(d_model)

        self.dropout1 = nn.Dropout(dropout)
        self.dropout2 = nn.Dropout(dropout)

    def forward(self, x: torch.Tensor, mask: Optional[torch.Tensor] = None) -> torch.Tensor:
        """
        前向传播

        参数:
            x: 输入张量 [batch_size, seq_len, d_model]
            mask: 掩码张量

        返回:
            输出张量
        """
        # 多头自注意力 + 残差连接 + LayerNorm
        attn_output, _ = self.self_attn(x, x, x, mask)
        x = self.norm1(x + self.dropout1(attn_output))

        # 前馈网络 + 残差连接 + LayerNorm
        ff_output = self.feed_forward(x)
        x = self.norm2(x + self.dropout2(ff_output))

        return x


class LSTMTransformerModel(nn.Module):
    """LSTM+Transformer混合模型"""

    def __init__(self,
                 input_dim: int,
                 d_model: int = 256,
                 num_heads: int = 8,
                 num_layers: int = 4,
                 d_ff: int = 1024,
                 lstm_hidden_dim: int = 128,
                 lstm_num_layers: int = 2,
                 dropout: float = 0.1,
                 output_dim: int = 1):
        """
        初始化LSTM+Transformer混合模型

        参数:
            input_dim: 输入特征维度
            d_model: Transformer模型维度
            num_heads: 注意力头数
            num_layers: Transformer层数
            d_ff: 前馈网络隐藏层维度
            lstm_hidden_dim: LSTM隐藏层维度
            lstm_num_layers: LSTM层数
            dropout: Dropout比率
            output_dim: 输出维度
        """
        super(LSTMTransformerModel, self).__init__()

        self.input_dim = input_dim
        self.d_model = d_model
        self.lstm_hidden_dim = lstm_hidden_dim

        # 输入投影层
        self.input_projection = nn.Linear(input_dim, d_model)

        # LSTM层（用于捕获序列依赖）
        self.lstm = nn.LSTM(
            input_size=d_model,
            hidden_size=lstm_hidden_dim,
            num_layers=lstm_num_layers,
            batch_first=True,
            dropout=dropout if lstm_num_layers > 1 else 0,
            bidirectional=True
        )

        # LSTM输出投影到d_model维度
        self.lstm_projection = nn.Linear(lstm_hidden_dim * 2, d_model)

        # 位置编码
        self.pos_encoder = PositionalEncoding(d_model, dropout=dropout)

        # Transformer编码器层
        self.transformer_layers = nn.ModuleList([
            TransformerEncoderLayer(d_model, num_heads, d_ff, dropout)
            for _ in range(num_layers)
        ])

        # 输出层
        self.output_layer = nn.Sequential(
            nn.Linear(d_model, d_model // 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(d_model // 2, output_dim)
        )

        # 初始化权重
        self._init_weights()

        logger.info("=" * 80)
        logger.info("初始化LSTM+Transformer混合模型")
        logger.info(f"输入维度: {input_dim}")
        logger.info(f"模型维度: {d_model}")
        logger.info(f"注意力头数: {num_heads}")
        logger.info(f"Transformer层数: {num_layers}")
        logger.info(f"LSTM隐藏维度: {lstm_hidden_dim}")
        logger.info(f"LSTM层数: {lstm_num_layers}")
        logger.info(f"总参数量: {self.count_parameters():,}")
        logger.info("=" * 80)

    def _init_weights(self):
        """初始化模型权重"""
        for p in self.parameters():
            if p.dim() > 1:
                nn.init.xavier_uniform_(p)

    def count_parameters(self) -> int:
        """计算模型参数量"""
        return sum(p.numel() for p in self.parameters() if p.requires_grad)

    def forward(self, x: torch.Tensor, mask: Optional[torch.Tensor] = None) -> torch.Tensor:
        """
        前向传播

        参数:
            x: 输入张量 [batch_size, seq_len, input_dim]
            mask: 掩码张量

        返回:
            输出张量 [batch_size, output_dim]
        """
        # 输入投影
        x = self.input_projection(x)  # [batch_size, seq_len, d_model]

        # LSTM层
        lstm_out, _ = self.lstm(x)  # [batch_size, seq_len, lstm_hidden_dim*2]
        lstm_out = self.lstm_projection(lstm_out)  # [batch_size, seq_len, d_model]

        # 残差连接
        x = x + lstm_out

        # 位置编码
        x = self.pos_encoder(x)

        # Transformer编码器层
        for layer in self.transformer_layers:
            x = layer(x, mask)

        # 取最后一个时间步的输出
        x = x[:, -1, :]  # [batch_size, d_model]

        # 输出层
        output = self.output_layer(x)  # [batch_size, output_dim]

        return output

    def get_attention_weights(self, x: torch.Tensor) -> list:
        """
        获取注意力权重（用于可视化）

        参数:
            x: 输入张量 [batch_size, seq_len, input_dim]

        返回:
            每层的注意力权重列表
        """
        attention_weights = []

        # 输入投影
        x = self.input_projection(x)

        # LSTM层
        lstm_out, _ = self.lstm(x)
        lstm_out = self.lstm_projection(lstm_out)
        x = x + lstm_out

        # 位置编码
        x = self.pos_encoder(x)

        # Transformer编码器层
        for layer in self.transformer_layers:
            attn_output, attn_weights = layer.self_attn(x, x, x)
            attention_weights.append(attn_weights.detach().cpu())
            x = layer.norm1(x + layer.dropout1(attn_output))
            ff_output = layer.feed_forward(x)
            x = layer.norm2(x + layer.dropout2(ff_output))

        return attention_weights


class LSTMTransformerConfig:
    """LSTM+Transformer模型配置"""

    def __init__(self,
                 input_dim: int = 121,
                 d_model: int = 256,
                 num_heads: int = 8,
                 num_layers: int = 4,
                 d_ff: int = 1024,
                 lstm_hidden_dim: int = 128,
                 lstm_num_layers: int = 2,
                 dropout: float = 0.1,
                 output_dim: int = 1,
                 seq_len: int = 60):
        """
        初始化模型配置

        参数:
            input_dim: 输入特征维度（默认121个特征）
            d_model: Transformer模型维度
            num_heads: 注意力头数
            num_layers: Transformer层数
            d_ff: 前馈网络隐藏层维度
            lstm_hidden_dim: LSTM隐藏层维度
            lstm_num_layers: LSTM层数
            dropout: Dropout比率
            output_dim: 输出维度（1=涨跌预测）
            seq_len: 序列长度（默认60天）
        """
        self.input_dim = input_dim
        self.d_model = d_model
        self.num_heads = num_heads
        self.num_layers = num_layers
        self.d_ff = d_ff
        self.lstm_hidden_dim = lstm_hidden_dim
        self.lstm_num_layers = lstm_num_layers
        self.dropout = dropout
        self.output_dim = output_dim
        self.seq_len = seq_len

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            'input_dim': self.input_dim,
            'd_model': self.d_model,
            'num_heads': self.num_heads,
            'num_layers': self.num_layers,
            'd_ff': self.d_ff,
            'lstm_hidden_dim': self.lstm_hidden_dim,
            'lstm_num_layers': self.lstm_num_layers,
            'dropout': self.dropout,
            'output_dim': self.output_dim,
            'seq_len': self.seq_len
        }

    @classmethod
    def from_dict(cls, config_dict: dict):
        """从字典创建配置"""
        return cls(**config_dict)


def create_model(config: LSTMTransformerConfig) -> LSTMTransformerModel:
    """
    创建LSTM+Transformer模型

    参数:
        config: 模型配置

    返回:
        模型实例
    """
    model = LSTMTransformerModel(
        input_dim=config.input_dim,
        d_model=config.d_model,
        num_heads=config.num_heads,
        num_layers=config.num_layers,
        d_ff=config.d_ff,
        lstm_hidden_dim=config.lstm_hidden_dim,
        lstm_num_layers=config.lstm_num_layers,
        dropout=config.dropout,
        output_dim=config.output_dim
    )

    return model


if __name__ == '__main__':
    # 测试模型
    logging.basicConfig(level=logging.INFO)

    # 创建配置
    config = LSTMTransformerConfig(
        input_dim=121,
        d_model=256,
        num_heads=8,
        num_layers=4,
        seq_len=60
    )

    # 创建模型
    model = create_model(config)

    # 测试前向传播
    batch_size = 32
    seq_len = 60
    x = torch.randn(batch_size, seq_len, config.input_dim)

    output = model(x)
    print(f"\n输入形状: {x.shape}")
    print(f"输出形状: {output.shape}")
    print(f"模型参数量: {model.count_parameters():,}")
