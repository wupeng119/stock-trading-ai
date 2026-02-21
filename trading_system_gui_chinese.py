"""
量化交易系统 - 中文版GUI
独立EXE版本
"""

import sys
import os

# 设置工作目录
if getattr(sys, 'frozen', False):
    application_path = os.path.dirname(sys.executable)
else:
    application_path = os.path.dirname(os.path.abspath(__file__))

os.chdir(application_path)
sys.path.insert(0, application_path)

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import threading
from datetime import datetime


class ChineseTradingGUI:
    """中文版交易系统GUI"""

    def __init__(self, root):
        self.root = root
        self.root.title("量化交易系统 v1.0")
        self.root.geometry("900x700")

        self.create_widgets()
        self.load_data()

    def create_widgets(self):
        """创建界面"""

        # 标题
        title = ttk.Label(
            self.root,
            text="量化交易系统 - 新闻情绪驱动",
            font=("Microsoft YaHei", 16, "bold")
        )
        title.pack(pady=10)

        # Notebook
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # Tab 1: 系统状态
        self.status_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.status_frame, text="系统状态")

        self.status_text = scrolledtext.ScrolledText(
            self.status_frame,
            height=30,
            font=("Consolas", 10)
        )
        self.status_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Tab 2: 市场情绪
        self.sentiment_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.sentiment_frame, text="市场情绪")

        self.sentiment_text = scrolledtext.ScrolledText(
            self.sentiment_frame,
            height=30,
            font=("Consolas", 10)
        )
        self.sentiment_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Tab 3: 交易建议
        self.advice_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.advice_frame, text="交易建议")

        self.advice_text = scrolledtext.ScrolledText(
            self.advice_frame,
            height=30,
            font=("Consolas", 10)
        )
        self.advice_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Tab 4: 更新日志
        self.log_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.log_frame, text="更新日志")

        self.log_text = scrolledtext.ScrolledText(
            self.log_frame,
            height=30,
            font=("Consolas", 9)
        )
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # 按钮
        button_frame = ttk.Frame(self.root)
        button_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Button(
            button_frame,
            text="刷新数据",
            command=self.load_data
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

    def load_data(self):
        """加载数据"""
        try:
            from news_integration_example import NewsIntegration

            integration = NewsIntegration()
            sentiment = integration.get_market_sentiment()
            position_adj = integration.get_position_adjustment()
            strategy = integration.get_trading_strategy()

            # 系统状态
            status_info = f"""
系统状态报告
{'='*70}
生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

市场情绪:
  情绪得分: {sentiment['overall_score']:.2f}
  情绪倾向: {sentiment['overall_sentiment']}
  正面新闻: {sentiment['positive_news']} 条
  负面新闻: {sentiment['negative_news']} 条
  中性新闻: {sentiment['neutral_news']} 条

系统状态: 运行中
版本: 1.0
"""
            self.status_text.delete(1.0, tk.END)
            self.status_text.insert(1.0, status_info)

            # 市场情绪
            sentiment_info = f"""
市场情绪分析
{'='*70}

情绪得分: {sentiment['overall_score']:.2f}
情绪倾向: {sentiment['overall_sentiment']}

新闻统计:
  正面新闻: {sentiment['positive_news']} 条
  负面新闻: {sentiment['negative_news']} 条
  中性新闻: {sentiment['neutral_news']} 条
  总计: {sentiment['total_news']} 条

情绪解读:
"""
            score = sentiment['overall_score']
            if score > 0.5:
                sentiment_info += "  市场情绪强烈正面，投资者信心充足\n"
            elif score > 0.2:
                sentiment_info += "  市场情绪偏向正面，氛围较好\n"
            elif score > -0.2:
                sentiment_info += "  市场情绪中性，观望情绪较重\n"
            elif score > -0.5:
                sentiment_info += "  市场情绪偏向负面，谨慎情绪上升\n"
            else:
                sentiment_info += "  市场情绪强烈负面，恐慌情绪蔓延\n"

            self.sentiment_text.delete(1.0, tk.END)
            self.sentiment_text.insert(1.0, sentiment_info)

            # 交易建议
            base_position = 50000
            adjusted_position = base_position * position_adj

            base_stop_loss = 0.05
            base_take_profit = 0.15

            if score > 0.3:
                stop_loss = base_stop_loss * 1.1
                take_profit = base_take_profit * 1.2
            elif score < -0.3:
                stop_loss = base_stop_loss * 0.8
                take_profit = base_take_profit * 0.8
            else:
                stop_loss = base_stop_loss
                take_profit = base_take_profit

            advice_info = f"""
交易建议
{'='*70}

仓位管理:
  基础仓位: {base_position:,.0f} 元
  调整后仓位: {adjusted_position:,.0f} 元
  调整幅度: {(position_adj-1)*100:+.1f}%

风险参数:
  止损: {stop_loss:.1%}
  止盈: {take_profit:.1%}
  盈亏比: 1:{take_profit/stop_loss:.2f}

推荐策略: {strategy}

收益预期:
  潜在收益: {adjusted_position * take_profit:,.0f} 元
  潜在亏损: {adjusted_position * stop_loss:,.0f} 元

操作建议:
"""
            should_trade = integration.should_trade_today()
            if should_trade:
                if score > 0.5:
                    advice_info += "  [建议] 积极开仓\n"
                    advice_info += "  理由: 市场情绪强烈正面\n"
                elif score > 0.2:
                    advice_info += "  [建议] 适度开仓\n"
                    advice_info += "  理由: 市场情绪偏向正面\n"
                else:
                    advice_info += "  [建议] 正常操作\n"
                    advice_info += "  理由: 市场情绪中性\n"
            else:
                advice_info += "  [建议] 暂停交易\n"
                advice_info += "  理由: 市场情绪极度悲观\n"

            self.advice_text.delete(1.0, tk.END)
            self.advice_text.insert(1.0, advice_info)

            self.log_message("数据加载完成")

        except Exception as e:
            messagebox.showerror("错误", f"加载数据失败: {e}")
            self.log_message(f"错误: {e}")

    def update_news_thread(self):
        """在线程中更新新闻"""
        thread = threading.Thread(target=self.update_news)
        thread.daemon = True
        thread.start()

    def update_news(self):
        """更新新闻"""
        try:
            self.log_message("开始爬取新闻...")

            from news_spider_v2 import ImprovedFinanceNewsSpider
            from news_analyzer import NewsAnalyzer

            # 爬取新闻
            spider = ImprovedFinanceNewsSpider()
            news_list = spider.crawl_all(use_sample=False)

            if news_list:
                spider.save_to_json()
                self.log_message(f"成功获取 {len(news_list)} 条新闻")

                # 分析情绪
                analyzer = NewsAnalyzer()
                analyzer.generate_report(news_list)
                self.log_message("情绪分析完成")

                # 刷新显示
                self.load_data()

                messagebox.showinfo("成功", f"更新了 {len(news_list)} 条新闻")
            else:
                self.log_message("未获取到新闻数据")
                messagebox.showwarning("警告", "未获取到新闻数据")

        except Exception as e:
            self.log_message(f"更新失败: {e}")
            messagebox.showerror("错误", f"更新失败: {e}")

    def log_message(self, message):
        """记录日志"""
        timestamp = datetime.now().strftime('%H:%M:%S')
        log_entry = f"[{timestamp}] {message}\n"

        self.log_text.insert(tk.END, log_entry)
        self.log_text.see(tk.END)
        self.root.update()


def main():
    """主函数"""
    root = tk.Tk()
    app = ChineseTradingGUI(root)
    root.mainloop()


if __name__ == '__main__':
    main()
