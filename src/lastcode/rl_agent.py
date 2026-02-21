"""
量化交易系统 - 强化学习智能体模块
实现 DQN (Deep Q-Network) 用于交易决策优化

使用方法:
    from rl_agent import RLTradingAgent
    agent = RLTradingAgent()
    agent.train(price_df)
    action = agent.get_action(state)  # 0=持有, 1=买入, 2=卖出
"""

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.optim as optim
import torch.nn.functional as F
from collections import deque
import random
from pathlib import Path
import json

from config import Config
from utils import logger

DEVICE = torch.device('cuda' if torch.cuda.is_available() else 'cpu')


# ================================================================
#  DQN 网络架构
# ================================================================
class DQNNetwork(nn.Module):
    """深度 Q 网络"""

    def __init__(self, state_dim: int, action_dim: int = 3, hidden_dim: int = 128):
        super().__init__()
        self.fc1 = nn.Linear(state_dim, hidden_dim)
        self.fc2 = nn.Linear(hidden_dim, hidden_dim)
        self.fc3 = nn.Linear(hidden_dim, hidden_dim // 2)
        self.fc4 = nn.Linear(hidden_dim // 2, action_dim)
        self.dropout = nn.Dropout(0.2)

    def forward(self, x):
        x = F.relu(self.fc1(x))
        x = self.dropout(x)
        x = F.relu(self.fc2(x))
        x = self.dropout(x)
        x = F.relu(self.fc3(x))
        return self.fc4(x)


class DuelingDQN(nn.Module):
    """Dueling DQN - 分离状态价值和动作优势"""

    def __init__(self, state_dim: int, action_dim: int = 3, hidden_dim: int = 128):
        super().__init__()
        self.feature = nn.Sequential(
            nn.Linear(state_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU()
        )
        # 状态价值流
        self.value_stream = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, 1)
        )
        # 动作优势流
        self.advantage_stream = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, action_dim)
        )

    def forward(self, x):
        features = self.feature(x)
        value = self.value_stream(features)
        advantage = self.advantage_stream(features)
        # Q(s,a) = V(s) + (A(s,a) - mean(A(s,a)))
        q_values = value + (advantage - advantage.mean(dim=1, keepdim=True))
        return q_values


# ================================================================
#  经验回放缓冲区
# ================================================================
class ReplayBuffer:
    """经验回放缓冲区"""

    def __init__(self, capacity: int = 10000):
        self.buffer = deque(maxlen=capacity)

    def push(self, state, action, reward, next_state, done):
        self.buffer.append((state, action, reward, next_state, done))

    def sample(self, batch_size: int):
        batch = random.sample(self.buffer, batch_size)
        states, actions, rewards, next_states, dones = zip(*batch)
        return (
            torch.FloatTensor(np.array(states)).to(DEVICE),
            torch.LongTensor(actions).to(DEVICE),
            torch.FloatTensor(rewards).to(DEVICE),
            torch.FloatTensor(np.array(next_states)).to(DEVICE),
            torch.FloatTensor(dones).to(DEVICE)
        )

    def __len__(self):
        return len(self.buffer)


