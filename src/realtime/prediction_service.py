"""
Day 13-14: 实时预测服务
基于训练好的LSTM+Transformer模型提供实时预测API
"""

import sys
sys.path.append('C:\\Users\\55155\\quant_trading_pdf')

import torch
import torch.nn as nn
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import logging
import json
import time
from collections import deque
import threading
from flask import Flask, jsonify, request
from flask_cors import CORS

from src.models.lstm_transformer import LSTMTransformerModel, LSTMTransformerConfig

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class RealtimePredictionService:
    """实时预测服务"""

    def __init__(self,
                 model_path: str,
                 seq_len: int = 60,
                 update_interval: int = 60,
                 websocket_service=None):
        """
        初始化实时预测服务

        参数:
            model_path: 模型文件路径
            seq_len: 序列长度
            update_interval: 更新间隔（秒）
            websocket_service: WebSocket推送服务实例（可选）
        """
        self.model_path = Path(model_path)
        self.seq_len = seq_len
        self.update_interval = update_interval
        self.websocket_service = websocket_service

        # 加载模型
        self.model = None
        self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        self.scaler = None

        # 数据缓存
        self.data_buffer = deque(maxlen=seq_len * 2)  # 保留2倍序列长度的数据
        self.latest_prediction = None
        self.prediction_history = []

        # 服务状态
        self.is_running = False
        self.last_update_time = None

        logger.info("实时预测服务初始化完成")
        logger.info(f"模型路径: {model_path}")
        logger.info(f"序列长度: {seq_len}")
        logger.info(f"更新间隔: {update_interval}秒")
        if websocket_service:
            logger.info("✓ WebSocket推送已启用")

    def load_model(self, config: Optional[LSTMTransformerConfig] = None):
        """加载训练好的模型"""
        logger.info("=" * 80)
        logger.info("加载模型")
        logger.info("=" * 80)

        if not self.model_path.exists():
            raise FileNotFoundError(f"模型文件不存在: {self.model_path}")

        # 加载检查点
        checkpoint = torch.load(self.model_path, map_location=self.device, weights_only=True)

        # 创建模型
        if config is None:
            config = LSTMTransformerConfig(
                input_dim=8,
                d_model=256,
                num_heads=8,
                num_layers=4,
                lstm_hidden_dim=128,
                lstm_num_layers=2,
                dropout=0.1,
                output_dim=1
            )

        self.model = LSTMTransformerModel(config).to(self.device)
        self.model.load_state_dict(checkpoint['model_state_dict'])
        self.model.eval()

        logger.info(f"✓ 模型加载成功")
        logger.info(f"  Epoch: {checkpoint.get('epoch', 'N/A')}")
        logger.info(f"  验证准确率: {checkpoint.get('val_acc', 'N/A'):.4f}")

        return True

    def fetch_realtime_data(self) -> Optional[pd.DataFrame]:
        """
        获取实时数据

        注意: 这里需要接入实际的数据源API
        目前使用模拟数据
        """
        try:
            # TODO: 接入实际数据源
            # 例如: tushare, akshare, 或券商API

            # 模拟数据（实际应用中替换为真实API调用）
            current_time = datetime.now()

            # 生成模拟数据
            data = {
                'date': current_time,
                'open': 3.5 + np.random.randn() * 0.1,
                'close': 3.5 + np.random.randn() * 0.1,
                'high': 3.6 + np.random.randn() * 0.1,
                'low': 3.4 + np.random.randn() * 0.1,
                'volume': 1000000 + np.random.randint(-100000, 100000),
                'amount': 3500000 + np.random.randint(-500000, 500000),
                'amplitude': np.random.rand() * 5
            }

            logger.debug(f"获取实时数据: {current_time}")
            return pd.DataFrame([data])

        except Exception as e:
            logger.error(f"获取实时数据失败: {e}")
            return None

    def preprocess_data(self, data: pd.DataFrame) -> np.ndarray:
        """预处理数据"""
        # 提取特征
        feature_cols = ['open', 'close', 'high', 'low', 'volume', 'amount', 'amplitude']
        features = data[feature_cols].values

        # 标准化
        if self.scaler is None:
            from sklearn.preprocessing import StandardScaler
            self.scaler = StandardScaler()
            # 使用历史数据拟合scaler
            if len(self.data_buffer) > 0:
                buffer_data = pd.DataFrame(list(self.data_buffer))
                self.scaler.fit(buffer_data[feature_cols].values)

        features_scaled = self.scaler.transform(features)
        return features_scaled

    def predict(self, data: pd.DataFrame) -> Dict:
        """
        进行预测

        参数:
            data: 最新数据

        返回:
            预测结果
        """
        try:
            # 预处理数据
            features = self.preprocess_data(data)

            # 添加到缓冲区
            self.data_buffer.append(data.iloc[0].to_dict())

            # 检查是否有足够的数据
            if len(self.data_buffer) < self.seq_len:
                logger.warning(f"数据不足，需要{self.seq_len}条，当前{len(self.data_buffer)}条")
                return {
                    'status': 'insufficient_data',
                    'required': self.seq_len,
                    'current': len(self.data_buffer),
                    'prediction': None
                }

            # 构建序列
            buffer_df = pd.DataFrame(list(self.data_buffer))
            feature_cols = ['open', 'close', 'high', 'low', 'volume', 'amount', 'amplitude']
            sequence = self.scaler.transform(buffer_df[feature_cols].values[-self.seq_len:])

            # 转换为tensor
            X = torch.FloatTensor(sequence).unsqueeze(0).to(self.device)

            # 预测
            with torch.no_grad():
                prediction = self.model(X).item()

            # 生成交易信号
            if prediction > 0.01:
                signal = 'BUY'
                confidence = min(abs(prediction) * 100, 100)
            elif prediction < -0.01:
                signal = 'SELL'
                confidence = min(abs(prediction) * 100, 100)
            else:
                signal = 'HOLD'
                confidence = 50

            result = {
                'status': 'success',
                'timestamp': datetime.now().isoformat(),
                'prediction': float(prediction),
                'signal': signal,
                'confidence': float(confidence),
                'current_price': float(data.iloc[0]['close'])
            }

            # 保存预测
            self.latest_prediction = result
            self.prediction_history.append(result)

            # 只保留最近1000条预测
            if len(self.prediction_history) > 1000:
                self.prediction_history = self.prediction_history[-1000:]

            logger.info(f"预测完成: {signal} (置信度: {confidence:.2f}%, 预测值: {prediction:.4f})")

            # 推送到WebSocket客户端
            if self.websocket_service:
                try:
                    import asyncio
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    loop.run_until_complete(self.websocket_service.broadcast({
                        'type': 'prediction',
                        'data': result
                    }))
                    loop.close()
                    logger.info("✓ 预测结果已推送到WebSocket客户端")
                except Exception as e:
                    logger.error(f"WebSocket推送失败: {e}")

            return result

        except Exception as e:
            logger.error(f"预测失败: {e}")
            import traceback
            traceback.print_exc()
            return {
                'status': 'error',
                'error': str(e),
                'prediction': None
            }

    def start_service(self):
        """启动服务"""
        logger.info("=" * 80)
        logger.info("启动实时预测服务")
        logger.info("=" * 80)

        self.is_running = True

        def update_loop():
            """更新循环"""
            while self.is_running:
                try:
                    # 获取实时数据
                    data = self.fetch_realtime_data()

                    if data is not None:
                        # 进行预测
                        result = self.predict(data)
                        self.last_update_time = datetime.now()

                        logger.info(f"更新完成: {result.get('signal', 'N/A')}")

                    # 等待下一次更新
                    time.sleep(self.update_interval)

                except Exception as e:
                    logger.error(f"更新循环错误: {e}")
                    time.sleep(self.update_interval)

        # 启动更新线程
        update_thread = threading.Thread(target=update_loop, daemon=True)
        update_thread.start()

        logger.info("✓ 实时预测服务已启动")
        logger.info(f"  更新间隔: {self.update_interval}秒")

    def stop_service(self):
        """停止服务"""
        logger.info("停止实时预测服务")
        self.is_running = False

    def get_latest_prediction(self) -> Optional[Dict]:
        """获取最新预测"""
        return self.latest_prediction

    def get_prediction_history(self, limit: int = 100) -> List[Dict]:
        """获取预测历史"""
        return self.prediction_history[-limit:]

    def get_service_status(self) -> Dict:
        """获取服务状态"""
        return {
            'is_running': self.is_running,
            'last_update_time': self.last_update_time.isoformat() if self.last_update_time else None,
            'buffer_size': len(self.data_buffer),
            'prediction_count': len(self.prediction_history),
            'latest_prediction': self.latest_prediction
        }


