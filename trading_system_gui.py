"""
量化交易系统 - 主程序入口
独立EXE版本
"""

import sys
import os
from pathlib import Path

# 设置工作目录
if getattr(sys, 'frozen', False):
    # 运行在打包后的exe中
    application_path = os.path.dirname(sys.executable)
else:
    # 运行在Python环境中
    application_path = os.path.dirname(os.path.abspath(__file__))

os.chdir(application_path)

# 添加路径
sys.path.insert(0, application_path)

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import threading
import json
from datetime import datetime


class TradingSystemGUI:
    """交易系统图形界面"""

    def __init__(self, root):
        self.root = root
        self.root.title("量化交易系统 v1.0")
        self.root.geometry("900x700")

        # 设置样式
        style = ttk.Style()
        style.theme_use('clam')

        self.create_widgets()
        self.load_initial_data()

    def create_widgets(self):
        """创建界面组件"""

        # 标题
        title_frame = ttk.Frame(self.root)
        title_frame.pack(fill=tk.X, padx=10, pady=10)

        title_label = ttk.Label(
            title_frame,
            text="量化交易系统 - 新闻情绪驱动",
            font=("Arial", 16, "bold")
        )
        title_label.pack()

        # 创建Notebook（标签页）
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # 标签页1: 系统状态
        self.status_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.status_frame, text="系统状态")
        self.create_status_tab()

        # 标签页2: 市场情绪
        self.sentiment_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.sentiment_frame, text="市场情绪")
        self.create_sentiment_tab()

        # 标签页3: 交易建议
        self.advice_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.advice_frame, text="交易建议")
        self.create_advice_tab()

        # 标签页4: 新闻更新
        self.news_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.news_frame, text="新闻更新")
        self.create_news_tab()

        # 底部按钮
        button_frame = ttk.Frame(self.root)
        button_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Button(
            button_frame,
            text="刷新数据",
            command=self.refresh_all
        ).pack(side=tk.LEFT, padx=5)

        ttk.Button(
            button_frame,
            text="更新新闻",
            command=self.update_news_thread
        ).pack(side=tk.LEFT, padx=5)

        ttk.Button(
            button_frame,
            text="退出",
            command=self.root.quit
        ).pack(side=tk.RIGHT, padx=5)

    def create_status_tab(self):
        """创建系统状态标签页"""

        # 状态信息
        info_frame = ttk.LabelFrame(self.status_frame, text="系统信息", padding=10)
        info_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.status_text = scrolledtext.ScrolledText(
            info_frame,
            height=25,
            font=("Consolas", 10)
        )
        self.status_text.pack(fill=tk.BOTH, expand=True)

    def create_sentiment_tab(self):
        """创建市场情绪标签页"""

        # 情绪指标
        metrics_frame = ttk.LabelFrame(self.sentiment_frame, text="情绪指标", padding=10)
        metrics_frame.pack(fill=tk.X, padx=10, pady=10)

        self.sentiment_score_label = ttk.Label(
            metrics_frame,
            text="情绪得分: --",
            font=("Arial", 12)
        )
        self.sentiment_score_label.pack(pady=5)

        self.sentiment_trend_label = ttk.Label(
            metrics_frame,
            text="情绪倾向: --",
            font=("Arial", 12)
        )
        self.sentiment_trend_label.pack(pady=5)

        # 新闻统计
        news_frame = ttk.LabelFrame(self.sentiment_frame, text="新闻统计", padding=10)
        news_frame.pack(fill=tk.X, padx=10, pady=10)

        self.news_stats_label = ttk.Label(
            news_frame,
            text="正面: -- | 负面: -- | 中性: --",
            font=("Arial", 11)
        )
        self.news_stats_label.pack(pady=5)

        # 详细信息
        detail_frame = ttk.LabelFrame(self.sentiment_frame, text="详细分析", padding=10)
        detail_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.sentiment_detail_text = scrolledtext.ScrolledText(
            detail_frame,
            height=15,
            font=("Consolas", 10)
        )
        self.sentiment_detail_text.pack(fill=tk.BOTH, expand=True)

    def create_advice_tab(self):
        """创建交易建议标签页"""

        # 仓位建议
        position_frame = ttk.LabelFrame(self.advice_frame, text="仓位建议", padding=10)
        position_frame.pack(fill=tk.X, padx=10, pady=10)

        self.position_label = ttk.Label(
            position_frame,
            text="仓位调整: --",
            font=("Arial", 12, "bold")
        )
        self.position_label.pack(pady=5)

        # 策略建议
        strategy_frame = ttk.LabelFrame(self.advice_frame, text="策略建议", padding=10)
        strategy_frame.pack(fill=tk.X, padx=10, pady=10)

        self.strategy_label = ttk.Label(
            strategy_frame,
            text="推荐策略: --",
            font=("Arial", 12)
        )
        self.strategy_label.pack(pady=5)

        # 风险参数
        risk_frame = ttk.LabelFrame(self.advice_frame, text="风险参数", padding=10)
        risk_frame.pack(fill=tk.X, padx=10, pady=10)

        self.risk_label = ttk.Label(
            risk_frame,
            text="止损: -- | 止盈: -- | 盈亏比: --",
            font=("Arial", 11)
        )
        self.risk_label.pack(pady=5)

        # 详细建议
        advice_detail_frame = ttk.LabelFrame(self.advice_frame, text="详细建议", padding=10)
        advice_detail_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.advice_text = scrolledtext.ScrolledText(
            advice_detail_frame,
            height=10,
            font=("Consolas", 10)
        )
        self.advice_text.pack(fill=tk.BOTH, expand=True)

    def create_news_tab(self):
        """创建新闻更新标签页"""

        # 更新按钮
        update_frame = ttk.Frame(self.news_frame)
        update_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Button(
            update_frame,
            text="爬取最新新闻",
            command=self.update_news_thread
        ).pack(side=tk.LEFT, padx=5)

        ttk.Button(
            update_frame,
            text="分析新闻情绪",
            command=self.analyze_news_thread
        ).pack(side=tk.LEFT, padx=5)

        # 日志输出
        log_frame = ttk.LabelFrame(self.news_frame, text="更新日志", padding=10)
        log_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.news_log_text = scrolledtext.ScrolledText(
            log_frame,
            height=20,
            font=("Consolas", 9)
        )
        self.news_log_text.pack(fill=tk.BOTH, expand=True)

    def load_initial_data(self):
        """加载初始数据"""
        self.refresh_all()

    def refresh_all(self):
        """刷新所有数据"""
        self.log_message("正在刷新数据...")

        try:
            # 加载系统状态
            self.load_system_status()

            # 加载市场情绪
            self.load_sentiment_data()

            # 加载交易建议
            self.load_advice_data()

            self.log_message("数据刷新完成")
        except Exception as e:
            self.log_message(f"刷新失败: {e}")

    def load_system_status(self):
        """加载系统状态"""
        try:
            from news_integration_example import NewsIntegration

            integration = NewsIntegration()
            sentiment = integration.get_market_sentiment()

            status_info = f"""
系统状态报告
{'='*60}
生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

市场情绪:
  情绪得分: {sentiment['overall_score']:.2f}
  情绪倾向: {sentiment['overall_sentiment']}
  正面新闻: {sentiment['positive_news']} 条
  负面新闻: {sentiment['negative_news']} 条
  中性新闻: {sentiment['neutral_news']} 条

数据状态:
  新闻数据: 已加载
  学习模型: 运行中

系统版本: 1.0
状态: 正常运行
"""

            self.status_text.delete(1.0, tk.END)
            self.status_text.insert(1.0, status_info)

        except Exception as e:
            self.status_text.delete(1.0, tk.END)
            self.status_text.insert(1.0, f"加载失败: {e}")

    def load_sentiment_data(self):
        """加载市场情绪数据"""
        try:
            from news_integration_example import NewsIntegration

            integration = NewsIntegration()
            sentiment = integration.get_market_sentiment()

            # 更新标签
            score = sentiment['overall_score']
            self.sentiment_score_label.config(
                text=f"情绪得分: {score:.2f}",
                foreground="green" if score > 0 else "red" if score < 0 else "black"
            )

            self.sentiment_trend_label.config(
                text=f"情绪倾向: {sentiment['overall_sentiment']}"
            )

            self.news_stats_label.config(
                text=f"正面: {sentiment['positive_news']} | "
                     f"负面: {sentiment['negative_news']} | "
                     f"中性: {sentiment['neutral_news']}"
            )

            # 详细信息
            detail_info = f"""
市场情绪详细分析
{'='*60}

情绪得分: {score:.2f}
情绪倾向: {sentiment['overall_sentiment']}

新闻统计:
  正面新闻: {sentiment['positive_news']} 条
  负面新闻: {sentiment['negative_news']} 条
  中性新闻: {sentiment['neutral_news']} 条
  总计: {sentiment['total_news']} 条

情绪解读:
"""

            if score > 0.5:
                detail_info += "  市场情绪强烈正面，投资者信心充足
