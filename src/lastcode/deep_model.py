"""
量化交易系统 - 深度学习模型模块
基于 PyTorch 实现 LSTM / Transformer / LSTM+Attention 三种模型
用于 A 股 ETF 涨跌方向预测

使用方法:
    from deep_model import DeepModelManager
    mgr = DeepModelManager()
    mgr.prepare_features(price_df)
    mgr.train()
    signals = mgr.predict(price_df)
"""

import os
import json
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import Dataset, DataLoader
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, roc_auc_score, f1_score
from datetime import datetime
from pathlib import Path
import math
import warnings
import copy

from config import Config
from utils import logger

warnings.filterwarnings('ignore')

DL_CFG = Config.DEEP_LEARNING
DEVICE = torch.device('cuda' if torch.cuda.is_available() else 'cpu')


# ================================================================
#  特征工程
# ================================================================
class FeatureEngineer:
    """从 OHLCV 数据构建深度学习所需的技术特征"""

    @staticmethod
    def build(df: pd.DataFrame) -> pd.DataFrame:
        """输入原始 OHLCV DataFrame，返回带全部特征列的 DataFrame"""
        d = df.copy()
        c = d['close']

        # 收益率
        d['returns'] = c.pct_change()
        d['log_returns'] = np.log(c / c.shift(1))

        # 均线
        for w in [5, 10, 20, 60]:
            d[f'ma_{w}'] = c.rolling(w).mean() / c - 1  # 归一化为偏离度

        # RSI
        delta = c.diff()
        gain = delta.where(delta > 0, 0).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs = gain / loss.replace(0, np.nan)
        d['rsi_14'] = 100 - (100 / (1 + rs))

        # MACD
        ema12 = c.ewm(span=12).mean()
        ema26 = c.ewm(span=26).mean()
        d['macd'] = ema12 - ema26
        d['macd_signal'] = d['macd'].ewm(span=9).mean()
        d['macd_hist'] = d['macd'] - d['macd_signal']

        # 布林带
        ma20 = c.rolling(20).mean()
        std20 = c.rolling(20).std()
        d['bb_upper'] = (ma20 + 2 * std20 - c) / c
        d['bb_lower'] = (c - ma20 + 2 * std20) / c
        d['bb_width'] = 4 * std20 / ma20

        # ATR
        h, l = d['high'], d['low']
        tr = pd.concat([h - l, (h - c.shift(1)).abs(), (l - c.shift(1)).abs()], axis=1).max(axis=1)
        d['atr_14'] = tr.rolling(14).mean() / c

        # 量比
        if 'volume' in d.columns:
            d['volume_ratio'] = d['volume'] / d['volume'].rolling(5).mean()
        else:
            d['volume_ratio'] = 1.0

        # 价格位置 (当前价在近20日高低区间中的位置)
        h20 = h.rolling(20).max()
        l20 = l.rolling(20).min()
        d['price_position'] = (c - l20) / (h20 - l20 + 1e-8)

        d.dropna(inplace=True)
        return d


# ================================================================
#  PyTorch Dataset
# ================================================================
class SequenceDataset(Dataset):
    """将特征矩阵切成固定长度序列"""

    def __init__(self, X: np.ndarray, y: np.ndarray, seq_len: int):
        self.seq_len = seq_len
        self.X = torch.FloatTensor(X)
        self.y = torch.FloatTensor(y)

    def __len__(self):
        return len(self.X) - self.seq_len

    def __getitem__(self, idx):
        x_seq = self.X[idx: idx + self.seq_len]
        label = self.y[idx + self.seq_len]
        return x_seq, label


