#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
修复下载问题的简单脚本
1. 使用已有的405只股票列表
2. 降低并发数到2
3. 添加延迟避免API限流
"""

import sys
import time
import logging
from pathlib import Path
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
import json

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/download_fixed.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def download_stock(code, start_date, end_date):
    """下载单只股票"""
    try:
        time.sleep(0.6)  # API限流延迟
        
        from tushare_data import TushareDataFetcher
        fetcher = TushareDataFetcher()
        
        if not fetcher.pro:
            return False, '无API'
            
        # 计算天数
        from datetime import datetime
        start = datetime.strptime(start_date, '%Y%m%d')
        end = datetime.strptime(end_date, '%Y%m%d')
        days = (end - start).days
        
        data = fetcher.fetch_stock_data(code, days=days)
        if data is not None and len(data) > 0:
            # 保存
            output_dir = Path('data/historical_data')
            output_dir.mkdir(parents=True, exist_ok=True)
            safe_code = code.replace('.', '_')
            output_file = output_dir / f'{safe_code}.csv'
            data.to_csv(output_file, index=False)
            return True, len(data)
        return False, '无数据'
    except Exception as e:
        return False, str(e)

def main():
    logger.info('='*80)
    logger.info('开始下载股票数据（修复版）')
    logger.info('='*80)
    
    # 加载405只股票列表
    stock_file = Path('data/stock_list_extended.json')
    with open(stock_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
        stock_list = data.get('全部', [])
    
    logger.info(f'股票总数: {len(stock_list)}')
    logger.info(f'并发数: 2')
    logger.info(f'请求延迟: 0.6秒')
    logger.info('='*80)
    
    start_date = '20250101'
    end_date = datetime.now().strftime('%Y%m%d')
    
    success = 0
    failed = 0
    start_time = time.time()
    
    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = {executor.submit(download_stock, code, start_date, end_date): code 
                  for code in stock_list}
        
        completed = 0
        for future in as_completed(futures):
            code = futures[future]
            completed += 1
            
            try:
                ok, info = future.result()
                if ok:
                    success += 1
                    logger.info(f'✓ {code} - {info}条')
                else:
                    failed += 1
                    logger.warning(f'✗ {code} - {info}')
            except Exception as e:
                failed += 1
                logger.error(f'✗ {code} - 异常: {e}')
            
            # 每50个显示进度
            if completed % 50 == 0:
                elapsed = time.time() - start_time
                speed = completed / elapsed if elapsed > 0 else 0
                remaining = (len(stock_list) - completed) / speed if speed > 0 else 0
                logger.info(f'进度: {completed}/{len(stock_list)} ({completed/len(stock_list)*100:.1f}%) - 成功:{success} 失败:{failed} - 剩余:{remaining/60:.1f}分钟')
    
    elapsed = time.time() - start_time
    logger.info('='*80)
    logger.info('下载完成')
    logger.info(f'总计: {len(stock_list)}')
    logger.info(f'成功: {success}')
    logger.info(f'失败: {failed}')
    logger.info(f'耗时: {elapsed/60:.1f}分钟')
    logger.info('='*80)

if __name__ == '__main__':
    main()