"
            elif score > 0.2:
                detail_info += "  市场情绪偏向正面，氛围较好
"
            elif score > -0.2:
                detail_info += "  市场情绪中性，观望情绪较重
"
            elif score > -0.5:
                detail_info += "  市场情绪偏向负面，谨慎情绪上升
"
            else:
                detail_info += "  市场情绪强烈负面，恐慌情绪蔓延
"

            self.sentiment_detail_text.delete(1.0, tk.END)
            self.sentiment_detail_text.insert(1.0, detail_info)

        except Exception as e:
            self.sentiment_detail_text.delete(1.0, tk.END)
            self.sentiment_detail_text.insert(1.0, f"加载失败: {e}")

    def load_advice_data(self):
        """加载交易建议数据"""
        try:
            from news_integration_example import NewsIntegration

            integration = NewsIntegration()
            sentiment = integration.get_market_sentiment()
            position_adj = integration.get_position_adjustment()
            strategy = integration.get_trading_strategy()

            # 更新标签
            self.position_label.config(
                text=f"仓位调整: {position_adj:.2%}",
                foreground="green" if position_adj > 1 else "red" if position_adj < 1 else "black"
            )

            self.strategy_label.config(text=f"推荐策略: {strategy}")

            # 计算风险参数
            base_stop_loss = 0.05
            base_take_profit = 0.15
            score = sentiment['overall_score']

            if score > 0.3:
                stop_loss = base_stop_loss * 1.1
                take_profit = base_take_profit * 1.2
            elif score < -0.3:
                stop_loss = base_stop_loss * 0.8
                take_profit = base_take_profit * 0.8
            else:
                stop_loss = base_stop_loss
                take_profit = base_take_profit

            self.risk_label.config(
                text=f"止损: {stop_loss:.1%} | 止盈: {take_profit:.1%} | "
                     f"盈亏比: 1:{take_profit/stop_loss:.2f}"
            )

            # 详细建议
            base_position = 50000
            adjusted_position = base_position * position_adj

            advice_info = f"""
交易建议详情
{'='*60}

仓位管理:
  基础仓位: {base_position:,.0f} 元
  调整后仓位: {adjusted_position:,.0f} 元
  调整幅度: {(position_adj-1)*100:+.1f}%

风险参数:
  止损: {stop_loss:.1%}
  止盈: {take_profit:.1%}
  盈亏比: 1:{take_profit/stop_loss:.2f}

收益预期:
  潜在收益: {adjusted_position * take_profit:,.0f} 元
  潜在亏损: {adjusted_position * stop_loss:,.0f} 元

操作建议:
"""

            should_trade = integration.should_trade_today()
            if should_trade:
                if score > 0.5:
                    advice_info += "  [建议] 积极开仓
