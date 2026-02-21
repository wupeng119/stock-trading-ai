"""
改进的实时服务运行脚本
使用更简单可靠的架构
"""

import sys
sys.path.append('C:\\Users\\55155\\quant_trading_pdf')

import logging
import asyncio
import threading
import time
from datetime import datetime
from pathlib import Path

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """主函数"""
    print("=" * 80)
    print("🚀 AI量化交易系统 - 实时服务（改进版）")
    print("=" * 80)
    print()
    print("功能:")
    print("  ✓ 实时预测服务 (REST API)")
    print("  ✓ WebSocket推送服务")
    print("  ✓ 自动集成推送")
    print("=" * 80)
    print()

    # 检查模型文件
    model_path = Path('checkpoints/best_model.pth')
    if not model_path.exists():
        print("❌ 错误: 模型文件不存在")
        print(f"   路径: {model_path}")
        print()
        print("提示:")
        print("  1. 请确保训练已完成")
        print("  2. 检查模型文件路径")
        print("  3. 运行训练: python train_model.py")
        return

    print("✓ 模型文件检查通过")
    print()

    # 启动完整服务
    run_integrated_service()


def run_integrated_service():
    """运行集成服务"""
    print("=" * 80)
    print("启动集成服务")
    print("=" * 80)
    print()

    from src.realtime.prediction_service import RealtimePredictionService
    from src.realtime.websocket_service import WebSocketPushService
    from flask import Flask
    from flask_cors import CORS

    # 创建Flask应用
    app = Flask(__name__)
    CORS(app)

    # 创建预测服务
    prediction_service = RealtimePredictionService(
        model_path='checkpoints/best_model.pth',
        seq_len=60,
        update_interval=60
    )

    # 创建WebSocket服务
    ws_service = WebSocketPushService(host='0.0.0.0', port=8765)

    # 加载模型
    print("加载模型...")
    prediction_service.load_model()
    print("✓ 模型加载完成")
    print()

    # 定义API路由
    @app.route('/api/health', methods=['GET'])
    def health_check():
        from flask import jsonify
        return jsonify({
            'status': 'healthy',
            'timestamp': datetime.now().isoformat()
        })

    @app.route('/api/status', methods=['GET'])
    def get_status():
        from flask import jsonify
        status = prediction_service.get_service_status()
        return jsonify(status)

    @app.route('/api/predict', methods=['GET'])
    def get_prediction():
        from flask import jsonify
        prediction = prediction_service.get_latest_prediction()
        if prediction is None:
            return jsonify({'error': 'No prediction available'}), 404
        return jsonify(prediction)

    @app.route('/api/history', methods=['GET'])
    def get_history():
        from flask import jsonify, request
        limit = request.args.get('limit', default=100, type=int)
        history = prediction_service.get_prediction_history(limit)
        return jsonify({
            'count': len(history),
            'history': history
        })

    # 启动预测服务（后台线程）
    def prediction_loop():
        """预测循环"""
        logger.info("启动预测循环")
        prediction_service.is_running = True

        while prediction_service.is_running:
            try:
                # 获取实时数据
                data = prediction_service.fetch_realtime_data()

                if data is not None:
                    # 进行预测
                    result = prediction_service.predict(data)
                    prediction_service.last_update_time = datetime.now()

                    logger.info(f"预测完成: {result.get('signal', 'N/A')}")

                    # 推送到WebSocket（使用线程安全的方式）
                    if result.get('status') == 'success':
                        # 在WebSocket的事件循环中推送
                        asyncio.run_coroutine_threadsafe(
                            ws_service.broadcast({
                                'type': 'prediction',
                                'data': result
                            }),
                            ws_loop
                        )
                        logger.info("✓ 预测结果已推送到WebSocket")

                # 等待下一次更新
                time.sleep(prediction_service.update_interval)

            except Exception as e:
                logger.error(f"预测循环错误: {e}")
                import traceback
                traceback.print_exc()
                time.sleep(prediction_service.update_interval)

    # 启动WebSocket服务（异步）
    async def run_websocket():
        """运行WebSocket服务"""
        global ws_loop
        ws_loop = asyncio.get_event_loop()
        await ws_service.start()

    # 启动Flask API（线程）
    def run_flask():
        """运行Flask API"""
        logger.info("启动Flask API服务")
        app.run(host='0.0.0.0', port=5000, debug=False, use_reloader=False)

    print("=" * 80)
    print("服务地址:")
    print("  REST API:  http://localhost:5000")
    print("  WebSocket: ws://localhost:8765")
    print("  监控界面:  src/realtime/monitor.html")
    print("=" * 80)
    print()
    print("API端点:")
    print("  GET  /api/health   - 健康检查")
    print("  GET  /api/status   - 服务状态")
    print("  GET  /api/predict  - 最新预测")
    print("  GET  /api/history  - 预测历史")
    print("=" * 80)
    print()
    print("按 Ctrl+C 停止服务")
    print()

    # 启动Flask API线程
    flask_thread = threading.Thread(target=run_flask, daemon=True)
    flask_thread.start()

    # 等待Flask启动
    time.sleep(2)

    # 启动预测循环线程
    prediction_thread = threading.Thread(target=prediction_loop, daemon=True)
    prediction_thread.start()

    # 等待预测服务启动
    time.sleep(1)

    # 在主线程运行WebSocket服务
    try:
        asyncio.run(run_websocket())
    except KeyboardInterrupt:
        print("\n\n服务已停止")
        prediction_service.is_running = False


if __name__ == '__main__':
    main()
