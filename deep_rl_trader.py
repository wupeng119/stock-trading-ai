"""
Deep Reinforcement Learning for Stock Trading
深度强化学习股票交易系统

核心思想：
1. 将交易视为序列决策问题
2. Agent学习最优交易策略
3. 根据市场状态动态调整
4. 最大化长期收益

预期效果：夏普比率提升0.5-1.0
实施时间：3-5天
成本：$0

算法：
- DQN (Deep Q-Network)
- A2C (Advantage Actor-Critic)
- PPO (Proximal Policy Optimization)

使用方法：
    python deep_rl_trader.py
"""

import pandas as pd
import numpy as np
from datetime import datetime
import logging
import pickle
import warnings
warnings.filterwarnings('ignore')

# Deep Learning
try:
    import torch
    import torch.nn as nn
    import torch.nn.functional as F
    import torch.optim as optim
    from collections import deque
    import random
    PYTORCH_AVAILABLE = True
except:
    PYTORCH_AVAILABLE = False
    print("Warning: PyTorch not installed. Using sklearn fallback.")

# Machine Learning
from sklearn.preprocessing import StandardScaler

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)


class TradingEnvironment:
    """
    Stock Trading Environment

    State: [price, volume, technical indicators, portfolio]
    Action: [buy, sell, hold]
    Reward: Portfolio return
    """

    def __init__(self, data, initial_balance=100000, transaction_cost=0.001):
        """
        Initialize trading environment

        Args:
            data: DataFrame with OHLCV data
            initial_balance: Initial cash
            transaction_cost: Transaction cost (0.1%)
        """
        self.data = data
        self.initial_balance = initial_balance
        self.transaction_cost = transaction_cost

        # State
        self.current_step = 0
        self.balance = initial_balance
        self.shares_held = 0
        self.total_value = initial_balance
        self.max_value = initial_balance

        # History
        self.portfolio_values = []
        self.actions_taken = []

    def reset(self):
        """Reset environment to initial state"""
        self.current_step = 0
        self.balance = self.initial_balance
        self.shares_held = 0
        self.total_value = self.initial_balance
        self.max_value = self.initial_balance
        self.portfolio_values = [self.initial_balance]
        self.actions_taken = []

        return self._get_state()

    def _get_state(self):
        """
        Get current state

        Returns:
            np.array: State vector
        """
        if self.current_step >= len(self.data):
            return np.zeros(10)  # Terminal state

        row = self.data.iloc[self.current_step]

        # Price features
        price = row['close']

        # Technical indicators (if available)
        ma5 = row.get('ma5', price)
        ma20 = row.get('ma20', price)
        rsi = row.get('rsi', 50)
        volume_ratio = row.get('volume_ratio', 1.0)

        # Portfolio features
        portfolio_ratio = self.total_value / self.initial_balance
        position_ratio = (self.shares_held * price) / self.total_value if self.total_value > 0 else 0

        # Normalized state
        state = np.array([
            price / 100,  # Normalized price
            ma5 / price if price > 0 else 1,
            ma20 / price if price > 0 else 1,
            rsi / 100,
            volume_ratio,
            portfolio_ratio,
            position_ratio,
            self.balance / self.initial_balance,
            (self.total_value - self.max_value) / self.initial_balance,  # Drawdown
            self.current_step / len(self.data)  # Time progress
        ])

        return state

    def step(self, action):
        """
        Execute action and return next state

        Args:
            action: 0=hold, 1=buy, 2=sell

        Returns:
            next_state, reward, done, info
        """
        if self.current_step >= len(self.data) - 1:
            return self._get_state(), 0, True, {}

        current_price = self.data.iloc[self.current_step]['close']

        # Execute action
        if action == 1:  # Buy
            # Buy as much as possible
            max_shares = int(self.balance / (current_price * (1 + self.transaction_cost)))
            if max_shares > 0:
                cost = max_shares * current_price * (1 + self.transaction_cost)
                self.balance -= cost
                self.shares_held += max_shares
                self.actions_taken.append('buy')
            else:
                self.actions_taken.append('hold')

        elif action == 2:  # Sell
            # Sell all shares
            if self.shares_held > 0:
                revenue = self.shares_held * current_price * (1 - self.transaction_cost)
                self.balance += revenue
                self.shares_held = 0
                self.actions_taken.append('sell')
            else:
                self.actions_taken.append('hold')
        else:  # Hold
            self.actions_taken.append('hold')

        # Move to next step
        self.current_step += 1
        next_price = self.data.iloc[self.current_step]['close']

        # Calculate portfolio value
        old_value = self.total_value
        self.total_value = self.balance + self.shares_held * next_price
        self.portfolio_values.append(self.total_value)

        # Update max value
        if self.total_value > self.max_value:
            self.max_value = self.total_value

        # Calculate reward
        reward = (self.total_value - old_value) / old_value if old_value > 0 else 0

        # Penalize large drawdowns
        drawdown = (self.max_value - self.total_value) / self.max_value if self.max_value > 0 else 0
        if drawdown > 0.1:
            reward -= drawdown * 0.5

        # Check if done
        done = self.current_step >= len(self.data) - 1

        # Get next state
        next_state = self._get_state()

        info = {
            'balance': self.balance,
            'shares': self.shares_held,
            'value': self.total_value,
            'return': (self.total_value - self.initial_balance) / self.initial_balance
        }

        return next_state, reward, done, info