"
                    advice_info += "  理由: 市场情绪强烈正面
"
                elif score > 0.2:
                    advice_info += "  [建议] 适度开仓
"
                    advice_info += "  理由: 市场情绪偏向正面
"
                else:
                    advice_info += "  [建议] 正常操作
"
                    advice_info += "  理由: 市场情绪中性
"
            else:
                advice_info += "  [建议] 暂停交易
"
                advice_info += "  理由: 市场情绪极度悲观
"

            self.advice_text.delete(1.0, tk.END)
            self.advice_text.insert(1.0, advice_info)

        except Exception as e:
            self.advice_text.delete(1.0, tk.END)
            self.advice_text.insert(1.0, f"加载失败: {e}")

    def update_news_thread(self):
        """在新线程中更新新闻"""
        thread = threading.Thread(target=self.update_news)
        thread.daemon = True
        thread.start()

    def update_news(self):
        """更新新闻"""
        self.log_message("\n开始爬取新闻...")

        try:
            from news_spider_v2 import ImprovedFinanceNewsSpider

            spider = ImprovedFinanceNewsSpider()
            news_list = spider.crawl_all(use_sample=False)

            if news_list:
                spider.save_to_json()
                self.log_message(f"成功获取 {len(news_list)} 条新闻")

                # 自动分析
                self.analyze_news()
            else:
                self.log_message("未获取到新闻数据")

        except Exception as e:
            self.log_message(f"爬取失败: {e}")

    def analyze_news_thread(self):
        """在新线程中分析新闻"""
        thread = threading.Thread(target=self.analyze_news)
        thread.daemon = True
        thread.start()

    def analyze_news(self):
        """分析新闻情绪"""
        self.log_message("\n开始分析新闻情绪...")

        try:
            import os
            import json
            from news_analyzer import NewsAnalyzer

            news_dir = 'data/news'
            if not os.path.exists(news_dir):
                self.log_message("未找到新闻数据")
                return

            json_files = [f for f in os.listdir(news_dir)
                         if f.startswith('news_') and f.endswith('.json')]

            if not json_files:
                self.log_message("未找到新闻数据文件")
                return

            latest_file = sorted(json_files)[-1]
            filepath = os.path.join(news_dir, latest_file)

            with open(filepath, 'r', encoding='utf-8') as f:
                news_list = json.load(f)

            analyzer = NewsAnalyzer()
            report_file, sentiment = analyzer.generate_report(news_list)

            self.log_message(f"分析完成！")
            self.log_message(f"情绪得分: {sentiment['overall_score']:.2f}")
            self.log_message(f"情绪倾向: {sentiment['overall_sentiment']}")

            # 刷新显示
            self.refresh_all()

        except Exception as e:
            self.log_message(f"分析失败: {e}")

    def log_message(self, message):
        """记录日志消息"""
        timestamp = datetime.now().strftime('%H:%M:%S')
        log_entry = f"[{timestamp}] {message}\n"

        self.news_log_text.insert(tk.END, log_entry)
        self.news_log_text.see(tk.END)
        self.root.update()


def main():
    """主函数"""
    root = tk.Tk()
    app = TradingSystemGUI(root)
    root.mainloop()


if __name__ == '__main__':
    main()