# Flask API服务
app = Flask(__name__)
CORS(app)

# 全局服务实例
prediction_service = None


@app.route('/api/health', methods=['GET'])
def health_check():
    """健康检查"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat()
    })


@app.route('/api/status', methods=['GET'])
def get_status():
    """获取服务状态"""
    if prediction_service is None:
        return jsonify({'error': 'Service not initialized'}), 500

    status = prediction_service.get_service_status()
    return jsonify(status)


@app.route('/api/predict', methods=['GET'])
def get_prediction():
    """获取最新预测"""
    if prediction_service is None:
        return jsonify({'error': 'Service not initialized'}), 500

    prediction = prediction_service.get_latest_prediction()

    if prediction is None:
        return jsonify({'error': 'No prediction available'}), 404

    return jsonify(prediction)


@app.route('/api/history', methods=['GET'])
def get_history():
    """获取预测历史"""
    if prediction_service is None:
        return jsonify({'error': 'Service not initialized'}), 500

    limit = request.args.get('limit', default=100, type=int)
    history = prediction_service.get_prediction_history(limit)

    return jsonify({
        'count': len(history),
        'history': history
    })


@app.route('/api/start', methods=['POST'])
def start_service():
    """启动服务"""
    global prediction_service

    if prediction_service is None:
        return jsonify({'error': 'Service not initialized'}), 500

    if prediction_service.is_running:
        return jsonify({'message': 'Service already running'})

    prediction_service.start_service()

    return jsonify({
        'status': 'started',
        'timestamp': datetime.now().isoformat()
    })


@app.route('/api/stop', methods=['POST'])
def stop_service():
    """停止服务"""
    if prediction_service is None:
        return jsonify({'error': 'Service not initialized'}), 500

    prediction_service.stop_service()

    return jsonify({
        'status': 'stopped',
        'timestamp': datetime.now().isoformat()
    })


def run_api_server(host: str = '0.0.0.0', port: int = 5000):
    """运行API服务器"""
    logger.info("=" * 80)
    logger.info("启动API服务器")
    logger.info("=" * 80)
    logger.info(f"地址: http://{host}:{port}")
    logger.info("=" * 80)

    app.run(host=host, port=port, debug=False)


def main():
    """主函数"""
    global prediction_service

    print("=" * 80)
    print("🚀 AI量化交易系统 - 实时预测服务")
    print("=" * 80)
    print()

    # 配置
    model_path = 'checkpoints/best_model.pth'

    # 创建服务
    prediction_service = RealtimePredictionService(
        model_path=model_path,
        seq_len=60,
        update_interval=60  # 每60秒更新一次
    )

    # 加载模型
    try:
        prediction_service.load_model()
    except FileNotFoundError as e:
        print(f"\n❌ 错误: {e}")
        print("\n提示: 请确保模型已训练完成")
        return

    # 启动服务
    prediction_service.start_service()

    # 启动API服务器
    print("\n" + "=" * 80)
    print("API端点:")
    print("  GET  /api/health   - 健康检查")
    print("  GET  /api/status   - 服务状态")
    print("  GET  /api/predict  - 最新预测")
    print("  GET  /api/history  - 预测历史")
    print("  POST /api/start    - 启动服务")
    print("  POST /api/stop     - 停止服务")
    print("=" * 80)
    print()

    try:
        run_api_server(host='0.0.0.0', port=5000)
    except KeyboardInterrupt:
        print("\n\n停止服务...")
        prediction_service.stop_service()
        print("服务已停止")


if __name__ == '__main__':
    main()
