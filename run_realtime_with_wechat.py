"""
集成Server酱微信推送的实时服务
"""

import sys
sys.path.append('C:\\Users\\55155\\quant_trading_pdf')

import logging
import time
import threading
from datetime import datetime
from pathlib import Path

from src.realtime.prediction_service import RealtimePredictionService
from src.realtime.serverchan_pusher import ServerChanPusher

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """主函数"""
    print("=" * 80)
    print("AI量化交易系统 - 微信推送服务")
    print("=" * 80)
    print()
    print("功能:")
    print("  ✓ 实时预测服务")
    print("  ✓ 微信推送通知 (Server酱)")
    print("  ✓ 自动运行")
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
        return

    print("✓ 模型文件检查通过")
    print()

    # 获取Server酱SendKey
    print("=" * 80)
    print("Server酱配置")
    print("=" * 80)
    print()
    print("如果还没有SendKey，请访问: https://sct.ftqq.com/")
    print("1. 微信扫码登录")
    print("2. 复制SendKey")
    print()

    sendkey = input("请输入您的SendKey (直接回车跳过微信推送): ").strip()
    print()

    # 创建推送服务
    wechat_pusher = None
    if sendkey:
        wechat_pusher = ServerChanPusher(sendkey)
        print("测试微信推送...")
        if wechat_pusher.send_test_message():
            print("✓ 微信推送配置成功！请检查微信")
        else:
            print("✗ 微信推送测试失败，将继续运行但不推送")
            wechat_pusher = None
        print()
    else:
        print("跳过微信推送配置")
        print()

    # 推送设置
    print("=" * 80)
    print("推送设置")
    print("=" * 80)
    print()
    print("推送模式:")
    print("  1. 推送所有信号 (每60秒)")
    print("  2. 仅推送重要信号 (BUY/SELL)")
    print()

    mode = input("请选择模式 (1/2, 默认2): ").strip() or "2"
    push_all = (mode == "1")
    print()

    if push_all:
        print("✓ 将推送所有信号")
    else:
        print("✓ 仅推送重要信号 (BUY/SELL)")
    print()

    # 创建预测服务
    print("=" * 80)
    print("启动服务")
    print("=" * 80)
    print()

    prediction_service = RealtimePredictionService(
        model_path='checkpoints/best_model.pth',
        seq_len=60,
        update_interval=60  # 每60秒更新
    )

    # 加载模型
    print("加载模型...")
    prediction_service.load_model()
    print("✓ 模型加载完成")
    print()

    # 启动预测循环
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

                    if result.get('status') == 'success':
                        signal = result.get('signal')
                        confidence = result.get('confidence')

                        logger.info(f"预测完成: {signal} (置信度: {confidence:.2f}%)")

                        # 推送到微信
                        if wechat_pusher:
                            should_push = push_all or signal in ['BUY', 'SELL']

                            if should_push:
                                logger.info(f"推送到微信: {signal}")
                                if wechat_pusher.send_prediction(result):
                                    logger.info("✓ 微信推送成功")
                                else:
                                    logger.error("✗ 微信推送失败")
                            else:
                                logger.info(f"跳过推送: {signal} (仅推送BUY/SELL)")

                # 等待下一次更新
                time.sleep(prediction_service.update_interval)

            except Exception as e:
                logger.error(f"预测循环错误: {e}")
                import traceback
                traceback.print_exc()
                time.sleep(prediction_service.update_interval)

    # 启动预测线程
    prediction_thread = threading.Thread(target=prediction_loop, daemon=True)
    prediction_thread.start()

    print("=" * 80)
    print("服务已启动")
    print("=" * 80)
    print()
    print("服务信息:")
    print(f"  更新频率: 每60秒")
    print(f"  微信推送: {'已启用' if wechat_pusher else '未启用'}")
    print(f"  推送模式: {'所有信号' if push_all else '仅BUY/SELL'}")
    print()
    print("=" * 80)
    print()
    print("按 Ctrl+C 停止服务")
    print()

    # 保持运行
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n\n停止服务...")
        prediction_service.is_running = False
        print("服务已停止")


if __name__ == '__main__':
    main()