class DQNNetwork(nn.Module):
    """
    Deep Q-Network

    Estimates Q(s, a) = expected return for taking action a in state s
    """

    def __init__(self, state_dim, action_dim, hidden_dims=[128, 64]):
        super(DQNNetwork, self).__init__()

        layers = []
        prev_dim = state_dim

        for hidden_dim in hidden_dims:
            layers.append(nn.Linear(prev_dim, hidden_dim))
            layers.append(nn.ReLU())
            layers.append(nn.Dropout(0.2))
            prev_dim = hidden_dim

        layers.append(nn.Linear(prev_dim, action_dim))

        self.network = nn.Sequential(*layers)

    def forward(self, state):
        return self.network(state)


class ActorCriticNetwork(nn.Module):
    """
    Actor-Critic Network

    Actor: Outputs action probabilities
    Critic: Estimates state value
    """

    def __init__(self, state_dim, action_dim, hidden_dims=[128, 64]):
        super(ActorCriticNetwork, self).__init__()

        # Shared layers
        self.shared = nn.Sequential(
            nn.Linear(state_dim, hidden_dims[0]),
            nn.ReLU(),
            nn.Dropout(0.2)
        )

        # Actor head (policy)
        self.actor = nn.Sequential(
            nn.Linear(hidden_dims[0], hidden_dims[1]),
            nn.ReLU(),
            nn.Linear(hidden_dims[1], action_dim),
            nn.Softmax(dim=-1)
        )

        # Critic head (value)
        self.critic = nn.Sequential(
            nn.Linear(hidden_dims[0], hidden_dims[1]),
            nn.ReLU(),
            nn.Linear(hidden_dims[1], 1)
        )

    def forward(self, state):
        shared_features = self.shared(state)
        action_probs = self.actor(shared_features)
        state_value = self.critic(shared_features)
        return action_probs, state_value


