"""
完全自动化量化交易系统
无需人工干预的数据下载、学习、分析、优化系统

功能:
1. 多数据源并行下载 (Tushare、新浪、东方财富、腾讯)
2. 本地历史数据整合
3. 每5分钟自动更新
4. 6大模型自动训练 (RandomForest、GradientBoosting、AdaBoost、LSTM、Transformer、DNN)
5. 自动分析和优化
6. 实时监控和报告
"""

import sys
import os
import time
import logging
import threading
import schedule
from datetime import datetime, timedelta
from pathlib import Path
import json

# 设置输出编码
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# 配置日志
log_dir = Path('logs')
log_dir.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_dir / f'auto_system_{datetime.now().strftime("%Y%m%d")}.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class AutomatedTradingSystem:
    """完全自动化交易系统"""

    def __init__(self):
        """初始化"""
        self.running = False
        self.iteration = 0

        # 配置参数
        self.config = {
            'data_sources': ['tushare', 'sina', 'eastmoney', 'tencent'],
            'markets': ['A股', 'ETF', '基金', '债券', '港股'],
            'start_date': '20250101',
            'end_date': datetime.now().strftime('%Y%m%d'),
            'update_interval': 5,  # 分钟
            'training_interval': 30,  # 分钟
            'output_dir': 'data/historical_data',
            'local_data_paths': [
                r'D:\BaiduNetdiskDownload\A股分时数据',
                r'D:\BaiduNetdiskDownload\金融数据'
            ]
        }

        # 统计信息
        self.stats = {
            'start_time': None,
            'total_downloads': 0,
            'total_trainings': 0,
            'last_update': None,
            'last_training': None
        }

        # 状态文件
        self.status_file = Path('data/system_status.json')

        logger.info("=" * 80)
        logger.info("完全自动化量化交易系统")
        logger.info("=" * 80)
        logger.info(f"数据源: {', '.join(self.config['data_sources'])}")
        logger.info(f"市场: {', '.join(self.config['markets'])}")
        logger.info(f"更新间隔: {self.config['update_interval']}分钟")
        logger.info(f"训练间隔: {self.config['training_interval']}分钟")
        logger.info("=" * 80)

    def integrate_local_data(self):
        """整合本地历史数据"""
        logger.info("\n" + "=" * 80)
        logger.info("步骤1: 整合本地历史数据")
        logger.info("=" * 80)

        try:
            from local_data_integrator import LocalDataIntegrator

            integrator = LocalDataIntegrator(output_dir=self.config['output_dir'])

            # 扫描文件
            files = integrator.scan_local_data()

            if files:
                logger.info(f"开始整合 {len(files)} 个文件...")
                integrator.integrate_all()
                logger.info("✓ 本地数据整合完成")
            else:
                logger.warning("未找到本地数据文件")

        except Exception as e:
            logger.error(f"本地数据整合失败: {e}")

    def download_online_data(self):
        """下载在线数据"""
        logger.info("\n" + "=" * 80)
        logger.info("步骤2: 下载在线数据")
        logger.info("=" * 80)

        try:
            from multi_source_downloader import MultiSourceDownloader

            downloader = MultiSourceDownloader(output_dir=self.config['output_dir'])

            # 获取股票列表
            stock_list = downloader.get_stock_list()

            if stock_list:
                logger.info(f"开始下载 {len(stock_list)} 只股票数据...")
                downloader.download_all(
                    start_date=self.config['start_date'],
                    end_date=self.config['end_date']
                )

                self.stats['total_downloads'] += len(stock_list)
                self.stats['last_update'] = datetime.now().isoformat()

                logger.info("✓ 在线数据下载完成")
            else:
                logger.warning("未获取到股票列表")

        except Exception as e:
            logger.error(f"在线数据下载失败: {e}")

    def train_models(self):
        """训练所有模型"""
        logger.info("\n" + "=" * 80)
        logger.info("步骤3: 训练机器学习和深度学习模型")
        logger.info("=" * 80)

        try:
            # 使用虚拟环境的Python
            venv_python = Path('venv_ml/Scripts/python.exe')

            if not venv_python.exists():
                logger.warning("虚拟环境不存在，使用系统Python")
                venv_python = 'python'

            # 运行持续学习系统
            import subprocess

            logger.info("启动持续学习系统...")
            result = subprocess.run(
                [str(venv_python), 'continuous_deep_learning.py'],
                capture_output=True,
                text=True,
                timeout=1800  # 30分钟超时
            )

            if result.returncode == 0:
                logger.info("✓ 模型训练完成")
                self.stats['total_trainings'] += 1
                self.stats['last_training'] = datetime.now().isoformat()
            else:
                logger.error(f"模型训练失败: {result.stderr}")

        except subprocess.TimeoutExpired:
            logger.warning("模型训练超时，将在下次继续")
        except Exception as e:
            logger.error(f"模型训练失败: {e}")

    def analyze_and_optimize(self):
        """分析和优化"""
        logger.info("\n" + "=" * 80)
        logger.info("步骤4: 分析和优化")
        logger.info("=" * 80)

        try:
            # 加载所有模型
            from pathlib import Path
            import pickle

            model_dir = Path('data/models')
            dl_model_dir = Path('data/dl_models')

            # 统计模型
            ml_models = list(model_dir.glob('*.pkl')) if model_dir.exists() else []
            dl_models = list(dl_model_dir.glob('*.h5')) if dl_model_dir.exists() else []

            logger.info(f"机器学习模型: {len(ml_models)} 个")
            logger.info(f"深度学习模型: {len(dl_models)} 个")

            # 生成分析报告
            self.generate_report()

            logger.info("✓ 分析和优化完成")

        except Exception as e:
            logger.error(f"分析和优化失败: {e}")

    def generate_report(self):
        """生成系统报告"""
        try:
            report_dir = Path('reports')
            report_dir.mkdir(exist_ok=True)

            report_file = report_dir / f'system_report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.md'

            with open(report_file, 'w', encoding='utf-8') as f:
                f.write(f"# 自动化系统运行报告\n\n")
                f.write(f"## 生成时间\n{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                f.write(f"## 系统状态\n")
                f.write(f"- 运行状态: {'运行中' if self.running else '已停止'}\n")
                f.write(f"- 迭代次数: {self.iteration}\n")
                f.write(f"- 启动时间: {self.stats.get('start_time', 'N/A')}\n\n")
                f.write(f"## 统计信息\n")
                f.write(f"- 总下载次数: {self.stats['total_downloads']}\n")
                f.write(f"- 总训练次数: {self.stats['total_trainings']}\n")
                f.write(f"- 最后更新: {self.stats.get('last_update', 'N/A')}\n")
                f.write(f"- 最后训练: {self.stats.get('last_training', 'N/A')}\n\n")

            logger.info(f"报告已生成: {report_file}")

        except Exception as e:
            logger.error(f"生成报告失败: {e}")

    def save_status(self):
        """保存系统状态"""
        try:
            status = {
                'running': self.running,
                'iteration': self.iteration,
                'stats': self.stats,
                'config': self.config,
                'last_save': datetime.now().isoformat()
            }

            with open(self.status_file, 'w', encoding='utf-8') as f:
                json.dump(status, f, ensure_ascii=False, indent=2)

        except Exception as e:
            logger.error(f"保存状态失败: {e}")

    def run_iteration(self):
        """运行一次完整迭代"""
        self.iteration += 1

        logger.info("\n" + "=" * 80)
        logger.info(f"开始第 {self.iteration} 次迭代")
        logger.info(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("=" * 80)

        start_time = time.time()

        try:
            # 1. 整合本地数据 (仅第一次) - 暂时禁用，耗时太长
            # if self.iteration == 1:
            #     self.integrate_local_data()

            # 2. 下载在线数据
            self.download_online_data()

            # 3. 训练模型 (每N次迭代一次)
            if self.iteration % (self.config['training_interval'] // self.config['update_interval']) == 0:
                self.train_models()

            # 4. 分析和优化
            self.analyze_and_optimize()

            # 5. 保存状态
            self.save_status()

            elapsed = time.time() - start_time
            logger.info(f"\n第 {self.iteration} 次迭代完成，耗时: {elapsed:.2f}秒")

        except Exception as e:
            logger.error(f"迭代执行失败: {e}", exc_info=True)

    def schedule_tasks(self):
        """调度任务"""
        # 每5分钟更新数据
        schedule.every(self.config['update_interval']).minutes.do(self.run_iteration)

        logger.info(f"任务已调度: 每{self.config['update_interval']}分钟执行一次")

    def start(self):
        """启动系统"""
        logger.info("\n" + "=" * 80)
        logger.info("启动完全自动化量化交易系统")
        logger.info("=" * 80)

        self.running = True
        self.stats['start_time'] = datetime.now().isoformat()

        # 立即执行第一次迭代
        self.run_iteration()

        # 调度后续任务
        self.schedule_tasks()

        logger.info("\n系统已启动，按 Ctrl+C 停止...")

        try:
            while self.running:
                schedule.run_pending()
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("\n收到停止信号...")
            self.stop()

    def stop(self):
        """停止系统"""
        logger.info("正在停止系统...")
        self.running = False
        self.save_status()
        logger.info("系统已停止")

def main():
    """主函数"""
    system = AutomatedTradingSystem()

    try:
        system.start()
    except Exception as e:
        logger.error(f"系统运行失败: {e}", exc_info=True)
        return 1

    return 0

if __name__ == '__main__':
    sys.exit(main())
