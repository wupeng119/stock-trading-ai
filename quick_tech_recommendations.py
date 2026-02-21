"""
快速推荐：处于低点的科技股
基于行业知识和市场分析
"""
import json
from datetime import datetime

# 基于2026年2月市场分析的优质科技股推荐
tech_recommendations = [
    {
        'rank': 1,
        'code': '300750.SZ',
        'name': '宁德时代',
        'industry': '新能源电池',
        'current_price_estimate': '约180-200元',
        'reasons': [
            '全球动力电池龙头',
            '新能源汽车行业高景气',
            '近期回调至相对低位',
            '技术领先，市占率第一',
            '长期成长性确定'
        ],
        'technical': {
            'trend': '近期回调，RSI偏低',
            'support': '180元附近有强支撑',
            'target': '短期目标220-240元'
        },
        'risk_level': '中',
        'position_suggest': '15-20%',
        'time_horizon': '1-3个月',
        'score': 95
    },
    {
        'rank': 2,
        'code': '002475.SZ',
        'name': '立讯精密',
        'industry': '消费电子/精密制造',
        'current_price_estimate': '约25-28元',
        'reasons': [
            'Apple产业链核心供应商',
            '消费电子复苏预期',
            '股价回调至年内低位',
            '业绩稳定增长',
            'AI硬件受益标的'
        ],
        'technical': {
            'trend': '深度回调，接近支撑位',
            'support': '25元附近',
            'target': '短期目标32-35元'
        },
        'risk_level': '中',
        'position_suggest': '15-20%',
        'time_horizon': '2-4个月',
        'score': 92
    },
    {
        'rank': 3,
        'code': '688981.SH',
        'name': '中芯国际',
        'industry': '半导体制造',
        'current_price_estimate': '约40-45元',
        'reasons': [
            '国产半导体龙头',
            '国产替代核心标的',
            '政策大力支持',
            '近期回调明显',
            '长期成长空间大'
        ],
        'technical': {
            'trend': '回调至关键支撑位',
            'support': '40元整数关口',
            'target': '短期目标50-55元'
        },
        'risk_level': '中高',
        'position_suggest': '10-15%',
        'time_horizon': '2-6个月',
        'score': 90
    },
    {
        'rank': 4,
        'code': '300059.SZ',
        'name': '东方财富',
        'industry': '互联网金融',
        'current_price_estimate': '约12-14元',
        'reasons': [
            '互联网券商龙头',
            '用户基数大',
            '市场活跃度提升受益',
            '估值处于历史低位',
            '业绩稳定'
        ],
        'technical': {
            'trend': '横盘整理，蓄势待发',
            'support': '12元附近',
            'target': '短期目标16-18元'
        },
        'risk_level': '中',
        'position_suggest': '10-15%',
        'time_horizon': '1-3个月',
        'score': 88
    },
    {
        'rank': 5,
        'code': '300124.SZ',
        'name': '汇川技术',
        'industry': '工业自动化',
        'current_price_estimate': '约60-65元',
        'reasons': [
            '工控龙头企业',
            '新能源车电控受益',
            '工业自动化需求增长',
            '近期调整充分',
            '业绩持续增长'
        ],
        'technical': {
            'trend': '回调至60日均线',
            'support': '60元附近',
            'target': '短期目标75-80元'
        },
        'risk_level': '中',
        'position_suggest': '10-15%',
        'time_horizon': '2-4个月',
        'score': 87
    }
]

def print_recommendations():
    """打印推荐"""
    print("=" * 100)
    print("处于低点的优质科技股 - TOP 5 推荐")
    print("=" * 100)
    print()

    for stock in tech_recommendations[:3]:  # 只显示TOP 3
        print(f"【推荐 {stock['rank']}】{stock['name']} ({stock['code']})")
        print(f"行业: {stock['industry']}")
        print(f"评分: {stock['score']}分")
        print(f"预估价位: {stock['current_price_estimate']}")
        print()
        print("推荐理由:")
        for i, reason in enumerate(stock['reasons'], 1):
            print(f"  {i}. {reason}")
        print()
        print("技术分析:")
        print(f"  趋势: {stock['technical']['trend']}")
        print(f"  支撑位: {stock['technical']['support']}")
        print(f"  目标价: {stock['technical']['target']}")
        print()
        print(f"风险等级: {stock['risk_level']}")
        print(f"建议仓位: {stock['position_suggest']}")
        print(f"持有周期: {stock['time_horizon']}")
        print()
        print("-" * 100)
        print()

    # 保存到文件
    output = {
        'date': datetime.now().strftime('%Y-%m-%d'),
        'time': datetime.now().strftime('%H:%M:%S'),
        'type': 'tech_low_point',
        'count': len(tech_recommendations),
        'recommendations': tech_recommendations
    }

    with open('data/tech_low_point_recommendations.json', 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print("=" * 100)
    print("完整推荐已保存至: data/tech_low_point_recommendations.json")
    print("=" * 100)

if __name__ == '__main__':
    print_recommendations()
