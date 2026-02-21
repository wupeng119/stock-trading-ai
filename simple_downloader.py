#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
简单稳定的股票数据下载器
解决API限流问题
"""

import time
import logging
from pathlib import Path
from datetime import datetime
import json

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/simple_download.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def convert_code_format(code):
    """转换股票代码格式: sh600000 -> 600000.SH, sz000001 -> 000001.SZ"""
    if code.startswith('sh'):
        return code[2:] + '.SH'
    elif code.startswith('sz'):
        return code[2:] + '.SZ'
    return code

def download_with_retry(code, start_date, end_date, max_retries=3):
    """带重试的下载"""
    # 转换代码格式
    ts_code = convert_code_format(code)

    for attempt in range(max_retries):
        try:
            # API限流延迟
            time.sleep(1.2)  # 每次请求间隔1.2秒

            from tushare_data import TushareDataFetcher
            fetcher = TushareDataFetcher()

            if not fetcher.pro:
                return False, 'Tushare API未配置'

            # 计算天数
            start = datetime.strptime(start_date, '%Y%m%d')
            end = datetime.strptime(end_date, '%Y%m%d')
            days = (end - start).days

            # 下载数据（使用转换后的代码）
            data = fetcher.fetch_stock_data(ts_code, days=days)
            
            if data is not None and len(data) > 0:
                # 保存
                output_dir = Path('data/historical_data')
                output_dir.mkdir(parents=True, exist_ok=True)
                safe_code = code.replace('.', '_')
                output_file = output_dir / f'{safe_code}.csv'
                data.to_csv(output_file, index=False)
                return True, len(data)
            else:
                if attempt < max_retries - 1:
                    logger.debug(f'{code} 无数据，重试 {attempt+1}/{max_retries}')
                    time.sleep(2)  # 重试前等待2秒
                    continue
                return False, '无数据'
                
        except Exception as e:
            if attempt < max_retries - 1:
                logger.debug(f'{code} 错误: {e}，重试 {attempt+1}/{max_retries}')
                time.sleep(2)
                continue
            return False, str(e)
    
    return False, '重试失败'

def main():
    logger.info('='*80)
    logger.info('开始下载股票数据（单线程稳定版）')
    logger.info('='*80)
    
    # 加载405只股票列表
    stock_file = Path('data/stock_list_extended.json')
    with open(stock_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
        all_stocks = data.get('全部', [])
    
    logger.info(f'股票总数: {len(all_stocks)}')
    logger.info(f'并发模式: 单线程（避免API限流）')
    logger.info(f'请求延迟: 1.2秒/次')
    logger.info('='*80)
    
    start_date = '20250101'
    end_date = datetime.now().strftime('%Y%m%d')
    
    success = 0
    failed = 0
    start_time = time.time()
    
    for i, code in enumerate(all_stocks, 1):
        ok, info = download_with_retry(code, start_date, end_date)
        
        if ok:
            success += 1
            logger.info(f'✓ [{i}/{len(all_stocks)}] {code} - {info}条')
        else:
            failed += 1
            logger.warning(f'✗ [{i}/{len(all_stocks)}] {code} - {info}')
        
        # 每50个显示进度
        if i % 50 == 0:
            elapsed = time.time() - start_time
            speed = i / elapsed if elapsed > 0 else 0
            remaining = (len(all_stocks) - i) / speed if speed > 0 else 0
            logger.info(f'进度: {i}/{len(all_stocks)} ({i/len(all_stocks)*100:.1f}%) - 成功:{success} 失败:{failed} - 剩余:{remaining/60:.1f}分钟')
    
    elapsed = time.time() - start_time
    logger.info('='*80)
    logger.info('下载完成')
    logger.info(f'总计: {len(all_stocks)}')
    logger.info(f'成功: {success}')
    logger.info(f'失败: {failed}')
    logger.info(f'成功率: {success/len(all_stocks)*100:.1f}%')
    logger.info(f'耗时: {elapsed/60:.1f}分钟')
    logger.info('='*80)
    
    # 保存报告
    report = {
        'total': len(all_stocks),
        'success': success,
        'failed': failed,
        'success_rate': success / len(all_stocks) * 100,
        'elapsed_minutes': elapsed / 60,
        'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }
    
    report_file = Path('data/historical_data/download_report.json')
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    
    logger.info(f'报告已保存: {report_file}')

if __name__ == '__main__':
    main()
