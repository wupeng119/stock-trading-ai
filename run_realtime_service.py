"""
Day 13-14: 实时服务系统运行脚本
整合实时预测和WebSocket推送服务
"""

import sys
sys.path.append('C:\\Users\\55155\\quant_trading_pdf')

import logging
import threading
import time
from datetime import datetime

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """主函数"""
    print("=" * 80)
    print("🚀 AI量化交易系统 - 实时服务")
    print("=" * 80)
    print()
    print("功能:")
    print("  ✓ 实时预测服务 (REST API)")
    print("  ✓ WebSocket推送服务")
    print("  ✓ 7x24小时运行")
    print("=" * 80)
    print()

    # 检查模型文件
    from pathlib import Path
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

    # 选择运行模式
    print("=" * 80)
    print("运行模式:")
    print("  1. REST API服务 (推荐)")
    print("  2. WebSocket服务")
    print("  3. 完整服务 (API + WebSocket)")
    print("=" * 80)

    try:
        choice = input("\n请选择模式 (1/2/3, 默认1): ").strip() or "1"

        if choice == "1":
            run_api_service()
        elif choice == "2":
            run_websocket_service()
        elif choice == "3":
            run_full_service()
        else:
            print("无效选择，使用默认模式1")
            run_api_service()

    except KeyboardInterrupt:
        print("\n\n服务已停止")


def run_api_service():
    """运行REST API服务"""
    print("\n" + "=" * 80)
    print("启动REST API服务")
    print("=" * 80)

    from src.realtime.prediction_service import RealtimePredictionService, run_api_server, prediction_service

    # 创建服务
    global prediction_service
    from src.realtime import prediction_service as ps_module

    ps_module.prediction_service = RealtimePredictionService(
        model_path='checkpoints/best_model.pth',
        seq_len=60,
        update_interval=60
    )

    # 加载模型
    ps_module.prediction_service.load_model()

    # 启动预测服务
    ps_module.prediction_service.start_service()

    print("\n" + "=" * 80)
    print("API端点:")
    print("  GET  http://localhost:5000/api/health   - 健康检查")
    print("  GET  http://localhost:5000/api/status   - 服务状态")
    print("  GET  http://localhost:5000/api/predict  - 最新预测")
    print("  GET  http://localhost:5000/api/history  - 预测历史")
    print("=" * 80)
    print("\n按 Ctrl+C 停止服务\n")

    # 启动API服务器
    run_api_server(host='0.0.0.0', port=5000)


def run_websocket_service():
    """运行WebSocket服务"""
    print("\n" + "=" * 80)
    print("启动WebSocket服务")
    print("=" * 80)

    import asyncio
    from src.realtime.websocket_service import WebSocketPushService

    # 创建服务
    service = WebSocketPushService(host='0.0.0.0', port=8765)

    print("\n" + "=" * 80)
    print("WebSocket地址:")
    print("  ws://localhost:8765")
    print("=" * 80)
    print("\n按 Ctrl+C 停止服务\n")

    # 启动服务
    asyncio.run(service.start())


def run_full_service():
    """运行完整服务（API + WebSocket）"""
    print("\n" + "=" * 80)
    print("启动完整服务")
    print("=" * 80)

    import asyncio
    from src.realtime.websocket_service import WebSocketPushService
    from src.realtime.prediction_service import RealtimePredictionService, run_api_server, prediction_service

    # 创建WebSocket服务
    ws_service = WebSocketPushService(host='0.0.0.0', port=8765)

    # 创建预测服务（集成WebSocket）
    global prediction_service
    from src.realtime import prediction_service as ps_module

    ps_module.prediction_service = RealtimePredictionService(
        model_path='checkpoints/best_model.pth',
        seq_len=60,
        update_interval=60,
        websocket_service=ws_service  # 传入WebSocket服务
    )

    # 加载模型
    ps_module.prediction_service.load_model()

    # 启动预测服务
    ps_module.prediction_service.start_service()

    print("\n" + "=" * 80)
    print("服务地址:")
    print("  REST API:  http://localhost:5000")
    print("  WebSocket: ws://localhost:8765")
    print("  监控界面:  src/realtime/monitor.html")
    print("=" * 80)
    print("\n按 Ctrl+C 停止服务\n")

    # 在单独线程启动API服务器
    api_thread = threading.Thread(
        target=lambda: run_api_server(host='0.0.0.0', port=5000),
        daemon=True
    )
    api_thread.start()

    # 等待API服务启动
    time.sleep(2)

    # 启动WebSocket服务（主线程）
    try:
        asyncio.run(ws_service.start())
    except KeyboardInterrupt:
        print("\n\n服务已停止")
        ps_module.prediction_service.stop_service()


if __name__ == '__main__':
    main()
