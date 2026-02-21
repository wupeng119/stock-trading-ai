"""
实时行情监控与持续学习系统
功能：
1. 实时获取股票行情（每分钟更新）
2. 基于实时数据持续学习
3. 动态优化预测模型
4. 实时推送重要信号
"""

import time
import logging
import json
import threading
from datetime import datetime, timedelta
from pathlib import Path
import pandas as pd
import numpy as np
from collections import deque
import warnings
warnings.filterwarnings('ignore')

from sina_data_fetcher import SinaDataFetcher
from wechat_notifier import WeChatNotifier
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
import pickle

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/realtime_learning.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class RealtimeLearningSystem:
    """实时学习系统"""

    def __init__(self):
        """初始化系统"""
        self.running = False
        self.data_fetcher = SinaDataFetcher()
        self.wechat = WeChatNotifier()

        # 监控的股票列表
        self.watch_list = self._load_watch_list()

        # 实时数据缓存（最近1000条）
        self.realtime_data = {code: deque(maxlen=1000) for code in self.watch_list}

        # 机器学习模型
        self.models = {}
        self.scaler = StandardScaler()

        # 学习配置
        self.update_interval = 60  # 每60秒更新一次行情
        self.learning_interval = 300  # 每5分钟学习一次
        self.signal_check_interval = 60  # 每分钟检查一次信号

        # 数据存储
        self.data_dir = Path('data/realtime_learning')
        self.model_dir = Path('data/ml_models')
        self.data_dir.mkdir(exist_ok=True)
        self.model_dir.mkdir(exist_ok=True)

        # 统计信息
        self.stats = {
            'total_updates': 0,
            'total_learning_cycles': 0,
            'signals_detected': 0,
            'model_accuracy': 0.0,
            'start_time': None,
            'last_update_time': None,
            'last_learning_time': None
        }

        # 加载已有模型
        self._load_models()

        logger.info("实时学习系统初始化完成")

    def _load_watch_list(self):
        """加载监控股票列表"""
        watch_list = []

        # 1. 加载持仓股票
        try:
            with open('data/positions.json', 'r', encoding='utf-8') as f:
                positions = json.load(f)
                for code in positions.get('positions', {}).keys():
                    # 转换格式 sh603377 -> 603377.SH
                    if code.startswith('sh'):
                        watch_list.append(code[2:] + '.SH')
                    elif code.startswith('sz'):
                        watch_list.append(code[2:] + '.SZ')
        except Exception as e:
            logger.warning(f"加载持仓失败: {e}")

        # 2. 加载推荐股票
        recommended = ['300750.SZ', '600519.SH', '601318.SH', '300308.SZ', '601899.SH']
        watch_list.extend(recommended)

        # 3. 加载沪深300成分股（前50只）
        try:
            from stock_selector import StockSelector
            selector = StockSelector(stock_pool='hs300', use_ml=False, use_multi_source=False)
            selector.get_stock_pool()
            watch_list.extend(selector.stock_list[:50])
        except Exception as e:
            logger.warning(f"加载沪深300失败: {e}")

        # 去重
        watch_list = list(set(watch_list))

        logger.info(f"监控股票列表: {len(watch_list)} 只")
        return watch_list

    def start(self):
        """启动系统"""
        if self.running:
            logger.warning("系统已在运行中")
            return

        self.running = True
        self.stats['start_time'] = datetime.now()

        logger.info("=" * 80)
        logger.info("实时学习系统启动")
        logger.info("=" * 80)
        logger.info(f"监控股票: {len(self.watch_list)} 只")
        logger.info(f"更新间隔: {self.update_interval}秒")
        logger.info(f"学习间隔: {self.learning_interval}秒")

        # 启动后台线程
        threading.Thread(target=self._update_loop, daemon=True, name="UpdateThread").start()
        threading.Thread(target=self._learning_loop, daemon=True, name="LearningThread").start()
        threading.Thread(target=self._signal_check_loop, daemon=True, name="SignalThread").start()

        logger.info("后台线程已启动")

        # 发送启动通知
        self._send_notification("实时学习系统已启动", f"""
系统已成功启动，开始实时监控和学习。

**监控配置**:
- 监控股票: {len(self.watch_list)} 只
- 更新间隔: {self.update_interval}秒
- 学习间隔: {self.learning_interval/60:.1f}分钟

系统将持续运行，实时学习优化。
""")

    def stop(self):
        """停止系统"""
        if not self.running:
            logger.warning("系统未在运行")
            return

        logger.info("正在停止实时学习系统...")
        self.running = False

        # 保存最终模型和数据
        self._save_models()
        self._save_realtime_data()

        # 生成报告
        report = self._generate_report()

        logger.info("=" * 80)
        logger.info("实时学习系统已停止")
        logger.info("=" * 80)

        # 发送停止通知
        self._send_notification("实时学习系统已停止", report)

    def _update_loop(self):
        """行情更新循环"""
        while self.running:
            try:
                logger.info("-" * 80)
                logger.info(f"更新行情 #{self.stats['total_updates'] + 1}")

                # 批量获取行情
                quotes = self.data_fetcher.get_multiple_quotes(self.watch_list)

                # 更新缓存
                update_count = 0
                for code, quote in quotes.items():
                    if quote and quote['price'] > 0:
                        self.realtime_data[code].append({
                            'time': datetime.now(),
                            'price': quote['price'],
                            'change_pct': quote['change_pct'],
                            'volume': quote.get('volume', 0),
                            'amount': quote.get('amount', 0)
                        })
                        update_count += 1

                self.stats['total_updates'] += 1
                self.stats['last_update_time'] = datetime.now()

                logger.info(f"行情更新完成: {update_count}/{len(self.watch_list)} 只")

            except Exception as e:
                logger.error(f"行情更新异常: {e}", exc_info=True)

            # 等待下一次更新
            time.sleep(self.update_interval)

    def _learning_loop(self):
        """学习循环"""
        while self.running:
            try:
                # 等待足够的数据
                time.sleep(self.learning_interval)

                logger.info("-" * 80)
                logger.info(f"开始学习周期 #{self.stats['total_learning_cycles'] + 1}")

                # 执行学习
                self._learn_from_realtime_data()

                self.stats['total_learning_cycles'] += 1
                self.stats['last_learning_time'] = datetime.now()

                logger.info("学习周期完成")

                # 每10个周期发送一次报告
                if self.stats['total_learning_cycles'] % 10 == 0:
                    self._send_learning_report()

            except Exception as e:
                logger.error(f"学习循环异常: {e}", exc_info=True)

    def _signal_check_loop(self):
        """信号检查循环"""
        while self.running:
            try:
                time.sleep(self.signal_check_interval)

                # 检查交易信号
                signals = self._check_trading_signals()

                if signals:
                    self._handle_signals(signals)

            except Exception as e:
                logger.error(f"信号检查异常: {e}", exc_info=True)

    def _learn_from_realtime_data(self):
        """从实时数据学习"""
        try:
            logger.info("[1/4] 准备训练数据...")

            X_train = []
            y_train = []

            # 从实时数据中提取特征
            for code, data_queue in self.realtime_data.items():
                if len(data_queue) < 30:
                    continue

                # 转换为DataFrame
                df = pd.DataFrame(list(data_queue))

                # 计算技术指标
                df['ma5'] = df['price'].rolling(window=5).mean()
                df['ma10'] = df['price'].rolling(window=10).mean()
                df['ma20'] = df['price'].rolling(window=20).mean()

                # 价格变化
                df['price_change'] = df['price'].pct_change()
                df['price_change_5'] = df['price'].pct_change(periods=5)

                # 成交量变化
                if 'volume' in df.columns:
                    df['volume_ma5'] = df['volume'].rolling(window=5).mean()
                    df['volume_ratio'] = df['volume'] / df['volume_ma5']

                # 生成标签（未来5分钟涨跌）
                df['future_return'] = df['price'].shift(-5) / df['price'] - 1
                df['label'] = (df['future_return'] > 0.005).astype(int)  # 涨幅>0.5%为正样本

                # 删除NaN
                df = df.dropna()

                if len(df) < 10:
                    continue

                # 提取特征
                for idx in range(len(df)):
                    features = [
                        df['price'].iloc[idx],
                        df['ma5'].iloc[idx],
                        df['ma10'].iloc[idx],
                        df['ma20'].iloc[idx],
                        df['price_change'].iloc[idx],
                        df['price_change_5'].iloc[idx],
                        df.get('volume_ratio', pd.Series([1.0])).iloc[idx]
                    ]

                    X_train.append(features)
                    y_train.append(df['label'].iloc[idx])

            if len(X_train) < 50:
                logger.warning("训练数据不足，跳过本次学习")
                return

            X_train = np.array(X_train)
            y_train = np.array(y_train)

            logger.info(f"训练数据: {len(X_train)} 条")

            # 特征标准化
            logger.info("[2/4] 特征标准化...")
            X_train_scaled = self.scaler.fit_transform(X_train)

            # 训练模型
            logger.info("[3/4] 训练模型...")
            if 'random_forest' not in self.models:
                self.models['random_forest'] = RandomForestClassifier(
                    n_estimators=50,
                    max_depth=10,
                    random_state=42
                )
            self.models['random_forest'].fit(X_train_scaled, y_train)

            if 'gradient_boosting' not in self.models:
                self.models['gradient_boosting'] = GradientBoostingClassifier(
                    n_estimators=50,
                    max_depth=5,
                    random_state=42
                )
            self.models['gradient_boosting'].fit(X_train_scaled, y_train)

            # 评估模型
            logger.info("[4/4] 评估模型...")
            from sklearn.metrics import accuracy_score

            accuracies = []
            for name, model in self.models.items():
                y_pred = model.predict(X_train_scaled)
                accuracy = accuracy_score(y_train, y_pred)
                accuracies.append(accuracy)
                logger.info(f"{name}: 准确率={accuracy:.2%}")

            self.stats['model_accuracy'] = np.mean(accuracies)

            # 保存模型
            self._save_models()

            logger.info(f"学习完成 - 平均准确率: {self.stats['model_accuracy']:.2%}")

        except Exception as e:
            logger.error(f"学习失败: {e}", exc_info=True)

    def _check_trading_signals(self):
        """检查交易信号"""
        signals = []

        try:
            for code, data_queue in self.realtime_data.items():
                if len(data_queue) < 20:
                    continue

                # 获取最近数据
                recent_data = list(data_queue)[-20:]
                df = pd.DataFrame(recent_data)

                # 计算指标
                current_price = df['price'].iloc[-1]
                ma5 = df['price'].rolling(window=5).mean().iloc[-1]
                ma10 = df['price'].rolling(window=10).mean().iloc[-1]
                change_pct = df['change_pct'].iloc[-1]

                # 检测金叉
                if ma5 > ma10 and df['price'].rolling(window=5).mean().iloc[-2] <= df['price'].rolling(window=10).mean().iloc[-2]:
                    signals.append({
                        'code': code,
                        'type': 'golden_cross',
                        'price': current_price,
                        'change_pct': change_pct,
                        'message': f'{code} 出现金叉信号'
                    })

                # 检测急涨
                if change_pct > 3:
                    signals.append({
                        'code': code,
                        'type': 'surge',
                        'price': current_price,
                        'change_pct': change_pct,
                        'message': f'{code} 急涨 {change_pct:+.2f}%'
                    })

                # 检测急跌
                if change_pct < -3:
                    signals.append({
                        'code': code,
                        'type': 'plunge',
                        'price': current_price,
                        'change_pct': change_pct,
                        'message': f'{code} 急跌 {change_pct:+.2f}%'
                    })

        except Exception as e:
            logger.error(f"信号检查失败: {e}")

        return signals

    def _handle_signals(self, signals):
        """处理交易信号"""
        self.stats['signals_detected'] += len(signals)

        # 记录信号
        for signal in signals:
            logger.info(f"检测到信号: {signal['message']}")

        # 推送重要信号
        important_signals = [s for s in signals if s['type'] in ['golden_cross', 'surge', 'plunge']]

        if important_signals:
            message = "## 实时交易信号\n\n"
            for signal in important_signals[:5]:  # 最多推送5个
                message += f"**{signal['message']}**\n"
                message += f"- 价格: ¥{signal['price']:.2f}\n"
                message += f"- 涨跌: {signal['change_pct']:+.2f}%\n\n"

            self._send_notification("交易信号提醒", message)

    def _save_models(self):
        """保存模型"""
        try:
            for name, model in self.models.items():
                model_file = self.model_dir / f"{name}_realtime.pkl"
                with open(model_file, 'wb') as f:
                    pickle.dump(model, f)

            scaler_file = self.model_dir / "scaler_realtime.pkl"
            with open(scaler_file, 'wb') as f:
                pickle.dump(self.scaler, f)

            logger.info("模型已保存")

        except Exception as e:
            logger.error(f"保存模型失败: {e}")

    def _load_models(self):
        """加载模型"""
        try:
            for model_file in self.model_dir.glob("*_realtime.pkl"):
                if model_file.stem == 'scaler_realtime':
                    with open(model_file, 'rb') as f:
                        self.scaler = pickle.load(f)
                else:
                    model_name = model_file.stem.replace('_realtime', '')
                    with open(model_file, 'rb') as f:
                        self.models[model_name] = pickle.load(f)

            if self.models:
                logger.info(f"已加载 {len(self.models)} 个模型")

        except Exception as e:
            logger.warning(f"加载模型失败: {e}")

    def _save_realtime_data(self):
        """保存实时数据"""
        try:
            data_file = self.data_dir / f"realtime_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

            data_to_save = {}
            for code, data_queue in self.realtime_data.items():
                data_to_save[code] = [
                    {
                        'time': item['time'].isoformat(),
                        'price': item['price'],
                        'change_pct': item['change_pct']
                    }
                    for item in list(data_queue)
                ]

            with open(data_file, 'w', encoding='utf-8') as f:
                json.dump(data_to_save, f, ensure_ascii=False, indent=2)

            logger.info(f"实时数据已保存: {data_file}")

        except Exception as e:
            logger.error(f"保存实时数据失败: {e}")

    def _generate_report(self):
        """生成报告"""
        runtime = datetime.now() - self.stats['start_time'] if self.stats['start_time'] else timedelta(0)

        report = f"""
## 实时学习系统报告

**运行时间**: {runtime.total_seconds()/3600:.1f} 小时

**统计信息**:
- 总更新次数: {self.stats['total_updates']}
- 总学习周期: {self.stats['total_learning_cycles']}
- 检测信号数: {self.stats['signals_detected']}
- 模型准确率: {self.stats['model_accuracy']:.2%}

**监控股票**: {len(self.watch_list)} 只

**最后更新**:
- 行情更新: {self.stats['last_update_time'].strftime('%H:%M:%S') if self.stats['last_update_time'] else '未知'}
- 模型学习: {self.stats['last_learning_time'].strftime('%H:%M:%S') if self.stats['last_learning_time'] else '未知'}
"""
        return report

    def _send_learning_report(self):
        """发送学习报告"""
        try:
            report = self._generate_report()
            self._send_notification(
                f"实时学习报告 #{self.stats['total_learning_cycles']}",
                report
            )
        except Exception as e:
            logger.error(f"发送学习报告失败: {e}")

    def _send_notification(self, title, message):
        """发送通知"""
        try:
            if self.wechat.is_enabled():
                self.wechat.send(title, message, level='INFO')
        except Exception as e:
            logger.error(f"发送通知失败: {e}")


# 全局实例
_system_instance = None


def get_system():
    """获取系统实例"""
    global _system_instance
    if _system_instance is None:
        _system_instance = RealtimeLearningSystem()
    return _system_instance


if __name__ == '__main__':
    # 启动系统
    system = get_system()

    try:
        system.start()

        logger.info("实时学习系统正在运行...")
        logger.info("按 Ctrl+C 停止系统")

        # 保持运行
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        logger.info("\n收到停止信号...")
        system.stop()
        logger.info("系统已停止")
