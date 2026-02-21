"""
微信推送演示服务（使用模拟数据）
"""
import sys
sys.path.append('C:/Users/55155/quant_trading_pdf')

import logging
import time
import random
from datetime import datetime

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

UPDATE_INTERVAL = 60  # 60秒推送一次

print('=' * 80)
print('AI Trading System - WeChat Push Demo')
print('=' * 80)
print()
print('Configuration:')
print(f'  Update Interval: {UPDATE_INTERVAL} seconds')
print(f'  Push Mode: BUY/SELL only')
print(f'  Data: Simulated (for demo)')
print('=' * 80)
print()

# 创建推送服务
wechat_pusher = ServerChanPusher(SENDKEY)

print('Service started')
print('You will receive predictions on WeChat every 60 seconds')
print()
print('Press Ctrl+C to stop')
print()

# 推送循环
try:
    count = 0
    while True:
        count += 1

        # 生成模拟预测
        prediction_value = random.uniform(-0.05, 0.05)

        if prediction_value > 0.01:
            signal = 'BUY'
            confidence = min(abs(prediction_value) * 100, 100)
        elif prediction_value < -0.01:
            signal = 'SELL'
            confidence = min(abs(prediction_value) * 100, 100)
        else:
            signal = 'HOLD'
            confidence = 50

        result = {
            'status': 'success',
            'timestamp': datetime.now().isoformat(),
            'prediction': float(prediction_value),
            'signal': signal,
            'confidence': float(confidence),
            'current_price': 3.5 + random.uniform(-0.1, 0.1)
        }

        logger.info(f'[{count}] Prediction: {signal} (confidence: {confidence:.2f}%)')

        # 仅推送BUY/SELL
        if signal in ['BUY', 'SELL']:
            logger.info(f'Pushing to WeChat: {signal}')
            if wechat_pusher.send_prediction(result):
                logger.info('WeChat push: SUCCESS')
            else:
                logger.error('WeChat push: FAILED')
        else:
            logger.info(f'Skip push: {signal} (only push BUY/SELL)')

        # 等待下一次
        logger.info(f'Waiting {UPDATE_INTERVAL} seconds for next prediction...')
        time.sleep(UPDATE_INTERVAL)

except KeyboardInterrupt:
    print('\n\nService stopped')