# ================================================================
#  模型定义
# ================================================================
class LSTMModel(nn.Module):
    """双层 LSTM + 全连接"""

    def __init__(self, input_size, hidden_size=128, num_layers=2, dropout=0.3):
        super().__init__()
        self.lstm = nn.LSTM(input_size, hidden_size, num_layers,
                            batch_first=True, dropout=dropout if num_layers > 1 else 0)
        self.dropout = nn.Dropout(dropout)
        self.fc = nn.Sequential(
            nn.Linear(hidden_size, 64),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(64, 1),
        )

    def forward(self, x):
        out, _ = self.lstm(x)
        out = self.dropout(out[:, -1, :])  # 取最后时间步
        return self.fc(out).squeeze(-1)


class PositionalEncoding(nn.Module):
    """正弦位置编码"""

    def __init__(self, d_model, max_len=500, dropout=0.1):
        super().__init__()
        self.dropout = nn.Dropout(dropout)
        pe = torch.zeros(max_len, d_model)
        pos = torch.arange(0, max_len).unsqueeze(1).float()
        div = torch.exp(torch.arange(0, d_model, 2).float() * (-math.log(10000.0) / d_model))
        pe[:, 0::2] = torch.sin(pos * div)
        pe[:, 1::2] = torch.cos(pos * div)
        self.register_buffer('pe', pe.unsqueeze(0))

    def forward(self, x):
        x = x + self.pe[:, :x.size(1)]
        return self.dropout(x)


class TransformerModel(nn.Module):
    """Transformer 编码器 + 全连接"""

    def __init__(self, input_size, d_model=64, nhead=4, num_layers=2,
                 dim_feedforward=256, dropout=0.1):
        super().__init__()
        self.input_proj = nn.Linear(input_size, d_model)
        self.pos_enc = PositionalEncoding(d_model, dropout=dropout)
        encoder_layer = nn.TransformerEncoderLayer(
            d_model=d_model, nhead=nhead,
            dim_feedforward=dim_feedforward, dropout=dropout,
            batch_first=True)
        self.encoder = nn.TransformerEncoder(encoder_layer, num_layers=num_layers)
        self.fc = nn.Sequential(
            nn.Linear(d_model, 64),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(64, 1),
        )

    def forward(self, x):
        x = self.input_proj(x)
        x = self.pos_enc(x)
        x = self.encoder(x)
        x = x.mean(dim=1)  # 全局平均池化
        return self.fc(x).squeeze(-1)


class LSTMAttentionModel(nn.Module):
    """LSTM + 自注意力机制"""

    def __init__(self, input_size, hidden_size=128, num_layers=2,
                 nhead=4, dropout=0.2):
        super().__init__()
        self.lstm = nn.LSTM(input_size, hidden_size, num_layers,
                            batch_first=True, dropout=dropout if num_layers > 1 else 0)
        self.attention = nn.MultiheadAttention(hidden_size, nhead,
                                               dropout=dropout, batch_first=True)
        self.norm = nn.LayerNorm(hidden_size)
        self.fc = nn.Sequential(
            nn.Linear(hidden_size, 64),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(64, 1),
        )

    def forward(self, x):
        lstm_out, _ = self.lstm(x)
        attn_out, _ = self.attention(lstm_out, lstm_out, lstm_out)
        out = self.norm(lstm_out + attn_out)
        out = out[:, -1, :]
        return self.fc(out).squeeze(-1)


# ================================================================
#  模型工厂
# ================================================================
def build_model(model_type: str, input_size: int) -> nn.Module:
    """根据类型创建模型"""
    cfg_lstm = DL_CFG['lstm']
    cfg_tf = DL_CFG['transformer']

    if model_type == 'lstm':
        return LSTMModel(input_size, cfg_lstm['hidden_size'],
                         cfg_lstm['num_layers'], cfg_lstm['dropout'])
    elif model_type == 'transformer':
        return TransformerModel(input_size, cfg_tf['d_model'], cfg_tf['nhead'],
                                cfg_tf['num_layers'], cfg_tf['dim_feedforward'],
                                cfg_tf['dropout'])
    elif model_type == 'lstm_attention':
        return LSTMAttentionModel(input_size, cfg_lstm['hidden_size'],
                                   cfg_lstm['num_layers'], dropout=0.2)
    else:
        raise ValueError(f"未知模型类型: {model_type}")


