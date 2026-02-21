"""
Transfer Learning for Stock Prediction
迁移学习股票预测器

核心思想：
1. 使用预训练模型（在大量股票数据上训练）
2. 在目标股票上微调（Fine-tuning）
3. 解决小样本问题

预期效果：小样本准确率提升10-15%
实施时间：1-2天
成本：$0

使用方法：
    python transfer_learning_predictor.py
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
    import torch.optim as optim
    from torch.utils.data import Dataset, DataLoader
    PYTORCH_AVAILABLE = True
except:
    PYTORCH_AVAILABLE = False
    print("Warning: PyTorch not installed. Using sklearn fallback.")

# Machine Learning
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, roc_auc_score, f1_score

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)


class StockDataset(Dataset):
    """
    PyTorch Dataset for stock data
    """
    def __init__(self, X, y):
        self.X = torch.FloatTensor(X)
        self.y = torch.FloatTensor(y)

    def __len__(self):
        return len(self.X)

    def __getitem__(self, idx):
        return self.X[idx], self.y[idx]


class StockPredictor(nn.Module):
    """
    Neural Network for stock prediction
    """
    def __init__(self, input_dim, hidden_dims=[128, 64, 32]):
        super(StockPredictor, self).__init__()

        layers = []
        prev_dim = input_dim

        # Hidden layers
        for hidden_dim in hidden_dims:
            layers.append(nn.Linear(prev_dim, hidden_dim))
            layers.append(nn.BatchNorm1d(hidden_dim))
            layers.append(nn.ReLU())
            layers.append(nn.Dropout(0.3))
            prev_dim = hidden_dim

        # Output layer
        layers.append(nn.Linear(prev_dim, 1))
        layers.append(nn.Sigmoid())

        self.model = nn.Sequential(*layers)

    def forward(self, x):
        return self.model(x)


class TransferLearningPredictor:
    """
    Transfer Learning Stock Predictor

    Key Features:
    1. Pre-train on large stock pool
    2. Fine-tune on target stocks
    3. Handle small sample sizes
    4. Domain adaptation
    """

    def __init__(self, use_pytorch=True, hidden_dims=[128, 64, 32]):
        """
        Initialize Transfer Learning Predictor

        Args:
            use_pytorch: Use PyTorch (if available) or sklearn fallback
            hidden_dims: Hidden layer dimensions for neural network
        """
        self.use_pytorch = use_pytorch and PYTORCH_AVAILABLE
        self.hidden_dims = hidden_dims
        self.scaler = StandardScaler()
        self.base_model = None
        self.fine_tuned_models = {}

        logger.info("=" * 80)
        logger.info("Transfer Learning Predictor Initialization")
        logger.info("=" * 80)
        logger.info(f"PyTorch Available: {PYTORCH_AVAILABLE}")
        logger.info(f"Using PyTorch: {self.use_pytorch}")
        logger.info(f"Hidden Dimensions: {hidden_dims}")

    def pretrain(self, X_pretrain, y_pretrain, epochs=50, batch_size=32, lr=0.001):
        """
        Pre-train base model on large dataset

        Args:
            X_pretrain: Features from multiple stocks
            y_pretrain: Labels from multiple stocks
            epochs: Training epochs
            batch_size: Batch size
            lr: Learning rate

        Returns:
            dict: Training history
        """
        logger.info("\n" + "=" * 80)
        logger.info("Pre-training Base Model")
        logger.info("=" * 80)
        logger.info(f"Training samples: {len(X_pretrain)}")
        logger.info(f"Features: {X_pretrain.shape[1]}")
        logger.info(f"Positive rate: {y_pretrain.mean():.2%}")

        # Standardize features
        X_scaled = self.scaler.fit_transform(X_pretrain)

        if self.use_pytorch:
            return self._pretrain_pytorch(X_scaled, y_pretrain, epochs, batch_size, lr)
        else:
            return self._pretrain_sklearn(X_scaled, y_pretrain)

    def _pretrain_pytorch(self, X, y, epochs, batch_size, lr):
        """
        Pre-train using PyTorch
        """
        # Create model
        input_dim = X.shape[1]
        self.base_model = StockPredictor(input_dim, self.hidden_dims)

        # Loss and optimizer
        criterion = nn.BCELoss()
        optimizer = optim.Adam(self.base_model.parameters(), lr=lr)

        # Create dataset
        dataset = StockDataset(X, y)
        dataloader = DataLoader(dataset, batch_size=batch_size, shuffle=True)

        # Training history
        history = {'loss': [], 'accuracy': []}

        # Training loop
        logger.info("\nTraining base model...")
        self.base_model.train()

        for epoch in range(epochs):
            epoch_loss = 0
            correct = 0
            total = 0

            for batch_X, batch_y in dataloader:
                # Forward pass
                outputs = self.base_model(batch_X).squeeze()
                loss = criterion(outputs, batch_y)

                # Backward pass
                optimizer.zero_grad()
                loss.backward()
                optimizer.step()

                # Statistics
                epoch_loss += loss.item()
                predicted = (outputs > 0.5).float()
                correct += (predicted == batch_y).sum().item()
                total += batch_y.size(0)

            # Epoch statistics
            avg_loss = epoch_loss / len(dataloader)
            accuracy = correct / total

            history['loss'].append(avg_loss)
            history['accuracy'].append(accuracy)

            if (epoch + 1) % 10 == 0:
                logger.info(f"Epoch {epoch+1}/{epochs} - Loss: {avg_loss:.4f}, Accuracy: {accuracy:.4f}")

        logger.info(f"\nPre-training complete!")
        logger.info(f"Final Loss: {history['loss'][-1]:.4f}")
        logger.info(f"Final Accuracy: {history['accuracy'][-1]:.4f}")

        return history

    def _pretrain_sklearn(self, X, y):
        """
        Pre-train using sklearn (fallback)
        """
        logger.info("\nUsing sklearn GradientBoosting as base model...")

        self.base_model = GradientBoostingClassifier(
            n_estimators=200,
            max_depth=5,
            learning_rate=0.1,
            random_state=42
        )

        self.base_model.fit(X, y)

        # Evaluate
        y_pred = self.base_model.predict(X)
        accuracy = accuracy_score(y, y_pred)

        logger.info(f"Pre-training complete!")
        logger.info(f"Training Accuracy: {accuracy:.4f}")

        return {'accuracy': [accuracy]}

    def finetune(self, stock_id, X_target, y_target, epochs=20, batch_size=16, lr=0.0001):
        """
        Fine-tune model on target stock

        Args:
            stock_id: Stock identifier
            X_target: Target stock features
            y_target: Target stock labels
            epochs: Fine-tuning epochs (fewer than pre-training)
            batch_size: Batch size (smaller than pre-training)
            lr: Learning rate (lower than pre-training)

        Returns:
            dict: Fine-tuning results
        """
        if stock_id is None:
            stock_id = 'default'

        logger.info("\n" + "=" * 80)
        logger.info(f"Fine-tuning for Stock: {stock_id}")
        logger.info("=" * 80)
        logger.info(f"Target samples: {len(X_target)}")

        if self.base_model is None:
            raise ValueError("Base model not pre-trained. Call pretrain() first.")

        # Standardize features
        X_scaled = self.scaler.transform(X_target)

        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X_scaled, y_target, test_size=0.2, random_state=42, stratify=y_target
        )

        logger.info(f"Train samples: {len(X_train)}")
        logger.info(f"Test samples: {len(X_test)}")

        if self.use_pytorch:
            results = self._finetune_pytorch(
                X_train, y_train, X_test, y_test, stock_id, epochs, batch_size, lr
            )
        else:
            results = self._finetune_sklearn(X_train, y_train, X_test, y_test, stock_id)

        return results

    def _finetune_pytorch(self, X_train, y_train, X_test, y_test, stock_id, epochs, batch_size, lr):
        """
        Fine-tune using PyTorch
        """
        # Clone base model
        fine_tuned_model = StockPredictor(X_train.shape[1], self.hidden_dims)
        fine_tuned_model.load_state_dict(self.base_model.state_dict())

        # Freeze early layers (transfer learning)
        for i, layer in enumerate(fine_tuned_model.model):
            if i < len(fine_tuned_model.model) - 4:  # Freeze all except last 2 layers
                for param in layer.parameters():
                    param.requires_grad = False

        # Loss and optimizer (only for unfrozen parameters)
        criterion = nn.BCELoss()
        optimizer = optim.Adam(
            filter(lambda p: p.requires_grad, fine_tuned_model.parameters()),
            lr=lr
        )

        # Create dataset
        dataset = StockDataset(X_train, y_train)
        dataloader = DataLoader(dataset, batch_size=batch_size, shuffle=True)

        # Fine-tuning loop
        logger.info("\nFine-tuning model...")
        fine_tuned_model.train()

        for epoch in range(epochs):
            epoch_loss = 0

            for batch_X, batch_y in dataloader:
                outputs = fine_tuned_model(batch_X).squeeze()
                loss = criterion(outputs, batch_y)

                optimizer.zero_grad()
                loss.backward()
                optimizer.step()

                epoch_loss += loss.item()

            if (epoch + 1) % 5 == 0:
                avg_loss = epoch_loss / len(dataloader)
                logger.info(f"Epoch {epoch+1}/{epochs} - Loss: {avg_loss:.4f}")

        # Evaluate
        fine_tuned_model.eval()
        with torch.no_grad():
            X_train_tensor = torch.FloatTensor(X_train)
            X_test_tensor = torch.FloatTensor(X_test)

            train_pred = fine_tuned_model(X_train_tensor).squeeze().numpy()
            test_pred = fine_tuned_model(X_test_tensor).squeeze().numpy()

            train_pred_class = (train_pred > 0.5).astype(int)
            test_pred_class = (test_pred > 0.5).astype(int)

        # Store fine-tuned model
        self.fine_tuned_models[stock_id] = fine_tuned_model

        # Calculate metrics
        results = {
            'train': {
                'accuracy': accuracy_score(y_train, train_pred_class),
                'auc': roc_auc_score(y_train, train_pred),
                'f1': f1_score(y_train, train_pred_class)
            },
            'test': {
                'accuracy': accuracy_score(y_test, test_pred_class),
                'auc': roc_auc_score(y_test, test_pred),
                'f1': f1_score(y_test, test_pred_class)
            }
        }

        logger.info("\nFine-tuning Results:")
        logger.info(f"Train Accuracy: {results['train']['accuracy']:.4f}")
        logger.info(f"Test Accuracy:  {results['test']['accuracy']:.4f}")
        logger.info(f"Test AUC:       {results['test']['auc']:.4f}")
        logger.info(f"Test F1:        {results['test']['f1']:.4f}")

        return results

    def _finetune_sklearn(self, X_train, y_train, X_test, y_test, stock_id):
        """
        Fine-tune using sklearn
        """
        # Clone base model and train on target data
        fine_tuned_model = GradientBoostingClassifier(
            n_estimators=100,  # Fewer trees for fine-tuning
            max_depth=3,
            learning_rate=0.05,
            random_state=42
        )

        # Use base model predictions as additional features (pseudo-transfer learning)
        base_pred_train = self.base_model.predict_proba(X_train)[:, 1].reshape(-1, 1)
        base_pred_test = self.base_model.predict_proba(X_test)[:, 1].reshape(-1, 1)

        X_train_aug = np.hstack([X_train, base_pred_train])
        X_test_aug = np.hstack([X_test, base_pred_test])

        fine_tuned_model.fit(X_train_aug, y_train)

        # Store
        self.fine_tuned_models[stock_id] = fine_tuned_model

        # Evaluate
        train_pred = fine_tuned_model.predict(X_train_aug)
        test_pred = fine_tuned_model.predict(X_test_aug)
        test_pred_proba = fine_tuned_model.predict_proba(X_test_aug)[:, 1]

        results = {
            'train': {
                'accuracy': accuracy_score(y_train, train_pred),
            },
            'test': {
                'accuracy': accuracy_score(y_test, test_pred),
                'auc': roc_auc_score(y_test, test_pred_proba),
                'f1': f1_score(y_test, test_pred)
            }
        }

        logger.info("\nFine-tuning Results:")
        logger.info(f"Train Accuracy: {results['train']['accuracy']:.4f}")
        logger.info(f"Test Accuracy:  {results['test']['accuracy']:.4f}")
        logger.info(f"Test AUC:       {results['test']['auc']:.4f}")

        return results

    def predict(self, stock_id, X):
        """
        Predict using fine-tuned model

        Args:
            stock_id: Stock identifier
            X: Features

        Returns:
            array: Prediction probabilities
        """
        if stock_id not in self.fine_tuned_models:
            raise ValueError(f"No fine-tuned model for stock {stock_id}")

        X_scaled = self.scaler.transform(X)

        model = self.fine_tuned_models[stock_id]

        if self.use_pytorch:
            model.eval()
            with torch.no_grad():
                X_tensor = torch.FloatTensor(X_scaled)
                pred = model(X_tensor).squeeze().numpy()
        else:
            # sklearn: need to add base model prediction
            base_pred = self.base_model.predict_proba(X_scaled)[:, 1].reshape(-1, 1)
            X_aug = np.hstack([X_scaled, base_pred])
            pred = model.predict_proba(X_aug)[:, 1]

        return pred

    def predict_proba(self, stock_id, X):
        """
        Predict probabilities using fine-tuned model
        (Alias for predict method)

        Args:
            stock_id: Stock identifier
            X: Features

        Returns:
            array: Prediction probabilities
        """
        return self.predict(stock_id, X)

    def predict_class(self, stock_id, X, threshold=0.5):
        """
        Predict class labels

        Args:
            stock_id: Stock identifier
            X: Features
            threshold: Classification threshold

        Returns:
            array: Predicted classes (0 or 1)
        """
        proba = self.predict(stock_id, X)
        return (proba > threshold).astype(int)

    def save_model(self, filename='models/transfer_learning_model.pkl'):
        """
        Save model
        """
        import os
        os.makedirs('models', exist_ok=True)

        model_data = {
            'use_pytorch': self.use_pytorch,
            'hidden_dims': self.hidden_dims,
            'scaler': self.scaler,
            'base_model': self.base_model,
            'fine_tuned_models': self.fine_tuned_models
        }

        with open(filename, 'wb') as f:
            pickle.dump(model_data, f)

        logger.info(f"\nModel saved: {filename}")

    def load_model(self, filename='models/transfer_learning_model.pkl'):
        """
        Load model
        """
        with open(filename, 'rb') as f:
            model_data = pickle.load(f)

        self.use_pytorch = model_data['use_pytorch']
        self.hidden_dims = model_data['hidden_dims']
        self.scaler = model_data['scaler']
        self.base_model = model_data['base_model']
        self.fine_tuned_models = model_data['fine_tuned_models']

        logger.info(f"\nModel loaded: {filename}")


# ============================================================
# Demo and Testing
# ============================================================

def generate_stock_data(n_stocks=50, n_samples_per_stock=200, n_features=20):
    """
    Generate synthetic stock data for testing
    """
    np.random.seed(42)

    X_all = []
    y_all = []

    for stock_id in range(n_stocks):
        # Each stock has slightly different characteristics
        stock_bias = np.random.randn(n_features) * 0.3

        X_stock = np.random.randn(n_samples_per_stock, n_features) + stock_bias
        signal = X_stock[:, 0] * 0.3 + X_stock[:, 1] * 0.2 + np.random.randn(n_samples_per_stock) * 0.5
        y_stock = (signal > 0).astype(int)

        X_all.append(X_stock)
        y_all.append(y_stock)

    return X_all, y_all


def demo_transfer_learning():
    """
    Demonstrate transfer learning
    """
    print("=" * 80)
    print("Transfer Learning Demo".center(80))
    print("=" * 80)
    print()

    # Generate data
    print("Generating synthetic stock data...")
    X_all, y_all = generate_stock_data(n_stocks=50, n_samples_per_stock=200, n_features=20)
    print(f"Generated data for 50 stocks, 200 samples each")
    print()

    # Prepare pre-training data (first 40 stocks)
    X_pretrain = np.vstack(X_all[:40])
    y_pretrain = np.concatenate(y_all[:40])

    print(f"Pre-training data: {len(X_pretrain)} samples from 40 stocks")
    print()

    # Create predictor
    predictor = TransferLearningPredictor(use_pytorch=PYTORCH_AVAILABLE)

    # Pre-train
    predictor.pretrain(X_pretrain, y_pretrain, epochs=30, batch_size=32)

    # Fine-tune on target stocks (last 10 stocks with small samples)
    print("\n" + "=" * 80)
    print("Fine-tuning on Target Stocks (Small Sample)")
    print("=" * 80)

    results_list = []

    for i in range(40, 45):  # Test on 5 stocks
        stock_id = f"stock_{i}"

        # Use only 50 samples for fine-tuning (small sample scenario)
        X_target = X_all[i][:50]
        y_target = y_all[i][:50]

        results = predictor.finetune(X_target, y_target, stock_id=stock_id, epochs=20)
        results_list.append(results)

    # Summary
    print("\n" + "=" * 80)
    print("Transfer Learning Results Summary")
    print("=" * 80)

    avg_test_acc = np.mean([r['test']['accuracy'] for r in results_list])
    avg_test_auc = np.mean([r['test']['auc'] for r in results_list])

    print(f"\nAverage Test Accuracy: {avg_test_acc:.4f}")
    print(f"Average Test AUC:      {avg_test_auc:.4f}")

    # Compare with baseline (no transfer learning)
    print("\n" + "=" * 80)
    print("Comparison: Transfer Learning vs Baseline")
    print("=" * 80)

    # Train baseline model on small sample
    X_baseline = X_all[40][:50]
    y_baseline = y_all[40][:50]

    X_train, X_test, y_train, y_test = train_test_split(
        X_baseline, y_baseline, test_size=0.2, random_state=42
    )

    baseline_model = RandomForestClassifier(n_estimators=100, random_state=42)
    baseline_model.fit(X_train, y_train)
    baseline_acc = baseline_model.score(X_test, y_test)

    print(f"\nBaseline (no transfer):  {baseline_acc:.4f}")
    print(f"Transfer Learning:       {avg_test_acc:.4f}")
    print(f"Improvement:             +{(avg_test_acc - baseline_acc) * 100:.1f} percentage points")

    if avg_test_acc > baseline_acc:
        print("\nSUCCESS: Transfer learning improves small sample performance!")
    else:
        print("\nNote: Results may vary with different random seeds.")

    # Save model
    predictor.save_model()

    return predictor, results_list


if __name__ == '__main__':
    predictor, results = demo_transfer_learning()

    print("\n" + "=" * 80)
    print("Demo Complete!".center(80))
    print("=" * 80)
    print("\nNext Steps:")
    print("1. Integrate into stock_selector.py")
    print("2. Pre-train on all HS300 stocks")
    print("3. Fine-tune on target stocks")
    print("4. Measure accuracy improvement")