# ================================================================
#  交易环境
# ================================================================
class TradingEnvironment:
    """模拟交易环境"""

    def __init__(self, price_df: pd.DataFrame, initial_capital: float = 100000):
        self.df = price_df.reset_index(drop=True)
        self.initial_capital = initial_capital
        self.reset()

    def reset(self):
        self.current_step = 60  # 从第60天开始，确保有足够历史数据
        self.capital = self.initial_capital
        self.position = 0  # 持仓数量
        self.total_profit = 0
        return self._get_state()

    def _get_state(self) -> np.ndarray:
        """构建状态向量"""
        idx = self.current_step
        row = self.df.iloc[idx]

        # 价格特征
        close = row['close']
        open_price = row['open']
        high = row['high']
        low = row['low']
        volume = row['volume']

        # 技术指标
        ma5 = self.df['close'].iloc[idx-5:idx].mean()
        ma10 = self.df['close'].iloc[idx-10:idx].mean()
        ma20 = self.df['close'].iloc[idx-20:idx].mean()

        # 收益率
        ret_1d = (close - self.df['close'].iloc[idx-1]) / self.df['close'].iloc[idx-1]
        ret_5d = (close - self.df['close'].iloc[idx-5]) / self.df['close'].iloc[idx-5]

        # 波动率
        volatility = self.df['close'].iloc[idx-20:idx].pct_change().std()

        # 账户状态
        position_ratio = self.position * close / self.capital if self.capital > 0 else 0

        state = np.array([
            (close - ma5) / ma5,
            (close - ma10) / ma10,
            (close - ma20) / ma20,
            ret_1d,
            ret_5d,
            volatility,
            position_ratio,
            (high - low) / close,
            (close - open_price) / open_price,
            volume / self.df['volume'].iloc[idx-20:idx].mean()
        ])

        return state

    def step(self, action: int):
        """执行动作: 0=持有, 1=买入, 2=卖出"""
        idx = self.current_step
        current_price = self.df['close'].iloc[idx]
        next_price = self.df['close'].iloc[idx + 1] if idx + 1 < len(self.df) else current_price

        reward = 0
        commission = 0.0003  # 手续费

        # 执行动作
        if action == 1:  # 买入
            if self.position == 0 and self.capital > 0:
                buy_amount = self.capital * 0.95  # 保留5%现金
                shares = int(buy_amount / current_price)
                if shares > 0:
                    cost = shares * current_price * (1 + commission)
                    self.capital -= cost
                    self.position = shares

        elif action == 2:  # 卖出
            if self.position > 0:
                sell_value = self.position * current_price * (1 - commission)
                self.capital += sell_value
                profit = sell_value - (self.position * self.df['close'].iloc[idx-1])
                reward = profit / self.initial_capital * 100  # 收益率作为奖励
                self.position = 0

        # 持仓收益
        if self.position > 0:
            holding_return = (next_price - current_price) / current_price
            reward = holding_return * 100

        # 移动到下一步
        self.current_step += 1
        done = self.current_step >= len(self.df) - 1
        next_state = self._get_state() if not done else np.zeros(10)

        # 计算总资产
        total_asset = self.capital + self.position * next_price
        self.total_profit = (total_asset - self.initial_capital) / self.initial_capital

        return next_state, reward, done

    def get_total_return(self):
        """获取总收益率"""
        current_price = self.df['close'].iloc[self.current_step]
        total_asset = self.capital + self.position * current_price
        return (total_asset - self.initial_capital) / self.initial_capital


