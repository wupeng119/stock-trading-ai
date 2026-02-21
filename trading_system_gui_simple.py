"""
量化交易系统 - 简化版GUI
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


class SimpleTradingGUI:
    """简化版交易系统GUI"""

    def __init__(self, root):
        self.root = root
        self.root.title("Quant Trading System v1.0")
        self.root.geometry("800x600")

        self.create_widgets()
        self.load_data()

    def create_widgets(self):
        """创建界面"""

        # 标题
        title = ttk.Label(
            self.root,
            text="Quantitative Trading System",
            font=("Arial", 16, "bold")
        )
        title.pack(pady=10)

        # Notebook
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # Tab 1: Status
        self.status_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.status_frame, text="System Status")

        self.status_text = scrolledtext.ScrolledText(
            self.status_frame,
            height=25,
            font=("Consolas", 10)
        )
        self.status_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Tab 2: Sentiment
        self.sentiment_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.sentiment_frame, text="Market Sentiment")

        self.sentiment_text = scrolledtext.ScrolledText(
            self.sentiment_frame,
            height=25,
            font=("Consolas", 10)
        )
        self.sentiment_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Tab 3: Advice
        self.advice_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.advice_frame, text="Trading Advice")

        self.advice_text = scrolledtext.ScrolledText(
            self.advice_frame,
            height=25,
            font=("Consolas", 10)
        )
        self.advice_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Buttons
        button_frame = ttk.Frame(self.root)
        button_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Button(
            button_frame,
            text="Refresh",
            command=self.load_data
        ).pack(side=tk.LEFT, padx=5)

        ttk.Button(
            button_frame,
            text="Update News",
            command=self.update_news_thread
        ).pack(side=tk.LEFT, padx=5)

        ttk.Button(
            button_frame,
            text="Exit",
            command=self.root.quit
        ).pack(side=tk.RIGHT, padx=5)

    def load_data(self):
        """Load data"""
        try:
            from news_integration_example import NewsIntegration

            integration = NewsIntegration()
            sentiment = integration.get_market_sentiment()
            position_adj = integration.get_position_adjustment()
            strategy = integration.get_trading_strategy()

            # Status
            status_info = f"""
System Status Report
{'='*70}
Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

Market Sentiment:
  Score: {sentiment['overall_score']:.2f}
  Trend: {sentiment['overall_sentiment']}
  Positive News: {sentiment['positive_news']}
  Negative News: {sentiment['negative_news']}
  Neutral News: {sentiment['neutral_news']}

System: Running
Version: 1.0
"""
            self.status_text.delete(1.0, tk.END)
            self.status_text.insert(1.0, status_info)

            # Sentiment
            sentiment_info = f"""
Market Sentiment Analysis
{'='*70}

Sentiment Score: {sentiment['overall_score']:.2f}
Sentiment Trend: {sentiment['overall_sentiment']}

News Statistics:
  Positive: {sentiment['positive_news']}
  Negative: {sentiment['negative_news']}
  Neutral: {sentiment['neutral_news']}
  Total: {sentiment['total_news']}

Interpretation:
"""
            score = sentiment['overall_score']
            if score > 0.5:
                sentiment_info += "  Strong positive sentiment\n"
            elif score > 0.2:
                sentiment_info += "  Positive sentiment\n"
            elif score > -0.2:
                sentiment_info += "  Neutral sentiment\n"
            elif score > -0.5:
                sentiment_info += "  Negative sentiment\n"
            else:
                sentiment_info += "  Strong negative sentiment\n"

            self.sentiment_text.delete(1.0, tk.END)
            self.sentiment_text.insert(1.0, sentiment_info)

            # Advice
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
Trading Advice
{'='*70}

Position Management:
  Base Position: {base_position:,.0f}
  Adjusted Position: {adjusted_position:,.0f}
  Adjustment: {(position_adj-1)*100:+.1f}%

Risk Parameters:
  Stop Loss: {stop_loss:.1%}
  Take Profit: {take_profit:.1%}
  Risk/Reward: 1:{take_profit/stop_loss:.2f}

Strategy: {strategy}

Expected Returns:
  Potential Profit: {adjusted_position * take_profit:,.0f}
  Potential Loss: {adjusted_position * stop_loss:,.0f}

Recommendation:
"""
            should_trade = integration.should_trade_today()
            if should_trade:
                if score > 0.5:
                    advice_info += "  [Advice] Aggressive Entry\n"
                elif score > 0.2:
                    advice_info += "  [Advice] Moderate Entry\n"
                else:
                    advice_info += "  [Advice] Normal Operation\n"
            else:
                advice_info += "  [Advice] Hold / Wait\n"

            self.advice_text.delete(1.0, tk.END)
            self.advice_text.insert(1.0, advice_info)

        except Exception as e:
            messagebox.showerror("Error", f"Failed to load data: {e}")

    def update_news_thread(self):
        """Update news in thread"""
        thread = threading.Thread(target=self.update_news)
        thread.daemon = True
        thread.start()

    def update_news(self):
        """Update news"""
        try:
            from news_spider_v2 import ImprovedFinanceNewsSpider
            from news_analyzer import NewsAnalyzer
            import json

            # Crawl news
            spider = ImprovedFinanceNewsSpider()
            news_list = spider.crawl_all(use_sample=False)

            if news_list:
                spider.save_to_json()

                # Analyze
                analyzer = NewsAnalyzer()
                analyzer.generate_report(news_list)

                messagebox.showinfo("Success", f"Updated {len(news_list)} news items")

                # Refresh
                self.load_data()
            else:
                messagebox.showwarning("Warning", "No news data retrieved")

        except Exception as e:
            messagebox.showerror("Error", f"Update failed: {e}")


def main():
    """Main function"""
    root = tk.Tk()
    app = SimpleTradingGUI(root)
    root.mainloop()


if __name__ == '__main__':
    main()
