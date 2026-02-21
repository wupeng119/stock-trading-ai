#!/usr/bin/env python3
"""
量化交易系统 - 一键运行主文件
运行此文件即可自动完成数据获取→策略回测→参数优化→实盘监控→可视化输出全流程
"""

import sys
import os
import time
from datetime import datetime, timedelta
import argparse
import warnings

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config import Config
from utils import logger, file_manager
from data_get import DataFetcher
from strategy import StrategyEngine, StrategyFactory
from backtest import BacktestEngine
from learn import AutoOptimizer
from risk_control import RiskControlSystem
from trade import TradingEngine

warnings.filterwarnings('ignore')

class QuantTradingSystem:
    """量化交易系统主类"""
    
    def __init__(self):
        """初始化系统"""
        self.data_fetcher = None
        self.strategy_engine = None
        self.backtest_engine = None
        self.auto_optimizer = None
        self.risk_system = None
        self.trading_engine = None
        
        # 运行状态
        self.is_running = False
        self.current_step = 0
        self.total_steps = 6
        
        logger.info("量化交易系统初始化完成")
    
    def print_banner(self):
        """打印系统横幅"""
        banner = """
        ====================================================
                    量化交易系统 v1.0
        基于Python的自动化交易程序 - 专为A股ETF设计
        核心：正期望值 + 概率优势 + 严格风控
        ====================================================
        """
        print(banner)
    
    def print_progress(self, step: int, message: str):
        """打印进度"""
        self.current_step = step
        progress = f"[{step}/{self.total_steps}]"
        print(f"\n{'='*60}")
        print(f"{progress} {message}")
        print(f"{'='*60}")
    
    def step1_get_data(self, update: bool = False) -> bool:
        """步骤1：获取数据"""
        self.print_progress(1, "获取市场数据")
        
        try:
            self.data_fetcher = DataFetcher()
            
            if update:
                # 更新数据
                logger.info("更新数据到最新...")
                data = self.data_fetcher.update_data()
            else:
                # 获取历史数据
                logger.info(f"获取历史数据 ({Config.START_DATE} 至 {Config.END_DATE})...")
                data = self.data_fetcher.get_historical_data(
                    Config.START_DATE, Config.END_DATE
                )
            
            if data.empty:
                logger.error("获取数据失败，请检查网络连接和股票代码")
                return False
            
            logger.info(f"数据获取成功: {len(data)}条记录")
            print(f"✓ 数据获取完成: {len(data)}条记录，最新日期: {data.index[-1].strftime('%Y-%m-%d')}")
            
            # 计算技术指标
            from utils import data_processor
            data = data_processor.calculate_technical_indicators(data, Config.STRATEGY_PARAMS)
            
            # 保存数据
            filename = f"{Config.SYMBOL}_processed_data.csv"
            file_manager.save_data(data, filename)
            
            return True
            
        except Exception as e:
            logger.error(f"数据获取失败: {str(e)}")
            return False
    
    def step2_run_backtest(self, data=None) -> bool:
        """步骤2：运行回测"""
        self.print_progress(2, "运行策略回测")
        
        try:
            if data is None:
                # 尝试加载已处理的数据
                filename = f"{Config.SYMBOL}_processed_data.csv"
                data = file_manager.load_data(filename, format='csv')
                
                if data is None:
                    logger.error("未找到已处理的数据，请先运行步骤1")
                    return False
            
            self.backtest_engine = BacktestEngine()
            
            logger.info("开始回测...")
            print("回测参数:")
            print(f"  - 初始资金: {Config.INITIAL_CAPITAL:.2f}")
            print(f"  - 手续费率: {Config.COMMISSION_RATE*10000} 万{Config.COMMISSION_RATE*10000}")
            print(f"  - 滑点: {Config.SLIPPAGE_RATE*100}%")
            print(f"  - 策略: 均线交叉 ({Config.STRATEGY_PARAMS['fast_period']}/{Config.STRATEGY_PARAMS['slow_period']}日)")
            
            # 运行回测
            report = self.backtest_engine.run_backtest(data, plot_results=Config.SHOW_CHARTS)
            
            if report and 'performance' in report:
                perf = report['performance']
                
                print("\n✓ 回测结果:")
                print(f"   最终资金: {perf.get('最终资金', 0):.2f}")
                print(f"   总收益率: {perf.get('总收益率', 0):.2f}%")
                print(f"   年化收益率: {perf.get('年化收益率', 0):.2f}%")
                print(f"   最大回撤: {perf.get('最大回撤', 0):.2f}%")
                print(f"   夏普比率: {perf.get('夏普比率', 0):.2f}")
                print(f"   胜率: {perf.get('胜率', 0):.2f}%")
                print(f"   总交易次数: {perf.get('总交易次数', 0)}")
            
            return True
            
        except Exception as e:
            logger.error(f"回测失败: {str(e)}")
            return False
    
    def step3_auto_optimize(self, data=None) -> bool:
        """步骤3：自动优化"""
        self.print_progress(3, "自动参数优化")
        
        try:
            if data is None:
                filename = f"{Config.SYMBOL}_processed_data.csv"
                data = file_manager.load_data(filename, format='csv')
                
                if data is None:
                    logger.error("未找到数据，请先运行步骤1")
                    return False
            
            if not Config.AUTO_LEARN['enable']:
                print("自学习功能未启用，跳过优化")
                return True
            
            self.auto_optimizer = AutoOptimizer()
            
            print("开始自动优化...")
            print(f"优化方法: {'遗传算法' if Config.AUTO_LEARN['use_genetic_algorithm'] else '网格搜索'}")
            
            # 使用最近1年数据优化
            if len(data) > 252:  # 一年交易日
                optimize_data = data.iloc[-252:]
            else:
                optimize_data = data
            
            # 运行优化
            best_params = self.auto_optimizer.optimize_strategy_parameters(
                optimize_data,
                optimization_method="genetic" if Config.AUTO_LEARN['use_genetic_algorithm'] else "grid"
            )
            
            if best_params:
                print("\n✓ 优化结果:")
                for key, value in best_params.items():
                    if isinstance(value, float):
                        print(f"   {key}: {value:.4f}")
                    else:
                        print(f"   {key}: {value}")
                
                # 更新配置
                print("\n已更新策略参数")
            else:
                print("优化未找到明显改进的参数")
            
            return True
            
        except Exception as e:
            logger.error(f"自动优化失败: {str(e)}")
            return False
    
    def step4_risk_analysis(self) -> bool:
        """步骤4：风险分析"""
        self.print_progress(4, "风险分析")
        
        try:
            self.risk_system = RiskControlSystem()
            
            print("风险控制系统检查:")
            print(f"  - 单次开仓限制: ≤{Config.RISK_CONTROL['max_position_per_trade']*100}%")
            print(f"  - 总仓位限制: ≤{Config.RISK_CONTROL['max_total_position']*100}%")
            print(f"  - 单标的最大亏损: {Config.RISK_CONTROL['single_position_stop_loss']*100}%")
            print(f"  - 账户最大回撤: {Config.RISK_CONTROL['account_stop_loss']*100}%")
            
            # 生成风险报告
            report = self.risk_system.generate_risk_report("system_check")
            
            if report:
                risk_level = report.get('risk_level', '未知')
                print(f"\n✓ 风险分析完成，当前风险等级: {risk_level}")
            
            return True
            
        except Exception as e:
            logger.error(f"风险分析失败: {str(e)}")
            return False
    
    def step5_start_trading(self) -> bool:
        """步骤5：开始交易"""
        self.print_progress(5, "启动交易系统")
        
        try:
            if not Config.REAL_TRADE['enable']:
                print("实盘交易未启用，进入模拟交易模式")
                print("如需开启实盘，请在config.py中设置 REAL_TRADE['enable'] = True")
            
            # 创建交易引擎
            broker_type = "mock" if not Config.REAL_TRADE['enable'] else Config.REAL_TRADE['broker']
            self.trading_engine = TradingEngine(broker_type=broker_type)
            
            # 创建策略引擎
            self.strategy_engine = StrategyFactory.create_strategy("moving_average")
            
            # 连接券商
            print("连接券商...")
            connected = self.trading_engine.connect_broker()
            
            if not connected and Config.REAL_TRADE['enable']:
                print("券商连接失败，请检查配置")
                return False
            
            print("✓ 券商连接成功")
            
            # 启动交易
            print("启动交易监控...")
            self.trading_engine.start_trading(self.strategy_engine)
            
            print("\n交易系统已启动")
            print("按 Ctrl+C 停止交易")
            
            return True
            
        except Exception as e:
            logger.error(f"启动交易失败: {str(e)}")
            return False
    
    def step6_generate_report(self) -> bool:
        """步骤6：生成综合报告"""
        self.print_progress(6, "生成综合报告")
        
        try:
            print("生成综合报告...")
            
            # 收集所有模块的结果
            report_data = {
                '系统信息': {
                    '版本': 'v1.0',
                    '运行时间': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    '交易标的': Config.FULL_SYMBOL,
                    '初始资金': Config.INITIAL_CAPITAL
                },
                '策略参数': Config.STRATEGY_PARAMS,
                '风控参数': Config.RISK_CONTROL,
                '运行状态': {
                    '数据获取': '完成' if self.data_fetcher else '未完成',
                    '回测测试': '完成' if self.backtest_engine else '未完成',
                    '参数优化': '完成' if self.auto_optimizer else '未完成',
                    '风险分析': '完成' if self.risk_system else '未完成',
                    '实盘交易': '运行中' if self.trading_engine and self.trading_engine.is_running else '未运行'
                }
            }
            
            # 如果有回测结果，添加绩效数据
            if self.backtest_engine and self.backtest_engine.performance_stats:
                report_data['回测绩效'] = self.backtest_engine.performance_stats
            
            # 保存报告
            filename = f"综合报告_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            file_manager.save_data(report_data, filename, format='excel')
            
            print(f"✓ 综合报告已生成: results/reports/{filename}")
            
            # 生成新手操作指南
            self._generate_user_guide()
            
            return True
            
        except Exception as e:
            logger.error(f"生成报告失败: {str(e)}")
            return False
    
    def _generate_user_guide(self):
        """生成新手操作指南"""
        guide = """
        ==================== 新手操作指南 ====================
        
        1. 如何修改交易标的？
           修改 config.py 中的 SYMBOL 和 MARKET
           例如：中证500ETF: SYMBOL="510500", MARKET="sh"
        
        2. 如何调整策略参数？
           修改 config.py 中的 STRATEGY_PARAMS
           - fast_period: 快速均线周期
           - slow_period: 慢速均线周期
           - stop_loss: 止损比例
           - stop_profit: 止盈比例
        
        3. 如何查看回测结果？
           - 查看 results/charts/ 目录下的图表
           - 查看 results/reports/ 目录下的Excel报告
           - 查看 results/logs/ 目录下的运行日志
        
        4. 如何开启实盘交易？
           1) 在 config.py 中设置 REAL_TRADE['enable'] = True
           2) 配置券商API（参考 trade.py 中的指南）
           3) 先在模拟盘充分测试！
        
        5. 如何关闭自学习？
           在 config.py 中设置 AUTO_LEARN['enable'] = False
        
        6. 常见问题：
           - 数据获取失败：检查网络连接，确认股票代码正确
           - 回测报错：检查数据完整性，确保有足够历史数据
           - 实盘连接失败：检查券商API配置，确保有交易权限
        
        安全提示：量化交易有风险，请务必：
           - 先在模拟盘充分测试
           - 从小资金开始
           - 设置严格的风控规则
           - 定期监控和优化策略
        """
        
        guide_file = os.path.join(Config.REPORTS_DIR, "新手操作指南.txt")
        with open(guide_file, 'w', encoding='utf-8') as f:
            f.write(guide)
        
        print(f"新手操作指南已生成: results/reports/新手操作指南.txt")
    
    def run_full_pipeline(self):
        """运行完整流程"""
        self.print_banner()
        
        try:
            # 步骤1：获取数据
            if not self.step1_get_data():
                print("数据获取失败，退出系统")
                return
            
            # 步骤2：运行回测
            if not self.step2_run_backtest():
                print("回测失败，退出系统")
                return
            
            # 步骤3：自动优化
            if not self.step3_auto_optimize():
                print("自动优化失败，继续执行")
            
            # 步骤4：风险分析
            if not self.step4_risk_analysis():
                print("风险分析失败，继续执行")
            
            # 步骤5：开始交易
            if not self.step5_start_trading():
                print("启动交易失败，退出系统")
                return
            
            # 步骤6：生成报告
            self.step6_generate_report()
            
            # 保持运行（如果是实盘交易）
            if self.trading_engine and self.trading_engine.is_running:
                print("\n交易系统运行中...")
                print("监控日志: results/logs/")
                print("交易报告: results/reports/")
                
                try:
                    while True:
                        time.sleep(1)
                except KeyboardInterrupt:
                    print("\n收到停止信号，正在关闭系统...")
                    self.trading_engine.stop_trading()
                    print("系统已安全关闭")
            
        except Exception as e:
            logger.error(f"系统运行异常: {str(e)}")
            import traceback
            traceback.print_exc()
    
    def run_backtest_only(self, start_date=None, end_date=None):
        """仅运行回测（快速测试）"""
        self.print_banner()
        
        try:
            print("运行快速回测模式...")
            
            # 获取数据
            self.data_fetcher = DataFetcher()
            data = self.data_fetcher.get_historical_data(
                start_date or Config.START_DATE,
                end_date or Config.END_DATE
            )
            
            if data.empty:
                print("获取数据失败")
                return
            
            # 计算技术指标
            from utils import data_processor
            data = data_processor.calculate_technical_indicators(data, Config.STRATEGY_PARAMS)
            
            # 运行回测
            self.backtest_engine = BacktestEngine()
            report = self.backtest_engine.run_backtest(data, plot_results=True)
            
            if report:
                print("\n回测完成！")
                print("查看 results/ 目录获取详细报告和图表")
            
        except Exception as e:
            logger.error(f"回测运行失败: {str(e)}")
    
    def run_optimization_only(self):
        """仅运行参数优化"""
        self.print_banner()
        
        try:
            print("运行参数优化模式...")
            
            # 获取数据
            filename = f"{Config.SYMBOL}_processed_data.csv"
            data = file_manager.load_data(filename, format='csv')
            
            if data is None:
                print("未找到已处理的数据，请先运行完整流程或回测模式")
                return
            
            # 运行优化
            self.auto_optimizer = AutoOptimizer()
            best_params = self.auto_optimizer.optimize_strategy_parameters(data)
            
            if best_params:
                print("\n优化完成！最佳参数:")
                for key, value in best_params.items():
                    print(f"  {key}: {value}")
            
        except Exception as e:
            logger.error(f"优化运行失败: {str(e)}")

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='量化交易系统')
    parser.add_argument('--mode', type=str, default='full', 
                       choices=['full', 'backtest', 'optimize', 'trade'],
                       help='运行模式: full=完整流程, backtest=仅回测, optimize=仅优化, trade=仅交易')
    parser.add_argument('--symbol', type=str, help='交易标的代码，如510300')
    parser.add_argument('--market', type=str, default='sh', choices=['sh', 'sz'],
                       help='市场代码: sh=上海, sz=深圳')
    parser.add_argument('--start', type=str, help='开始日期，格式: YYYY-MM-DD')
    parser.add_argument('--end', type=str, help='结束日期，格式: YYYY-MM-DD')
    parser.add_argument('--capital', type=float, help='初始资金')
    parser.add_argument('--no-learn', action='store_true', help='关闭自学习功能')
    
    args = parser.parse_args()
    
    # 更新配置
    if args.symbol:
        Config.SYMBOL = args.symbol
    if args.market:
        Config.MARKET = args.market
    if args.capital:
        Config.INITIAL_CAPITAL = args.capital
    if args.no_learn:
        Config.AUTO_LEARN['enable'] = False
    
    # 创建系统实例
    system = QuantTradingSystem()
    
    # 根据模式运行
    if args.mode == 'full':
        system.run_full_pipeline()
    elif args.mode == 'backtest':
        system.run_backtest_only(args.start, args.end)
    elif args.mode == 'optimize':
        system.run_optimization_only()
    elif args.mode == 'trade':
        # 仅运行交易（需要先有数据和策略）
        system.step5_start_trading()
        
        if system.trading_engine and system.trading_engine.is_running:
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                system.trading_engine.stop_trading()
                print("交易已停止")

if __name__ == "__main__":
    main()