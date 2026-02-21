"""
量化交易系统 - 高级注意力机制模块
实现多种注意力机制用于时序特征提取

包含:
1. Multi-Head Self-Attention (多头自注意力)
2. Cross-Attention (交叉注意力)
3. Temporal Attention (时间注意力)
4. Channel Attention (通道注意力)
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import math


class MultiHeadSelfAttention(nn.Module):
    """多头自注意力机制"""

    def __init__(self, d_model: int, num_heads: int = 8, dropout: float = 0.1):
        super().__init__()
        assert d_model % num_heads == 0
        self.d_model = d_model
        self.num_heads = num_heads
        self.d_k = d_model // num_heads

        self.W_q = nn.Linear(d_model, d_model)
        self.W_k = nn.Linear(d_model, d_model)
        self.W_v = nn.Linear(d_model, d_model)
        self.W_o = nn.Linear(d_model, d_model)

        self.dropout = nn.Dropout(dropout)
        self.layer_norm = nn.LayerNorm(d_model)

    def forward(self, x, mask=None):
        """
        x: (batch, seq_len, d_model)
        """
        batch_size, seq_len, _ = x.size()
        residual = x

        # Linear projections
        Q = self.W_q(x).view(batch_size, seq_len, self.num_heads, self.d_k).transpose(1, 2)
        K = self.W_k(x).view(batch_size, seq_len, self.num_heads, self.d_k).transpose(1, 2)
        V = self.W_v(x).view(batch_size, seq_len, self.num_heads, self.d_k).transpose(1, 2)

        # Scaled dot-product attention
        scores = torch.matmul(Q, K.transpose(-2, -1)) / math.sqrt(self.d_k)

        if mask is not None:
            scores = scores.masked_fill(mask == 0, -1e9)

        attn_weights = F.softmax(scores, dim=-1)
        attn_weights = self.dropout(attn_weights)

        context = torch.matmul(attn_weights, V)
        context = context.transpose(1, 2).contiguous().view(batch_size, seq_len, self.d_model)

        output = self.W_o(context)
        output = self.dropout(output)
        output = self.layer_norm(output + residual)

        return output, attn_weights


class CrossAttention(nn.Module):
    """交叉注意力 - 用于融合不同来源的特征"""

    def __init__(self, d_model: int, num_heads: int = 4, dropout: float = 0.1):
        super().__init__()
        assert d_model % num_heads == 0
        self.d_model = d_model
        self.num_heads = num_heads
        self.d_k = d_model // num_heads

        self.W_q = nn.Linear(d_model, d_model)
        self.W_k = nn.Linear(d_model, d_model)
        self.W_v = nn.Linear(d_model, d_model)
        self.W_o = nn.Linear(d_model, d_model)

        self.dropout = nn.Dropout(dropout)
        self.layer_norm = nn.LayerNorm(d_model)

    def forward(self, query, key_value):
        """
        query: (batch, seq_len_q, d_model) - 查询序列
        key_value: (batch, seq_len_kv, d_model) - 键值序列
        """
        batch_size = query.size(0)
        seq_len_q = query.size(1)
        seq_len_kv = key_value.size(1)
        residual = query

        Q = self.W_q(query).view(batch_size, seq_len_q, self.num_heads, self.d_k).transpose(1, 2)
        K = self.W_k(key_value).view(batch_size, seq_len_kv, self.num_heads, self.d_k).transpose(1, 2)
        V = self.W_v(key_value).view(batch_size, seq_len_kv, self.num_heads, self.d_k).transpose(1, 2)

        scores = torch.matmul(Q, K.transpose(-2, -1)) / math.sqrt(self.d_k)
        attn_weights = F.softmax(scores, dim=-1)
        attn_weights = self.dropout(attn_weights)

        context = torch.matmul(attn_weights, V)
        context = context.transpose(1, 2).contiguous().view(batch_size, seq_len_q, self.d_model)

        output = self.W_o(context)
        output = self.dropout(output)
        output = self.layer_norm(output + residual)

        return output, attn_weights


class TemporalAttention(nn.Module):
    """时间注意力 - 学习不同时间步的重要性"""

    def __init__(self, hidden_dim: int):
        super().__init__()
        self.attention = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.Tanh(),
            nn.Linear(hidden_dim // 2, 1)
        )

    def forward(self, x):
        """
        x: (batch, seq_len, hidden_dim)
        返回: (batch, hidden_dim) - 加权后的特征向量
        """
        # 计算注意力分数
        attn_scores = self.attention(x)  # (batch, seq_len, 1)
        attn_weights = F.softmax(attn_scores, dim=1)  # (batch, seq_len, 1)

        # 加权求和
        weighted = x * attn_weights  # (batch, seq_len, hidden_dim)
        output = weighted.sum(dim=1)  # (batch, hidden_dim)

        return output, attn_weights.squeeze(-1)


class ChannelAttention(nn.Module):
    """通道注意力 - 学习不同特征通道的重要性 (类似 SENet)"""

    def __init__(self, num_channels: int, reduction: int = 4):
        super().__init__()
        self.avg_pool = nn.AdaptiveAvgPool1d(1)
        self.max_pool = nn.AdaptiveMaxPool1d(1)

        self.fc = nn.Sequential(
            nn.Linear(num_channels, num_channels // reduction, bias=False),
            nn.ReLU(),
            nn.Linear(num_channels // reduction, num_channels, bias=False)
        )
        self.sigmoid = nn.Sigmoid()

    def forward(self, x):
        """
        x: (batch, seq_len, num_channels)
        """
        batch, seq_len, channels = x.size()

        # 转置以适应池化层
        x_t = x.transpose(1, 2)  # (batch, channels, seq_len)

        # 平均池化和最大池化
        avg_out = self.avg_pool(x_t).squeeze(-1)  # (batch, channels)
        max_out = self.max_pool(x_t).squeeze(-1)  # (batch, channels)

        # 通过全连接层
        avg_out = self.fc(avg_out)
        max_out = self.fc(max_out)

        # 融合并激活
        attn_weights = self.sigmoid(avg_out + max_out)  # (batch, channels)

        # 应用注意力权重
        output = x * attn_weights.unsqueeze(1)  # (batch, seq_len, channels)

        return output, attn_weights


class DualAttentionBlock(nn.Module):
    """双重注意力块 - 结合时间注意力和通道注意力"""

    def __init__(self, seq_len: int, num_channels: int):
        super().__init__()
        self.temporal_attn = TemporalAttention(num_channels)
        self.channel_attn = ChannelAttention(num_channels)
        self.layer_norm = nn.LayerNorm(num_channels)

    def forward(self, x):
        """
        x: (batch, seq_len, num_channels)
        """
        # 通道注意力
        x_channel, channel_weights = self.channel_attn(x)
        x_channel = self.layer_norm(x_channel)

        # 时间注意力
        x_temporal, temporal_weights = self.temporal_attn(x_channel)

        return x_temporal, (temporal_weights, channel_weights)


class AttentionLSTM(nn.Module):
    """带注意力机制的 LSTM"""

    def __init__(self, input_size: int, hidden_size: int, num_layers: int = 2,
                 dropout: float = 0.3, use_dual_attention: bool = True):
        super().__init__()
        self.hidden_size = hidden_size
        self.use_dual_attention = use_dual_attention

        self.lstm = nn.LSTM(
            input_size, hidden_size, num_layers,
            batch_first=True, dropout=dropout if num_layers > 1 else 0
        )

        if use_dual_attention:
            self.attention = DualAttentionBlock(seq_len=30, num_channels=hidden_size)
        else:
            self.attention = TemporalAttention(hidden_size)

        self.fc = nn.Linear(hidden_size, 2)  # 二分类: 涨/跌

    def forward(self, x):
        """
        x: (batch, seq_len, input_size)
        """
        # LSTM 编码
        lstm_out, _ = self.lstm(x)  # (batch, seq_len, hidden_size)

        # 注意力机制
        if self.use_dual_attention:
            attn_out, attn_weights = self.attention(lstm_out)
        else:
            attn_out, attn_weights = self.attention(lstm_out)

        # 分类
        logits = self.fc(attn_out)

        return logits, attn_weights


class AttentionEnhancedLSTM(nn.Module):
    """注意力增强的 LSTM - 用于测试和实际应用"""

    def __init__(self, input_size: int, hidden_size: int, num_layers: int = 2,
                 num_classes: int = 2, dropout: float = 0.3):
        super().__init__()
        self.hidden_size = hidden_size

        self.lstm = nn.LSTM(
            input_size, hidden_size, num_layers,
            batch_first=True, dropout=dropout if num_layers > 1 else 0
        )

        self.temporal_attn = TemporalAttention(hidden_size)
        self.fc = nn.Linear(hidden_size, num_classes)

    def forward(self, x):
        """
        x: (batch, seq_len, input_size)
        """
        lstm_out, _ = self.lstm(x)
        attn_out, attn_weights = self.temporal_attn(lstm_out)
        logits = self.fc(attn_out)
        return logits


class HybridAttentionModel(nn.Module):
    """混合注意力模型 - 结合多种注意力机制"""

    def __init__(self, input_size: int, hidden_size: int, num_classes: int = 2,
                 dropout: float = 0.3):
        super().__init__()
        self.hidden_size = hidden_size

        self.lstm = nn.LSTM(input_size, hidden_size, 2, batch_first=True, dropout=dropout)
        self.dual_attn = DualAttentionBlock(seq_len=30, num_channels=hidden_size)
        self.fc = nn.Linear(hidden_size, num_classes)

    def forward(self, x):
        """
        x: (batch, seq_len, input_size)
        """
        lstm_out, _ = self.lstm(x)
        attn_out, attn_weights = self.dual_attn(lstm_out)
        logits = self.fc(attn_out)
        return logits


class TransformerWithCrossAttention(nn.Module):
    """带交叉注意力的 Transformer - 融合多源特征"""

    def __init__(self, input_size: int, d_model: int = 64, num_heads: int = 4,
                 num_layers: int = 2, dropout: float = 0.1):
        super().__init__()
        self.input_proj = nn.Linear(input_size, d_model)

        # 自注意力层
        self.self_attn_layers = nn.ModuleList([
            MultiHeadSelfAttention(d_model, num_heads, dropout)
            for _ in range(num_layers)
        ])

        # 交叉注意力层 (可选)
        self.cross_attn = CrossAttention(d_model, num_heads, dropout)

        # 前馈网络
        self.ffn = nn.Sequential(
            nn.Linear(d_model, d_model * 4),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(d_model * 4, d_model),
            nn.Dropout(dropout)
        )
        self.layer_norm = nn.LayerNorm(d_model)

        # 输出层
        self.fc = nn.Linear(d_model, 2)

    def forward(self, x, external_features=None):
        """
        x: (batch, seq_len, input_size) - 主要特征
        external_features: (batch, seq_len_ext, input_size) - 外部特征 (可选)
        """
        # 投影到 d_model 维度
        x = self.input_proj(x)

        # 多层自注意力
        for self_attn in self.self_attn_layers:
            x, _ = self_attn(x)

        # 交叉注意力 (如果有外部特征)
        if external_features is not None:
            external_features = self.input_proj(external_features)
            x, _ = self.cross_attn(x, external_features)

        # 前馈网络
        x = self.layer_norm(x + self.ffn(x))

        # 全局平均池化
        x = x.mean(dim=1)

        # 分类
        logits = self.fc(x)

        return logits