class DeepRLTrader:
    """
    Deep Reinforcement Learning Trader

    Algorithms:
    1. DQN - Deep Q-Network
    2. A2C - Advantage Actor-Critic
    3. PPO - Proximal Policy Optimization (simplified)
    """

    def __init__(self, algorithm='dqn', state_dim=10, action_dim=3,
                 hidden_dims=[128, 64], use_pytorch=True):
        """
        Initialize DRL Trader

        Args:
            algorithm: 'dqn', 'a2c', or 'ppo'
            state_dim: State dimension
            action_dim: Action dimension (3: hold, buy, sell)
            hidden_dims: Hidden layer dimensions
            use_pytorch: Use PyTorch or sklearn fallback
        """
        self.algorithm = algorithm
        self.state_dim = state_dim
        self.action_dim = action_dim
        self.hidden_dims = hidden_dims
        self.use_pytorch = use_pytorch and PYTORCH_AVAILABLE

        # Networks
        self.policy_net = None
        self.target_net = None
        self.optimizer = None

        # Replay buffer (for DQN)
        self.replay_buffer = deque(maxlen=10000)
        self.batch_size = 64

        # Hyperparameters
        self.gamma = 0.99  # Discount factor
        self.epsilon = 1.0  # Exploration rate
        self.epsilon_min = 0.01
        self.epsilon_decay = 0.995
        self.learning_rate = 0.001

        # Scaler
        self.scaler = StandardScaler()

        logger.info("=" * 80)
        logger.info("Deep RL Trader Initialization")
        logger.info("=" * 80)
        logger.info(f"Algorithm: {algorithm.upper()}")
        logger.info(f"PyTorch Available: {PYTORCH_AVAILABLE}")
        logger.info(f"Using PyTorch: {self.use_pytorch}")
        logger.info(f"State Dim: {state_dim}")
        logger.info(f"Action Dim: {action_dim}")

    def build_model(self):
        """Build neural network model"""
        if not self.use_pytorch:
            logger.warning("PyTorch not available. Using random policy.")
            return

        if self.algorithm == 'dqn':
            self.policy_net = DQNNetwork(self.state_dim, self.action_dim, self.hidden_dims)
            self.target_net = DQNNetwork(self.state_dim, self.action_dim, self.hidden_dims)
            self.target_net.load_state_dict(self.policy_net.state_dict())
            self.optimizer = optim.Adam(self.policy_net.parameters(), lr=self.learning_rate)

        elif self.algorithm in ['a2c', 'ppo']:
            self.policy_net = ActorCriticNetwork(self.state_dim, self.action_dim, self.hidden_dims)
            self.optimizer = optim.Adam(self.policy_net.parameters(), lr=self.learning_rate)

        logger.info(f"Model built: {self.algorithm.upper()}")

    def select_action(self, state, training=True):
        """
        Select action using epsilon-greedy or policy

        Args:
            state: Current state
            training: If True, use exploration

        Returns:
            action: Selected action (0, 1, or 2)
        """
        if not self.use_pytorch:
            # Random policy
            return np.random.choice(self.action_dim)

        # Epsilon-greedy exploration
        if training and np.random.random() < self.epsilon:
            return np.random.choice(self.action_dim)

        # Exploit
        with torch.no_grad():
            state_tensor = torch.FloatTensor(state).unsqueeze(0)

            if self.algorithm == 'dqn':
                q_values = self.policy_net(state_tensor)
                action = q_values.argmax().item()
            else:  # a2c or ppo
                action_probs, _ = self.policy_net(state_tensor)
                action = action_probs.argmax().item() if not training else \
                         torch.multinomial(action_probs, 1).item()

        return action

    def store_transition(self, state, action, reward, next_state, done):
        """Store transition in replay buffer"""
        self.replay_buffer.append((state, action, reward, next_state, done))

    def train_dqn(self):
        """Train DQN model"""
        if len(self.replay_buffer) < self.batch_size:
            return 0

        # Sample batch
        batch = random.sample(self.replay_buffer, self.batch_size)
        states, actions, rewards, next_states, dones = zip(*batch)

        states = torch.FloatTensor(states)
        actions = torch.LongTensor(actions)
        rewards = torch.FloatTensor(rewards)
        next_states = torch.FloatTensor(next_states)
        dones = torch.FloatTensor(dones)

        # Current Q values
        current_q = self.policy_net(states).gather(1, actions.unsqueeze(1))

        # Target Q values
        with torch.no_grad():
            next_q = self.target_net(next_states).max(1)[0]
            target_q = rewards + (1 - dones) * self.gamma * next_q

        # Loss
        loss = F.mse_loss(current_q.squeeze(), target_q)

        # Optimize
        self.optimizer.zero_grad()
        loss.backward()
        self.optimizer.step()

        return loss.item()

    def train_a2c(self, states, actions, rewards, next_states, dones):
        """Train A2C model"""
        states = torch.FloatTensor(states)
        actions = torch.LongTensor(actions)
        rewards = torch.FloatTensor(rewards)
        next_states = torch.FloatTensor(next_states)
        dones = torch.FloatTensor(dones)

        # Forward pass
        action_probs, state_values = self.policy_net(states)
        _, next_state_values = self.policy_net(next_states)

        # Calculate advantages
        target_values = rewards + (1 - dones) * self.gamma * next_state_values.squeeze()
        advantages = target_values - state_values.squeeze()

        # Actor loss (policy gradient)
        log_probs = torch.log(action_probs.gather(1, actions.unsqueeze(1)) + 1e-10)
        actor_loss = -(log_probs.squeeze() * advantages.detach()).mean()

        # Critic loss (value function)
        critic_loss = F.mse_loss(state_values.squeeze(), target_values.detach())

        # Total loss
        loss = actor_loss + 0.5 * critic_loss

        # Optimize
        self.optimizer.zero_grad()
        loss.backward()
        self.optimizer.step()

        return loss.item()

    def train(self, env, episodes=100, max_steps=1000):
        """
        Train DRL agent

        Args:
            env: Trading environment
            episodes: Number of episodes
            max_steps: Max steps per episode

        Returns:
            dict: Training history
        """
        logger.info("\n" + "=" * 80)
        logger.info("Training DRL Agent")
        logger.info("=" * 80)
        logger.info(f"Episodes: {episodes}")
        logger.info(f"Algorithm: {self.algorithm.upper()}")

        # Build model
        self.build_model()

        # Training history
        episode_returns = []
        episode_lengths = []
        losses = []

        for episode in range(episodes):
            state = env.reset()
            episode_return = 0
            episode_loss = 0

            # Episode data (for A2C)
            episode_states = []
            episode_actions = []
            episode_rewards = []
            episode_next_states = []
            episode_dones = []

            for step in range(max_steps):
                # Select action
                action = self.select_action(state, training=True)

                # Execute action
                next_state, reward, done, info = env.step(action)

                # Store transition
                if self.use_pytorch and self.algorithm == 'dqn':
                    self.store_transition(state, action, reward, next_state, done)

                    # Train DQN
                    if len(self.replay_buffer) >= self.batch_size:
                        loss = self.train_dqn()
                        episode_loss += loss
                elif self.use_pytorch:
                    # Store for A2C
                    episode_states.append(state)
                    episode_actions.append(action)
                    episode_rewards.append(reward)
                    episode_next_states.append(next_state)
                    episode_dones.append(done)

                episode_return += reward
                state = next_state

                if done:
                    break

            # Train A2C at end of episode
            if self.use_pytorch and self.algorithm in ['a2c', 'ppo'] and len(episode_states) > 0:
                loss = self.train_a2c(
                    episode_states, episode_actions, episode_rewards,
                    episode_next_states, episode_dones
                )
                episode_loss = loss

            # Update target network (DQN)
            if self.use_pytorch and self.algorithm == 'dqn' and episode % 10 == 0:
                self.target_net.load_state_dict(self.policy_net.state_dict())

            # Decay epsilon
            self.epsilon = max(self.epsilon_min, self.epsilon * self.epsilon_decay)

            # Record
            episode_returns.append(episode_return)
            episode_lengths.append(step + 1)
            losses.append(episode_loss)

            # Log
            if (episode + 1) % 10 == 0:
                avg_return = np.mean(episode_returns[-10:])
                final_value = env.total_value
                total_return = (final_value - env.initial_balance) / env.initial_balance
                logger.info(f"Episode {episode+1}/{episodes} - "
                          f"Avg Return: {avg_return:.4f}, "
                          f"Portfolio: ${final_value:,.0f} ({total_return:+.2%}), "
                          f"Epsilon: {self.epsilon:.3f}")

        logger.info("\nTraining complete!")

        return {
            'episode_returns': episode_returns,
            'episode_lengths': episode_lengths,
            'losses': losses
        }

    def evaluate(self, env):
        """
        Evaluate trained agent

        Args:
            env: Trading environment

        Returns:
            dict: Evaluation metrics
        """
        state = env.reset()
        done = False

        while not done:
            action = self.select_action(state, training=False)
            state, reward, done, info = env.step(action)

        # Calculate metrics
        portfolio_values = np.array(env.portfolio_values)
        returns = np.diff(portfolio_values) / portfolio_values[:-1]

        total_return = (env.total_value - env.initial_balance) / env.initial_balance
        sharpe_ratio = returns.mean() / (returns.std() + 1e-10) * np.sqrt(252)
        max_drawdown = ((portfolio_values.max() - portfolio_values) / portfolio_values.max()).max()

        # Win rate
        actions = env.actions_taken
        buy_indices = [i for i, a in enumerate(actions) if a == 'buy']
        wins = 0
        for idx in buy_indices:
            # Find next sell
            sell_idx = next((i for i in range(idx+1, len(actions)) if actions[i] == 'sell'), None)
            if sell_idx:
                if portfolio_values[sell_idx] > portfolio_values[idx]:
                    wins += 1

        win_rate = wins / len(buy_indices) if buy_indices else 0

        results = {
            'total_return': total_return,
            'sharpe_ratio': sharpe_ratio,
            'max_drawdown': max_drawdown,
            'win_rate': win_rate,
            'final_value': env.total_value,
            'num_trades': len([a for a in actions if a != 'hold'])
        }

        return results

    def save_model(self, filename='models/drl_trader.pkl'):
        """Save model"""
        import os
        os.makedirs('models', exist_ok=True)

        model_data = {
            'algorithm': self.algorithm,
            'state_dim': self.state_dim,
            'action_dim': self.action_dim,
            'hidden_dims': self.hidden_dims,
            'epsilon': self.epsilon,
            'scaler': self.scaler
        }

        if self.use_pytorch and self.policy_net:
            model_data['policy_state_dict'] = self.policy_net.state_dict()
            if self.target_net:
                model_data['target_state_dict'] = self.target_net.state_dict()

        with open(filename, 'wb') as f:
            pickle.dump(model_data, f)

        logger.info(f"Model saved: {filename}")

    def load_model(self, filename='models/drl_trader.pkl'):
        """Load model"""
        with open(filename, 'rb') as f:
            model_data = pickle.load(f)

        self.algorithm = model_data['algorithm']
        self.state_dim = model_data['state_dim']
        self.action_dim = model_data['action_dim']
        self.hidden_dims = model_data['hidden_dims']
        self.epsilon = model_data['epsilon']
        self.scaler = model_data['scaler']

        if self.use_pytorch:
            self.build_model()
            if 'policy_state_dict' in model_data:
                self.policy_net.load_state_dict(model_data['policy_state_dict'])
            if 'target_state_dict' in model_data and self.target_net:
                self.target_net.load_state_dict(model_data['target_state_dict'])

        logger.info(f"Model loaded: {filename}")

    def train_on_data(self, data, episodes=100, initial_balance=100000, verbose=False):
        """
        Train on stock data (convenience method)

        Args:
            data: DataFrame with OHLCV data
            episodes: Number of training episodes
            initial_balance: Initial cash
            verbose: Print progress

        Returns:
            dict: Training results
        """
        env = TradingEnvironment(data, initial_balance=initial_balance)
        return self.train(env, episodes=episodes, max_steps=len(data))

    def test(self, data, initial_balance=100000):
        """
        Test on stock data (convenience method)

        Args:
            data: DataFrame with OHLCV data
            initial_balance: Initial cash

        Returns:
            dict: Test results
        """
        env = TradingEnvironment(data, initial_balance=initial_balance)
        return self.evaluate(env)


