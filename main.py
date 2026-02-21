"""
量化交易系统 - 主程序
一键运行全流程：数据获取 -> 策略回测 -> 参数优化 -> 实盘监控

使用方法:
    python main.py --mode backtest              # 回测模式
    python main.py --mode optimize              # 参数优化模式
    python main.py --mode live                  # 实盘监控模式
    python main.py --mode all                   # 完整流程
"""

import argparse
import sys
from datetime import datetime
import logging
import config
from data_get import get_stock_data
from backtest import run_backtest
from learn import optimize_parameters, train_market_classifier
from live_trading import start_live_trading
from risk_control import create_risk_controller

# 配置日志
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format=config.LOG_FORMAT,
    datefmt=config.LOG_DATE_FORMAT,
    handlers=[
        logging.FileHandler(config.LOG_FILE, encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def print_banner():
    """打印系统横幅"""
    banner = """
    ╔═══════════════════════════════════════════════════════════╗
    ║                                                           ║
    ║           量化交易系统 v1.0                               ║
    ║           Quantitative Trading System                     ║
    ║                                                           ║
    ║           交易标的: 沪深300ETF (510300)                   ║
    ║           策略类型: 均线交叉 + 成交量验证                 ║
    ║                                                           ║
    ╚═══════════════════════════════════════════════════════════╝
    """
    print(banner)


def mode_backtest(args):
    """回测模式"""
    print("\n" + "=" * 60)
    print("回测模式".center(60))
    print("=" * 60)

    logger.info("开始回测...")

    # 运行回测
    engine = run_backtest(
        strategy_name=args.strategy,
        start_date=args.start_date,
        end_date=args.end_date,
        plot=True,
        export=True
    )

    print("\n回测完成！")
    print(f"报告已保存至: {config.REPORTS_DIR}")
    print(f"图表已保存至: {config.CHARTS_DIR}")

    return engine


def mode_optimize(args):
    """参数优化模式"""
    print("\n" + "=" * 60)
    print("参数优化模式".center(60))
    print("=" * 60)

    logger.info("开始参数优化...")

    # 选择优化方法
    method = args.optimize_method

    if method == 'grid':
        print("\n使用网格搜索优化参数...")
        best_params = optimize_parameters(
            method='grid',
            start_date=args.start_date,
            end_date=args.end_date,
            objective=args.objective
        )
    elif method == 'genetic':
        print("\n使用遗传算法优化参数...")
        best_params = optimize_parameters(
            method='genetic',
            start_date=args.start_date,
            end_date=args.end_date,
            objective=args.objective,
            max_iter=args.max_iter,
            pop_size=args.pop_size
        )
    else:
        print(f"未知的优化方法: {method}")
        return None

    print("\n优化完成！")
    print(f"最优参数: {best_params}")
    print(f"优化结果已保存至: {config.REPORTS_DIR}")

    # 使用最优参数运行回测
    if args.test_best:
        print("\n使用最优参数运行回测...")
        engine = run_backtest(
            strategy_name=args.strategy,
            start_date=args.start_date,
            end_date=args.end_date,
            short_period=best_params.get('short_ma', config.SHORT_MA_PERIOD),
            long_period=best_params.get('long_ma', config.LONG_MA_PERIOD),
            volume_threshold=best_params.get('volume_threshold', config.VOLUME_THRESHOLD),
            stop_loss=best_params.get('stop_loss', config.STOP_LOSS_PCT),
            take_profit=best_params.get('take_profit', config.TAKE_PROFIT_PCT),
            plot=True,
            export=True
        )

    return best_params


def mode_live(args):
    """实盘监控模式"""
    print("\n" + "=" * 60)
    print("实盘监控模式".center(60))
    print("=" * 60)

    # 确认风险提示
    print("\n[风险提示]")
    print("1. 实盘交易存在风险，请谨慎操作")
    print("2. 建议先使用模拟模式测试")
    print("3. 请确保已配置券商API（config.py中的BROKER_API）")
    print("4. 按Ctrl+C可以停止监控\n")

    if args.simulation:
        print("当前为模拟模式")
        mode = 'simulation'
    else:
        confirm = input("确认启动实盘交易？(yes/no): ")
        if confirm.lower() != 'yes':
            print("已取消")
            return
        mode = 'live'

    logger.info(f"启动实盘交易: {mode}模式")

    # 启动实盘交易
    engine = start_live_trading(mode=mode)

    return engine


def mode_all(args):
    """完整流程模式"""
    print("\n" + "=" * 60)
    print("完整流程模式".center(60))
    print("=" * 60)

    # 1. 数据获取
    print("\n【步骤1/5】数据获取...")
    data = get_stock_data(
        symbol=args.symbol,
        start_date=args.start_date,
        end_date=args.end_date
    )
    print(f"[OK] 数据获取完成，共{len(data)}条记录")

    # 2. 策略回测
    print("\n【步骤2/5】策略回测...")
    engine = run_backtest(
        strategy_name=args.strategy,
        start_date=args.start_date,
        end_date=args.end_date,
        plot=True,
        export=True
    )
    print("[OK] 回测完成")

    # 3. 参数优化（可选）
    if args.skip_optimize:
        print("\n【步骤3/5】参数优化 - 已跳过")
        best_params = None
    else:
        print("\n【步骤3/5】参数优化...")
        best_params = optimize_parameters(
            method='grid',
            start_date=args.start_date,
            end_date=args.end_date,
            objective='sharpe'
        )
        print(f"[OK] 参数优化完成: {best_params}")

    # 4. 市场风格识别
    print("\n【步骤4/5】市场风格识别...")
    classifier = train_market_classifier(data)
    style = classifier.predict(data)
    print(f"[OK] 当前市场风格: {'趋势市' if style == 1 else '震荡市'}")

    # 5. 实盘监控（可选）
    if args.skip_live:
        print("\n【步骤5/5】实盘监控 - 已跳过")
    else:
        print("\n【步骤5/5】实盘监控...")
        confirm = input("是否启动实盘监控？(yes/no): ")
        if confirm.lower() == 'yes':
            start_live_trading(mode='simulation')

    print("\n" + "=" * 60)
    print("完整流程执行完毕！")
    print("=" * 60)


def mode_web(args):
    """Web界面模式"""
    print("\n" + "=" * 60)
    print("Web监控面板".center(60))
    print("=" * 60)

    logger.info("启动Web监控面板...")

    try:
        import subprocess
        port = args.port

        print(f"\n正在启动Web服务...")
        print(f"访问地址: http://localhost:{port}")
        print("按 Ctrl+C 停止服务\n")

        # 运行Streamlit应用
        subprocess.run([
            sys.executable, "-m", "streamlit", "run",
            "web_dashboard.py",
            "--server.port", str(port),
            "--server.headless", "true"
        ])

    except KeyboardInterrupt:
        print("\n\nWeb服务已停止")
    except Exception as e:
        logger.error(f"Web服务启动失败: {e}")
        print(f"\n错误: {e}")
        print("请确保已安装streamlit: pip install streamlit")


def main():
    """主函数"""
    # 打印横幅
    print_banner()

    # 解析命令行参数
    parser = argparse.ArgumentParser(
        description='量化交易系统 - 一键运行',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  python main.py --mode backtest                    # 回测模式
  python main.py --mode optimize --method genetic   # 遗传算法优化
  python main.py --mode live --simulation           # 模拟交易
  python main.py --mode all                         # 完整流程
        """
    )

    # 基本参数
    parser.add_argument('--mode', type=str, default='backtest',
                       choices=['backtest', 'optimize', 'live', 'all', 'web'],
                       help='运行模式')

    parser.add_argument('--symbol', type=str, default=config.SYMBOL,
                       help='交易标的代码')

    parser.add_argument('--symbols', type=str, nargs='+',
                       default=None,
                       help='多个交易标的列表（空格分隔）')

    parser.add_argument('--strategy', type=str, default='ma_cross',
                       choices=['ma_cross', 'bollinger', 'macd', 'kdj', 'turtle'],
                       help='策略类型')

    parser.add_argument('--start-date', type=str, default=config.BACKTEST_START_DATE,
                       help='回测开始日期 (YYYY-MM-DD)')

    parser.add_argument('--end-date', type=str, default=config.BACKTEST_END_DATE,
                       help='回测结束日期 (YYYY-MM-DD)')

    # 优化参数
    parser.add_argument('--optimize-method', type=str, default='grid',
                       choices=['grid', 'genetic'],
                       help='优化方法')

    parser.add_argument('--objective', type=str, default='sharpe',
                       choices=['sharpe', 'return', 'drawdown'],
                       help='优化目标')

    parser.add_argument('--max-iter', type=int, default=50,
                       help='遗传算法最大迭代次数')

    parser.add_argument('--pop-size', type=int, default=15,
                       help='遗传算法种群大小')

    parser.add_argument('--test-best', action='store_true',
                       help='使用最优参数运行回测')

    # 实盘参数
    parser.add_argument('--simulation', action='store_true',
                       help='模拟交易模式')

    # Web参数
    parser.add_argument('--port', type=int, default=8501,
                       help='Web服务端口')

    # 流程控制
    parser.add_argument('--skip-optimize', action='store_true',
                       help='跳过参数优化')

    parser.add_argument('--skip-live', action='store_true',
                       help='跳过实盘监控')

    args = parser.parse_args()

    # 验证配置
    try:
        config.validate_config()
    except ValueError as e:
        print(f"配置错误: {e}")
        sys.exit(1)

    # 根据模式执行
    try:
        if args.mode == 'backtest':
            mode_backtest(args)
        elif args.mode == 'optimize':
            mode_optimize(args)
        elif args.mode == 'live':
            mode_live(args)
        elif args.mode == 'web':
            mode_web(args)
        elif args.mode == 'all':
            mode_all(args)
        else:
            print(f"未知的运行模式: {args.mode}")
            sys.exit(1)

    except KeyboardInterrupt:
        print("\n\n用户中断程序")
        logger.info("用户中断程序")
    except Exception as e:
        print(f"\n程序执行出错: {e}")
        logger.error(f"程序执行出错: {e}", exc_info=True)
        sys.exit(1)

    print("\n程序执行完毕")


if __name__ == '__main__':
    main()
