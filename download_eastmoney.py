"""
使用东方财富API直接下载历史数据（备用方案）
"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import requests
import pandas as pd
import time
from pathlib import Path
import json
from datetime import datetime

def download_stock_eastmoney(symbol, start_date='20250816', end_date='20260212'):
    """
    使用东方财富API下载股票历史数据

    参数:
        symbol: 股票代码 (如 sh600519 或 600519)
        start_date: 开始日期 (YYYYMMDD)
        end_date: 结束日期 (YYYYMMDD)
    """
    # 转换代码格式
    if symbol.startswith('sh'):
        code = symbol[2:]
        market = '1'  # 上海
    elif symbol.startswith('sz'):
        code = symbol[2:]
        market = '0'  # 深圳
    else:
        code = symbol
        if code.startswith('6'):
            market = '1'
        else:
            market = '0'

    # 东方财富API
    url = f'http://push2his.eastmoney.com/api/qt/stock/kline/get'

    params = {
        'secid': f'{market}.{code}',
        'fields1': 'f1,f2,f3,f4,f5,f6',
        'fields2': 'f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61',
        'klt': '101',  # 日K
        'fqt': '1',    # 前复权
        'beg': start_date,
        'end': end_date,
        'ut': 'fa5fd1943c7b386f172d6893dbfba10b',
    }

    try:
        response = requests.get(url, params=params, timeout=10)
        data = response.json()

        if data['data'] is None:
            return None

        klines = data['data']['klines']

        if not klines:
            return None

        # 解析数据
        records = []
        for line in klines:
            parts = line.split(',')
            records.append({
                '日期': parts[0],
                '股票代码': code,
                '开盘': float(parts[1]),
                '收盘': float(parts[2]),
                '最高': float(parts[3]),
                '最低': float(parts[4]),
                '成交量': float(parts[5]),
                '成交额': float(parts[6]),
                '振幅': float(parts[7]),
                '涨跌幅': float(parts[8]),
                '涨跌额': float(parts[9]),
                '换手率': float(parts[10]),
                'symbol': symbol if symbol.startswith(('sh', 'sz')) else f'{"sh" if market == "1" else "sz"}{code}'
            })

        df = pd.DataFrame(records)
        return df

    except Exception as e:
        print(f'下载失败: {e}')
        return None


def download_all_stocks_eastmoney(stock_list, output_dir='data/historical_data'):
    """使用东方财富API下载所有股票"""
    output_dir = Path(output_dir)
    output_dir.mkdir(exist_ok=True, parents=True)

    print('=' * 80)
    print('使用东方财富API下载历史数据')
    print('=' * 80)
    print(f'股票数量: {len(stock_list)}')
    print(f'输出目录: {output_dir}')
    print('=' * 80)
    print()

    success = 0
    failed = 0
    failed_list = []

    start_time = time.time()

    for i, symbol in enumerate(stock_list):
        try:
            df = download_stock_eastmoney(symbol)

            if df is not None and len(df) > 0:
                output_file = output_dir / f"{symbol}.csv"
                df.to_csv(output_file, index=False, encoding='utf-8-sig')
                success += 1

                if (i + 1) % 10 == 0:
                    elapsed = time.time() - start_time
                    avg_time = elapsed / (i + 1)
                    remaining = avg_time * (len(stock_list) - i - 1)
                    print(f'进度: {i+1}/{len(stock_list)} - '
                          f'成功: {success}, 失败: {failed} - '
                          f'预计剩余: {remaining/60:.1f}分钟')
            else:
                failed += 1
                failed_list.append(symbol)

            # 延迟0.5秒（东方财富API限制较宽松）
            time.sleep(0.5)

        except Exception as e:
            failed += 1
            failed_list.append(symbol)
            print(f'  {symbol}: 异常 - {e}')

    elapsed_time = time.time() - start_time

    print()
    print('=' * 80)
    print('下载完成！')
    print('=' * 80)
    print(f'总耗时: {elapsed_time/60:.1f} 分钟')
    print(f'成功: {success}/{len(stock_list)} ({success/len(stock_list)*100:.1f}%)')
    print(f'失败: {failed}/{len(stock_list)}')

    # 保存报告
    report = {
        'download_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'api_source': 'eastmoney',
        'total_stocks': len(stock_list),
        'success_count': success,
        'failed_count': failed,
        'success_rate': f'{success/len(stock_list)*100:.1f}%',
        'elapsed_time_minutes': f'{elapsed_time/60:.1f}',
        'failed_stocks': failed_list
    }

    report_file = output_dir / 'download_report_eastmoney.json'
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(f'\n下载报告已保存: {report_file}')

    return success, failed, failed_list


if __name__ == '__main__':
    # 测试下载
    print('测试东方财富API...\n')

    test_stocks = ['sh600519', 'sz000001', 'sh600036']

    for symbol in test_stocks:
        print(f'测试 {symbol}...')
        df = download_stock_eastmoney(symbol)
        if df is not None:
            print(f'  ✓ 成功: {len(df)} 条记录')
            print(f'  日期范围: {df["日期"].min()} 至 {df["日期"].max()}')
        else:
            print(f'  ✗ 失败')
        print()