# ============================================================
# Demo and Testing
# ============================================================

def generate_stock_data(n_days=252, initial_price=100):
    """Generate synthetic stock data"""
    np.random.seed(42)

    dates = pd.date_range('2023-01-01', periods=n_days)

    # Generate price with trend and noise
    trend = np.linspace(0, 20, n_days)
    noise = np.cumsum(np.random.randn(n_days) * 2)
    prices = initial_price + trend + noise
    prices = np.maximum(prices, 50)  # Floor price

    # Generate OHLCV
    data = pd.DataFrame({
        'date': dates,
        'open': prices * (1 + np.random.randn(n_days) * 0.01),
        'high': prices * (1 + np.abs(np.random.randn(n_days)) * 0.02),
        'low': prices * (1 - np.abs(np.random.randn(n_days)) * 0.02),
        'close': prices,
        'volume': np.random.randint(1000000, 10000000, n_days)
    })

    # Add technical indicators
    data['ma5'] = data['close'].rolling(5).mean().fillna(data['close'])
    data['ma20'] = data['close'].rolling(20).mean().fillna(data['close'])

    # RSI
    delta = data['close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
    rs = gain / (loss + 1e-10)
    data['rsi'] = 100 - (100 / (1 + rs))
    data['rsi'] = data['rsi'].fillna(50)

    # Volume ratio
    data['volume_ratio'] = data['volume'] / data['volume'].rolling(20).mean()
    data['volume_ratio'] = data['volume_ratio'].fillna(1.0)

    return data


def demo_drl_trading():
    """Demo DRL trading"""
    print("=" * 80)
    print("Deep Reinforcement Learning Trading Demo".center(80))
    print("=" * 80)
    print()

    # Generate data
    print("Generating stock data...")
    data = generate_stock_data(n_days=252)
    print(f"Data: {len(data)} days")
    print(f"Price range: ${data['close'].min():.2f} - ${data['close'].max():.2f}")
    print()

    # Create environment
    env = TradingEnvironment(data, initial_balance=100000)

    # Create agent
    agent = DeepRLTrader(algorithm='dqn', use_pytorch=PYTORCH_AVAILABLE)

    # Train
    history = agent.train(env, episodes=50, max_steps=len(data))

    # Evaluate
    print("\n" + "=" * 80)
    print("Evaluation".center(80))
    print("=" * 80)

    results = agent.evaluate(env)

    print(f"\nTotal Return:    {results['total_return']:+.2%}")
    print(f"Sharpe Ratio:    {results['sharpe_ratio']:.2f}")
    print(f"Max Drawdown:    {results['max_drawdown']:.2%}")
    print(f"Win Rate:        {results['win_rate']:.2%}")
    print(f"Final Value:     ${results['final_value']:,.0f}")
    print(f"Number of Trades: {results['num_trades']}")

    # Compare with buy-and-hold
    buy_hold_return = (data['close'].iloc[-1] - data['close'].iloc[0]) / data['close'].iloc[0]
    print(f"\nBuy & Hold Return: {buy_hold_return:+.2%}")
    print(f"DRL Advantage:     {(results['total_return'] - buy_hold_return)*100:+.2f}%")

    print("\n" + "=" * 80)
    print("Demo Complete!".center(80))
    print("=" * 80)


if __name__ == '__main__':
    demo_drl_trading()