# ================================================================
#  强化学习智能体
# ================================================================
class RLTradingAgent:
    """强化学习交易智能体"""

    def __init__(self, state_dim: int = 10, action_dim: int = 3, use_dueling: bool = True):
        self.state_dim = state_dim
        self.action_dim = action_dim
        self.use_dueling = use_dueling

        # 网络
        if use_dueling:
            self.policy_net = DuelingDQN(state_dim, action_dim).to(DEVICE)
            self.target_net = DuelingDQN(state_dim, action_dim).to(DEVICE)
        else:
            self.policy_net = DQNNetwork(state_dim, action_dim).to(DEVICE)
            self.target_net = DQNNetwork(state_dim, action_dim).to(DEVICE)

        self.target_net.load_state_dict(self.policy_net.state_dict())
        self.target_net.eval()

        # 超参数
        self.gamma = 0.99  # 折扣因子
        self.epsilon = 1.0  # 探索率
        self.epsilon_min = 0.01
        self.epsilon_decay = 0.995
        self.learning_rate = 0.001
        self.batch_size = 64
        self.target_update_freq = 10

        self.optimizer = optim.Adam(self.policy_net.parameters(), lr=self.learning_rate)
        self.memory = ReplayBuffer(capacity=10000)
        self.save_dir = Path(Config.DEEP_LEARNING['model_save_dir']) / 'rl'
        self.save_dir.mkdir(parents=True, exist_ok=True)

        logger.info(f"RLTradingAgent 初始化完成 (Dueling={use_dueling}, Device={DEVICE})")

    def get_action(self, state: np.ndarray, training: bool = True) -> int:
        """选择动作 (epsilon-greedy)"""
        if training and random.random() < self.epsilon:
            return random.randint(0, self.action_dim - 1)

        with torch.no_grad():
            state_tensor = torch.FloatTensor(state).unsqueeze(0).to(DEVICE)
            q_values = self.policy_net(state_tensor)
            return q_values.argmax().item()

    def train_step(self):
        """训练一步"""
        if len(self.memory) < self.batch_size:
            return 0

        states, actions, rewards, next_states, dones = self.memory.sample(self.batch_size)

        # 当前 Q 值
        current_q = self.policy_net(states).gather(1, actions.unsqueeze(1)).squeeze()

        # 目标 Q 值 (Double DQN)
        with torch.no_grad():
            next_actions = self.policy_net(next_states).argmax(1)
            next_q = self.target_net(next_states).gather(1, next_actions.unsqueeze(1)).squeeze()
            target_q = rewards + self.gamma * next_q * (1 - dones)

        # 损失和优化
        loss = F.smooth_l1_loss(current_q, target_q)
        self.optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(self.policy_net.parameters(), 1.0)
        self.optimizer.step()

        return loss.item()

    def train(self, price_df: pd.DataFrame, episodes: int = 100):
        """训练智能体"""
        logger.info(f"开始强化学习训练 ({episodes} 轮)")
        env = TradingEnvironment(price_df)

        episode_rewards = []
        episode_returns = []

        for episode in range(episodes):
            state = env.reset()
            total_reward = 0
            losses = []

            while True:
                action = self.get_action(state, training=True)
                next_state, reward, done = env.step(action)

                self.memory.push(state, action, reward, next_state, float(done))
                total_reward += reward

                loss = self.train_step()
                if loss > 0:
                    losses.append(loss)

                state = next_state
                if done:
                    break

            # 更新目标网络
            if episode % self.target_update_freq == 0:
                self.target_net.load_state_dict(self.policy_net.state_dict())

            # 衰减探索率
            self.epsilon = max(self.epsilon_min, self.epsilon * self.epsilon_decay)

            total_return = env.get_total_return()
            episode_rewards.append(total_reward)
            episode_returns.append(total_return)

            if (episode + 1) % 10 == 0:
                avg_reward = np.mean(episode_rewards[-10:])
                avg_return = np.mean(episode_returns[-10:])
                avg_loss = np.mean(losses) if losses else 0
                logger.info(f"Episode {episode+1}/{episodes} | "
                          f"Reward: {avg_reward:.2f} | "
                          f"Return: {avg_return*100:.2f}% | "
                          f"Loss: {avg_loss:.4f} | "
                          f"Epsilon: {self.epsilon:.3f}")

        # 保存模型
        self.save()

        return {
            'episode_rewards': episode_rewards,
            'episode_returns': episode_returns,
            'final_epsilon': self.epsilon
        }

    def save(self, path=None):
        """保存模型

        Args:
            path: 可选的保存路径，如果不提供则使用默认的 self.save_dir
        """
        if path is not None:
            save_dir = Path(path)
        else:
            save_dir = self.save_dir

        save_dir.mkdir(parents=True, exist_ok=True)
        torch.save(self.policy_net.state_dict(), save_dir / 'policy_net.pt')
        torch.save(self.target_net.state_dict(), save_dir / 'target_net.pt')

        meta = {
            'state_dim': self.state_dim,
            'action_dim': self.action_dim,
            'use_dueling': self.use_dueling,
            'epsilon': self.epsilon
        }
        with open(save_dir / 'meta.json', 'w') as f:
            json.dump(meta, f, indent=2)

        logger.info(f"RL 模型已保存到 {save_dir}")

    def load(self):
        """加载模型"""
        meta_path = self.save_dir / 'meta.json'
        if not meta_path.exists():
            logger.warning("未找到已保存的 RL 模型")
            return False

        with open(meta_path, 'r') as f:
            meta = json.load(f)

        self.epsilon = meta['epsilon']
        self.policy_net.load_state_dict(
            torch.load(self.save_dir / 'policy_net.pt', map_location=DEVICE, weights_only=True)
        )
        self.target_net.load_state_dict(
            torch.load(self.save_dir / 'target_net.pt', map_location=DEVICE, weights_only=True)
        )

        logger.info("RL 模型加载成功")
        return True