# ================================================================
#  DeepModelManager - 训练 / 评估 / 预测 管理器
# ================================================================
class DeepModelManager:
    """深度学习模型管理器：特征构建、训练、评估、预测、保存/加载"""

    def __init__(self):
        self.feature_cols = DL_CFG['features']
        self.seq_len = DL_CFG['sequence_length']
        self.scaler = StandardScaler()
        self.models = {}          # name -> nn.Module
        self.train_metrics = {}   # name -> dict
        self.save_dir = Path(DL_CFG['model_save_dir'])
        self.save_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"DeepModelManager 初始化, 设备: {DEVICE}")

    # ---------- 特征准备 ----------
    def prepare_features(self, price_df: pd.DataFrame):
        """从原始 OHLCV 构建特征并拆分训练/验证/测试集"""
        feat_df = FeatureEngineer.build(price_df)

        # 选取可用特征列
        available = [c for c in self.feature_cols if c in feat_df.columns]
        if len(available) < 5:
            logger.warning(f"可用特征仅 {len(available)} 个，使用全部数值列")
            available = [c for c in feat_df.select_dtypes(include=[np.number]).columns
                         if c not in ['open', 'high', 'low', 'close', 'volume']]
        self.feature_cols_actual = available
        logger.info(f"使用 {len(available)} 个特征: {available[:8]}...")

        X = feat_df[available].values
        # 标签: 下一日收益率 > 0 为 1，否则 0
        y = (feat_df['close'].shift(-DL_CFG['prediction_horizon']) / feat_df['close'] - 1 > 0
             ).astype(float).values
        # 去掉最后 prediction_horizon 行
        X = X[:-DL_CFG['prediction_horizon']]
        y = y[:-DL_CFG['prediction_horizon']]

        # 按时间顺序拆分（先拆分再标准化，避免数据泄露）
        tcfg = DL_CFG['training']
        n = len(X)
        n_train = int(n * tcfg['train_ratio'])
        n_val = int(n * tcfg['val_ratio'])

        X_train_raw = X[:n_train]
        X_val_raw = X[n_train:n_train + n_val]
        X_test_raw = X[n_train + n_val:]

        # 标准化（只在训练集上fit）
        self.X_train_scaled = self.scaler.fit_transform(X_train_raw)
        self.X_val_scaled = self.scaler.transform(X_val_raw)
        self.X_test_scaled = self.scaler.transform(X_test_raw)

        # 保持原有属性名以兼容现有代码
        self.X_train = self.X_train_scaled
        self.X_val = self.X_val_scaled
        self.X_test = self.X_test_scaled

        self.y_train = y[:n_train]
        self.y_val = y[n_train:n_train + n_val]
        self.y_test = y[n_train + n_val:]

        logger.info(f"数据集: 训练={len(self.X_train)}, 验证={len(self.X_val)}, 测试={len(self.X_test)}")
        return self

    # ---------- 训练单个模型 ----------
    def _train_one(self, model_name: str) -> dict:
        """训练单个模型，返回评估指标"""
        tcfg = DL_CFG['training']
        input_size = self.X_train.shape[1]
        model = build_model(model_name, input_size).to(DEVICE)

        train_ds = SequenceDataset(self.X_train, self.y_train, self.seq_len)
        val_ds = SequenceDataset(self.X_val, self.y_val, self.seq_len)
        train_loader = DataLoader(train_ds, batch_size=tcfg['batch_size'], shuffle=False)
        val_loader = DataLoader(val_ds, batch_size=tcfg['batch_size'], shuffle=False)

        optimizer = torch.optim.Adam(model.parameters(),
                                     lr=tcfg['learning_rate'],
                                     weight_decay=tcfg['weight_decay'])
        scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
            optimizer, patience=tcfg['lr_scheduler_patience'],
            factor=tcfg['lr_scheduler_factor'])
        criterion = nn.BCEWithLogitsLoss()

        best_val_loss = float('inf')
        best_state = None
        patience_counter = 0

        logger.info(f"--- 训练 {model_name} (epochs={tcfg['epochs']}) ---")

        for epoch in range(tcfg['epochs']):
            # 训练
            model.train()
            train_loss = 0
            for xb, yb in train_loader:
                xb, yb = xb.to(DEVICE), yb.to(DEVICE)
                optimizer.zero_grad()
                logits = model(xb)
                loss = criterion(logits, yb)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                optimizer.step()
                train_loss += loss.item() * len(xb)
            train_loss /= max(len(train_ds), 1)

            # 验证
            model.eval()
            val_loss = 0
            with torch.no_grad():
                for xb, yb in val_loader:
                    xb, yb = xb.to(DEVICE), yb.to(DEVICE)
                    logits = model(xb)
                    val_loss += criterion(logits, yb).item() * len(xb)
            val_loss /= max(len(val_ds), 1)
            scheduler.step(val_loss)

            if (epoch + 1) % 10 == 0 or epoch == 0:
                lr = optimizer.param_groups[0]['lr']
                logger.info(f"  Epoch {epoch+1:3d}  train_loss={train_loss:.4f}  "
                            f"val_loss={val_loss:.4f}  lr={lr:.6f}")

            # Early stopping
            if val_loss < best_val_loss:
                best_val_loss = val_loss
                best_state = copy.deepcopy(model.state_dict())
                patience_counter = 0
            else:
                patience_counter += 1
                if patience_counter >= tcfg['early_stopping_patience']:
                    logger.info(f"  Early stopping at epoch {epoch+1}")
                    break

        # 恢复最佳权重
        if best_state:
            model.load_state_dict(best_state)
        self.models[model_name] = model

        # 测试集评估
        metrics = self._evaluate(model, model_name)
        self.train_metrics[model_name] = metrics
        return metrics

    # ---------- 评估 ----------
    def _evaluate(self, model: nn.Module, name: str) -> dict:
        """在测试集上评估模型"""
        test_ds = SequenceDataset(self.X_test, self.y_test, self.seq_len)
        loader = DataLoader(test_ds, batch_size=128, shuffle=False)

        model.eval()
        all_probs, all_labels = [], []
        with torch.no_grad():
            for xb, yb in loader:
                xb = xb.to(DEVICE)
                logits = model(xb)
                probs = torch.sigmoid(logits).cpu().numpy()
                all_probs.extend(probs)
                all_labels.extend(yb.numpy())

        all_probs = np.array(all_probs)
        all_labels = np.array(all_labels)
        preds = (all_probs > 0.5).astype(int)

        acc = accuracy_score(all_labels, preds)
        try:
            auc = roc_auc_score(all_labels, all_probs)
        except ValueError:
            auc = 0.5
        f1 = f1_score(all_labels, preds, zero_division=0)

        metrics = {'accuracy': acc, 'auc': auc, 'f1': f1}
        logger.info(f"  [{name}] 测试集: acc={acc:.4f}  auc={auc:.4f}  f1={f1:.4f}")
        return metrics

    # ---------- 训练全部模型 ----------
    def train(self, model_types: list = None):
        """训练指定的模型列表"""
        if model_types is None:
            cfg_type = DL_CFG['model_type']
            if cfg_type == 'ensemble':
                model_types = DL_CFG['ensemble']['models']
            else:
                model_types = [cfg_type]

        logger.info(f"开始训练 {len(model_types)} 个模型: {model_types}")
        results = {}
        for mt in model_types:
            try:
                results[mt] = self._train_one(mt)
            except Exception as e:
                logger.error(f"训练 {mt} 失败: {e}")
                results[mt] = {'accuracy': 0, 'auc': 0.5, 'f1': 0}
        return results

    # ---------- 预测 ----------
    def predict(self, price_df: pd.DataFrame) -> pd.DataFrame:
        """对新数据生成预测信号，返回带 signal 列的 DataFrame"""
        feat_df = FeatureEngineer.build(price_df)
        available = [c for c in self.feature_cols_actual if c in feat_df.columns]
        X = self.scaler.transform(feat_df[available].values)

        ensemble_cfg = DL_CFG['ensemble']
        weights = ensemble_cfg.get('weights', [1.0] * len(self.models))
        weight_map = {}
        model_names = ensemble_cfg.get('models', list(self.models.keys()))
        for i, name in enumerate(model_names):
            if name in self.models:
                weight_map[name] = weights[i] if i < len(weights) else 1.0

        # 对每个模型做预测
        all_probs = {}
        for name, model in self.models.items():
            model.eval()
            probs = np.full(len(X), 0.5)
            with torch.no_grad():
                for i in range(self.seq_len, len(X)):
                    seq = torch.FloatTensor(X[i - self.seq_len:i]).unsqueeze(0).to(DEVICE)
                    logit = model(seq)
                    probs[i] = torch.sigmoid(logit).item()
            all_probs[name] = probs

        # 加权集成
        final_probs = np.zeros(len(X))
        total_w = 0
        for name, probs in all_probs.items():
            w = weight_map.get(name, 1.0)
            final_probs += probs * w
            total_w += w
        final_probs /= max(total_w, 1e-8)

        # 生成信号: >0.55 买入, <0.45 卖出, 其余持有
        signals = np.zeros(len(feat_df))
        signals[final_probs > 0.55] = 1
        signals[final_probs < 0.45] = -1

        result = feat_df.copy()
        result['dl_prob'] = 0.5
        result.iloc[: len(final_probs), result.columns.get_loc('dl_prob')] = final_probs
        result['dl_signal'] = 0
        result.iloc[: len(signals), result.columns.get_loc('dl_signal')] = signals.astype(int)
        return result

    # ---------- 保存 / 加载 ----------
    def save_models(self):
        """保存所有模型和 scaler"""
        import pickle
        for name, model in self.models.items():
            path = self.save_dir / f"{name}.pt"
            torch.save(model.state_dict(), path)
        # scaler
        with open(self.save_dir / 'scaler.pkl', 'wb') as f:
            pickle.dump(self.scaler, f)
        # 元信息
        meta = {
            'feature_cols': self.feature_cols_actual,
            'seq_len': self.seq_len,
            'models': list(self.models.keys()),
            'metrics': {k: {mk: round(mv, 4) for mk, mv in v.items()}
                        for k, v in self.train_metrics.items()},
            'saved_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        }
        with open(self.save_dir / 'meta.json', 'w', encoding='utf-8') as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)
        logger.info(f"模型已保存到 {self.save_dir}")

    def load_models(self):
        """加载已保存的模型"""
        import pickle
        meta_path = self.save_dir / 'meta.json'
        if not meta_path.exists():
            logger.warning("未找到已保存的模型")
            return False
        with open(meta_path, 'r', encoding='utf-8') as f:
            meta = json.load(f)
        self.feature_cols_actual = meta['feature_cols']
        self.seq_len = meta['seq_len']
        with open(self.save_dir / 'scaler.pkl', 'rb') as f:
            self.scaler = pickle.load(f)
        input_size = len(self.feature_cols_actual)
        for name in meta['models']:
            model = build_model(name, input_size).to(DEVICE)
            model.load_state_dict(torch.load(self.save_dir / f"{name}.pt",
                                             map_location=DEVICE, weights_only=True))
            model.eval()
            self.models[name] = model
        self.train_metrics = meta.get('metrics', {})
        logger.info(f"已加载 {len(self.models)} 个模型: {list(self.models.keys())}")
        return True
