import sys
sys.path.append('C:/Users/55155/quant_trading_pdf')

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
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 配置
import os
SENDKEY = os.getenv('WECHAT_SENDKEY', '')  # 从环境变量读取
if not SENDKEY:
    print("错误: 未配置 WECHAT_SENDKEY 环境变量")
    print("请在 .env 文件中设置或运行: set WECHAT_SENDKEY=your_key")
    sys.exit(1)

PUSH_ALL = False  # False=仅推送BUY/SELL, True=推送所有信号
UPDATE_INTERVAL = 60  # 60秒更新一次

print('=' * 80)
print('AI Quantitative Trading System - WeChat Push Service')
print('=' * 80)
print()
print('Configuration:')
print(f'  Update Interval: {UPDATE_INTERVAL} seconds')
print(f'  Push Mode: {"All signals" if PUSH_ALL else "BUY/SELL only"}')
print(f'  WeChat Push: Enabled')
print('=' * 80)
print()

# 检查模型
model_path = Path('checkpoints/best_model.pth')
if not model_path.exists():
    print('ERROR: Model file not found')
    print(f'Path: {model_path}')
    exit(1)

print('Model file check: OK')
print()

# 创建服务
wechat_pusher = ServerChanPusher(SENDKEY)
prediction_service = RealtimePredictionService(
    model_path='checkpoints/best_model.pth',
    seq_len=60,
    update_interval=UPDATE_INTERVAL
)

# 加载模型
print('Loading model...')
prediction_service.load_model()
print('Model loaded successfully')
print()

# 预测循环
def prediction_loop():
    logger.info('Starting prediction loop')
    prediction_service.is_running = True

    while prediction_service.is_running:
        try:
            # 获取数据并预测
            data = prediction_service.fetch_realtime_data()

            if data is not None:
                result = prediction_service.predict(data)
                prediction_service.last_update_time = datetime.now()

                if result.get('status') == 'success':
                    signal = result.get('signal')
                    confidence = result.get('confidence')

                    logger.info(f'Prediction: {signal} (confidence: {confidence:.2f}%)')

                    # 推送到微信
                    should_push = PUSH_ALL or signal in ['BUY', 'SELL']

                    if should_push:
                        logger.info(f'Pushing to WeChat: {signal}')
                        if wechat_pusher.send_prediction(result):
                            logger.info('WeChat push: SUCCESS')
                        else:
                            logger.error('WeChat push: FAILED')
                    else:
                        logger.info(f'Skip push: {signal} (only push BUY/SELL)')

            time.sleep(UPDATE_INTERVAL)

        except Exception as e:
            logger.error(f'Prediction loop error: {e}')
            import traceback
            traceback.print_exc()
            time.sleep(UPDATE_INTERVAL)

# 启动预测线程
prediction_thread = threading.Thread(target=prediction_loop, daemon=True)
prediction_thread.start()

print('=' * 80)
print('Service Started')
print('=' * 80)
print()
print('Service is running...')
print('You will receive predictions on WeChat every 60 seconds')
print()
print('Press Ctrl+C to stop')
print()

# 保持运行
try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    print('\n\nStopping service...')
    prediction_service.is_running = False
    print('Service stopped')
