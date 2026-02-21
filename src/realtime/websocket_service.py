"""
WebSocket实时推送服务
"""

import sys
sys.path.append('C:\\Users\\55155\\quant_trading_pdf')

import asyncio
import json
import logging
from datetime import datetime
from typing import Set
import websockets
from websockets.server import WebSocketServerProtocol

logger = logging.getLogger(__name__)


class WebSocketPushService:
    """WebSocket推送服务"""

    def __init__(self, host: str = '0.0.0.0', port: int = 8765):
        """
        初始化WebSocket服务

        参数:
            host: 主机地址
            port: 端口号
        """
        self.host = host
        self.port = port
        self.clients: Set[WebSocketServerProtocol] = set()
        self.is_running = False

        logger.info(f"WebSocket服务初始化: ws://{host}:{port}")

    async def register(self, websocket: WebSocketServerProtocol):
        """注册客户端"""
        self.clients.add(websocket)
        logger.info(f"客户端连接: {websocket.remote_address}, 总连接数: {len(self.clients)}")

        # 发送欢迎消息
        await websocket.send(json.dumps({
            'type': 'welcome',
            'message': 'Connected to AI Trading System',
            'timestamp': datetime.now().isoformat()
        }))

    async def unregister(self, websocket: WebSocketServerProtocol):
        """注销客户端"""
        self.clients.discard(websocket)
        logger.info(f"客户端断开: {websocket.remote_address}, 总连接数: {len(self.clients)}")

    async def broadcast(self, message: dict):
        """广播消息到所有客户端"""
        if not self.clients:
            return

        # 添加时间戳
        message['timestamp'] = datetime.now().isoformat()

        # 转换为JSON
        message_json = json.dumps(message)

        # 发送到所有客户端
        disconnected_clients = set()

        for client in self.clients:
            try:
                await client.send(message_json)
            except websockets.exceptions.ConnectionClosed:
                disconnected_clients.add(client)
            except Exception as e:
                logger.error(f"发送消息失败: {e}")
                disconnected_clients.add(client)

        # 移除断开的客户端
        for client in disconnected_clients:
            await self.unregister(client)

    async def handle_client(self, websocket: WebSocketServerProtocol, path: str):
        """处理客户端连接"""
        await self.register(websocket)

        try:
            async for message in websocket:
                # 处理客户端消息
                try:
                    data = json.loads(message)
                    logger.debug(f"收到消息: {data}")

                    # 处理不同类型的消息
                    if data.get('type') == 'ping':
                        await websocket.send(json.dumps({
                            'type': 'pong',
                            'timestamp': datetime.now().isoformat()
                        }))

                except json.JSONDecodeError:
                    logger.error(f"无效的JSON消息: {message}")

        except websockets.exceptions.ConnectionClosed:
            pass
        finally:
            await self.unregister(websocket)

    async def start(self):
        """启动WebSocket服务"""
        logger.info("=" * 80)
        logger.info("启动WebSocket推送服务")
        logger.info("=" * 80)
        logger.info(f"地址: ws://{self.host}:{self.port}")
        logger.info("=" * 80)

        self.is_running = True

        async with websockets.serve(self.handle_client, self.host, self.port):
            logger.info("✓ WebSocket服务已启动")
            await asyncio.Future()  # 永久运行

    def push_prediction(self, prediction: dict):
        """推送预测结果"""
        if not self.is_running:
            return

        message = {
            'type': 'prediction',
            'data': prediction
        }

        # 在事件循环中广播
        asyncio.create_task(self.broadcast(message))

    def push_trade_signal(self, signal: dict):
        """推送交易信号"""
        if not self.is_running:
            return

        message = {
            'type': 'trade_signal',
            'data': signal
        }

        asyncio.create_task(self.broadcast(message))

    def push_status(self, status: dict):
        """推送状态更新"""
        if not self.is_running:
            return

        message = {
            'type': 'status',
            'data': status
        }

        asyncio.create_task(self.broadcast(message))


# 示例客户端代码
EXAMPLE_CLIENT_CODE = '''
// JavaScript WebSocket客户端示例

const ws = new WebSocket('ws://localhost:8765');

ws.onopen = () => {
    console.log('Connected to AI Trading System');
};

ws.onmessage = (event) => {
    const message = JSON.parse(event.data);
    console.log('Received:', message);

    switch(message.type) {
        case 'welcome':
            console.log('Welcome message:', message.message);
            break;
        case 'prediction':
            console.log('Prediction:', message.data);
            // 处理预测数据
            break;
        case 'trade_signal':
            console.log('Trade Signal:', message.data);
            // 处理交易信号
            break;
        case 'status':
            console.log('Status:', message.data);
            // 处理状态更新
            break;
    }
};

ws.onerror = (error) => {
    console.error('WebSocket error:', error);
};

ws.onclose = () => {
    console.log('Disconnected from AI Trading System');
};

// 发送ping消息
setInterval(() => {
    ws.send(JSON.stringify({ type: 'ping' }));
}, 30000);
'''


if __name__ == '__main__':
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # 创建服务
    service = WebSocketPushService(host='0.0.0.0', port=8765)

    # 启动服务
    asyncio.run(service.start())
