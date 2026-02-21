"""
量化交易系统 - Tushare版GUI
使用Tushare Pro API获取专业金融数据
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
import json


class TushareTradingGUI:
    """Tushare版交易系统GUI"""

    def __init__(self, root):
        self.root = root
        self.root.title("量化交易系统 v4.0 - Tushare专业版")
        self.root.geometry("1200x800")

        # 读取Tushare token
        self.tushare_token = self.load_tushare_token()

        self.create_widgets()
        self.load_data()

    def load_tushare_token(self):
        """加载Tushare token"""
        try:
            from config import TUSHARE_TOKEN
            if TUSHARE_TOKEN:
                return TUSHARE_TOKEN
        except:
            pass

        # 尝试从环境变量读取
        token = os.getenv('TUSHARE_TOKEN', '')
        if not token:
            messagebox.showwarning(
                "提示",
                "未设置Tushare token，将使用示例数据\n\n"
                "获取token: https://tushare.pro/register\n"
                "设置方法: 在config.py中设置TUSHARE_TOKEN"
            )
        return token

    def create_widgets(self):
        """创建界面"""

        # 标题
        title_text = "量化交易系统 - Tushare专业版"
        if self.tushare_token:
            title_text += " (已连接)"
        else:
            title_text += " (示例模式)"

        title = ttk.Label(
            self.root,
            text=title_text,
            font=("Microsoft YaHei", 16, "bold")
        )
        title.pack(pady=10)

        # Notebook
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # Tab 1: 市场概览
        self.overview_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.overview_frame, text="市场概览")
        self.overview_text = scrolledtext.ScrolledText(
            self.overview_frame, height=35, font=("Consolas", 10)
        )
        self.overview_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Tab 2: 股票行情
        self.stock_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.stock_frame, text="股票行情")
        self.stock_text = scrolledtext.ScrolledText(
            self.stock_frame, height=35, font=("Consolas", 10)
        )
        self.stock_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Tab 3: 新闻中心
        self.news_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.news_frame, text="新闻中心")
        self.news_text = scrolledtext.ScrolledText(
            self.news_frame, height=35, font=("Microsoft YaHei", 10), wrap=tk.WORD
        )
        self.news_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Tab 4: 市场情绪
        self.sentiment_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.sentiment_frame, text="市场情绪")
        self.sentiment_text = scrolledtext.ScrolledText(
            self.sentiment_frame, height=35, font=("Consolas", 10)
        )
        self.sentiment_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Tab 5: 交易建议
        self.advice_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.advice_frame, text="交易建议")
        self.advice_text = scrolledtext.ScrolledText(
            self.advice_frame, height=35, font=("Consolas", 10)
        )
        self.advice_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Tab 6: 更新日志
        self.log_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.log_frame, text="更新日志")
        self.log_text = scrolledtext.ScrolledText(
            self.log_frame, height=35, font=("Consolas", 9)
        )
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # 按钮
        button_frame = ttk.Frame(self.root)
        button_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Button(
            button_frame, text="刷新全部", command=self.load_data
        ).pack(side=tk.LEFT, padx=5)

        ttk.Button(
            button_frame, text="更新新闻", command=self.update_news_thread
        ).pack(side=tk.LEFT, padx=5)

        ttk.Button(
            button_frame, text="刷新行情", command=self.load_stock_data
        ).pack(side=tk.LEFT, padx=5)

        ttk.Button(
            button_frame, text="设置Token", command=self.set_token
        ).pack(side=tk.LEFT, padx=5)

        ttk.Button(
            button_frame, text="退出", command=self.root.quit
        ).pack(side=tk.RIGHT, padx=5)

    def set_token(self):
        """设置Tushare token"""
        dialog = tk.Toplevel(self.root)
        dialog.title("设置Tushare Token")
        dialog.geometry("500x200")

        ttk.Label(dialog, text="请输入您的Tushare token:").pack(pady=10)

        token_entry = ttk.Entry(dialog, width=50)
        token_entry.pack(pady=5)
        token_entry.insert(0, self.tushare_token)

        ttk.Label(
            dialog,
            text="获取token: https://tushare.pro/register",
            foreground="blue"
        ).pack(pady=5)

        def save_token():
            new_token = token_entry.get().strip()
            if new_token:
                self.tushare_token = new_token
                # 保存到config.py
                try:
                    with open('config.py', 'r', encoding='utf-8') as f:
                        content = f.read()

                    # 更新token
                    import re
                    content = re.sub(
                        r"TUSHARE_TOKEN = get_config\('TUSHARE_TOKEN', '.*?'\)",
                        f"TUSHARE_TOKEN = get_config('TUSHARE_TOKEN', '{new_token}')",
                        content
                    )

                    with open('config.py', 'w', encoding='utf-8') as f:
                        f.write(content)

                    messagebox.showinfo("成功", "Token已保存，请重启程序生效")
                    dialog.destroy()
                except Exception as e:
                    messagebox.showerror("错误", f"保存失败: {e}")
            else:
                messagebox.showwarning("警告", "Token不能为空")

        ttk.Button(dialog, text="保存", command=save_token).pack(pady=10)

    def load_data(self):
        """加载所有数据"""
        try:
            self.load_overview()
            self.load_stock_data()
            self.load_news()
            self.load_sentiment()
            self.load_advice()
            self.log_message("数据加载完成")
        except Exception as e:
            self.log_message(f"加载数据失败: {e}")

    def load_overview(self):
        """加载市场概览"""
        try:
            from news_integration_example import NewsIntegration

            integration = NewsIntegration()
            sentiment = integration.get_market_sentiment()
            position_adj = integration.get_position_adjustment()
            strategy = integration.get_trading_strategy()

            overview = f"""
{'='*80}
                          市场概览 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
{'='*80}

【数据来源】
  股票数据: {'Tushare Pro API' if self.tushare_token else '示例数据'}
  新闻数据: 自动爬取

【新闻情绪】
  情绪得分: {sentiment['overall_score']:.2f} {'[强烈正面]' if sentiment['overall_score'] > 0.5 else '[正面]' if sentiment['overall_score'] > 0.2 else '[中性]' if sentiment['overall_score'] > -0.2 else '[负面]'}
  情绪倾向: {sentiment['overall_sentiment']}
  正面新闻: {sentiment['positive_news']} 条
  负面新闻: {sentiment['negative_news']} 条
  中性新闻: {sentiment['neutral_news']} 条

【仓位建议】
  调整系数: {position_adj:.2%}
  调整幅度: {(position_adj-1)*100:+.1f}%

【交易策略】
  推荐策略: {strategy}

【系统状态】
  数据更新: 实时
  系统版本: 4.0 Tushare专业版
  运行状态: 正常

{'='*80}
"""
            self.overview_text.delete(1.0, tk.END)
            self.overview_text.insert(1.0, overview)

        except Exception as e:
            self.overview_text.delete(1.0, tk.END)
            self.overview_text.insert(1.0, f"加载失败: {e}")

    def load_stock_data(self):
        """加载股票行情数据"""
        try:
            from stock_data_tushare import TushareDataFetcher

            fetcher = TushareDataFetcher(token=self.tushare_token)
            stock_info = fetcher.get_full_stock_info()

            self.stock_text.delete(1.0, tk.END)
            self.stock_text.insert(1.0, stock_info)
            self.log_message("股票行情数据已更新")

        except Exception as e:
            self.stock_text.delete(1.0, tk.END)
            self.stock_text.insert(1.0, f"加载股票数据失败: {e}\n\n请检查Tushare token是否正确")
            self.log_message(f"加载股票数据失败: {e}")

    def load_news(self):
        """加载新闻内容"""
        try:
            news_dir = 'data/news'
            if not os.path.exists(news_dir):
                self.news_text.delete(1.0, tk.END)
                self.news_text.insert(1.0, "新闻目录不存在")
                return

            json_files = [f for f in os.listdir(news_dir)
                         if f.startswith('news_') and f.endswith('.json')]

            if not json_files:
                self.news_text.delete(1.0, tk.END)
                self.news_text.insert(1.0, "暂无新闻数据")
                return

            latest_file = sorted(json_files)[-1]
            filepath = os.path.join(news_dir, latest_file)

            with open(filepath, 'r', encoding='utf-8') as f:
                news_list = json.load(f)

            from news_analyzer import NewsAnalyzer
            analyzer = NewsAnalyzer()

            news_content = f"""
{'='*80}
                              新闻中心
{'='*80}

数据文件: {latest_file}
新闻总数: {len(news_list)} 条
更新时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

{'='*80}

"""

            for i, news in enumerate(news_list, 1):
                sentiment = analyzer.analyze_sentiment(
                    news.get('title', '') + ' ' + news.get('content', '')
                )

                sentiment_label = sentiment['sentiment']
                sentiment_icon = '[+]' if sentiment_label == 'positive' else '[-]' if sentiment_label == 'negative' else '[=]'

                news_content += f"""
【新闻 {i}】 {sentiment_icon} {sentiment_label.upper()}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

标题: {news.get('title', '无标题')}

内容: {news.get('content', '无内容')}

来源: {news.get('source', '未知')}
发布时间: {news.get('publish_time', '未知')}
情绪得分: {sentiment['score']:.2f}

"""

            self.news_text.delete(1.0, tk.END)
            self.news_text.insert(1.0, news_content)

        except Exception as e:
            self.news_text.delete(1.0, tk.END)
            self.news_text.insert(1.0, f"加载新闻失败: {e}")

    def load_sentiment(self):
        """加载市场情绪"""
        try:
            from news_integration_example import NewsIntegration

            integration = NewsIntegration()
            sentiment = integration.get_market_sentiment()

            sentiment_info = f"""
{'='*80}
                            市场情绪分析
{'='*80}

【整体情绪】
  情绪得分: {sentiment['overall_score']:.2f}
  情绪倾向: {sentiment['overall_sentiment']}

【新闻统计】
  正面新闻: {sentiment['positive_news']} 条
  负面新闻: {sentiment['negative_news']} 条
  中性新闻: {sentiment['neutral_news']} 条
  总计: {sentiment['total_news']} 条

【情绪解读】
"""
            score = sentiment['overall_score']
            if score > 0.5:
                sentiment_info += """
  市场情绪: 强烈正面
  投资者信心: 充足
  市场氛围: 乐观积极
  风险偏好: 较高
  建议态度: 积极参与
"""
            elif score > 0.2:
                sentiment_info += """
  市场情绪: 偏向正面
  投资者信心: 较好
  市场氛围: 温和乐观
  风险偏好: 适中偏高
  建议态度: 适度参与
"""
            elif score > -0.2:
                sentiment_info += """
  市场情绪: 中性
  投资者信心: 一般
  市场氛围: 观望为主
  风险偏好: 中等
  建议态度: 谨慎观望
"""
            elif score > -0.5:
                sentiment_info += """
  市场情绪: 偏向负面
  投资者信心: 不足
  市场氛围: 谨慎悲观
  风险偏好: 较低
  建议态度: 控制仓位
"""
            else:
                sentiment_info += """
  市场情绪: 强烈负面
  投资者信心: 严重不足
  市场氛围: 恐慌蔓延
  风险偏好: 极低
  建议态度: 暂停交易
"""

            sentiment_info += f"""
{'='*80}
"""

            self.sentiment_text.delete(1.0, tk.END)
            self.sentiment_text.insert(1.0, sentiment_info)

        except Exception as e:
            self.sentiment_text.delete(1.0, tk.END)
            self.sentiment_text.insert(1.0, f"加载失败: {e}")

    def load_advice(self):
        """加载交易建议"""
        try:
            from news_integration_example import NewsIntegration

            integration = NewsIntegration()
            sentiment = integration.get_market_sentiment()
            position_adj = integration.get_position_adjustment()
            strategy = integration.get_trading_strategy()

            base_position = 100000
            adjusted_position = base_position * position_adj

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

            advice_info = f"""
{'='*80}
                            交易建议
{'='*80}

【仓位管理】
  基础仓位: {base_position:,.0f} 元
  调整后仓位: {adjusted_position:,.0f} 元
  调整幅度: {(position_adj-1)*100:+.1f}%

  说明: {'增加仓位' if position_adj > 1 else '减少仓位' if position_adj < 1 else '保持仓位'}

【风险参数】
  止损比例: {stop_loss:.2%}
  止盈比例: {take_profit:.2%}
  盈亏比: 1:{take_profit/stop_loss:.2f}

  止损金额: {adjusted_position * stop_loss:,.0f} 元
  止盈金额: {adjusted_position * take_profit:,.0f} 元

【推荐策略】
  策略类型: {strategy}

【收益预期】
  潜在收益: {adjusted_position * take_profit:,.0f} 元 (+{take_profit:.1%})
  潜在亏损: {adjusted_position * stop_loss:,.0f} 元 (-{stop_loss:.1%})
  预期收益率: {(take_profit * 0.6 - stop_loss * 0.4):.2%}

【操作建议】
"""
            should_trade = integration.should_trade_today()
            if should_trade:
                if score > 0.5:
                    advice_info += """
  建议: 积极开仓
  理由: 市场情绪强烈正面，投资者信心充足
  操作: 可以适当增加仓位，把握上涨机会
  注意: 设置好止盈止损，防止回调
"""
                elif score > 0.2:
                    advice_info += """
  建议: 适度开仓
  理由: 市场情绪偏向正面，氛围较好
  操作: 按照正常仓位操作，稳健为主
  注意: 关注市场变化，及时调整
"""
                else:
                    advice_info += """
  建议: 正常操作
  理由: 市场情绪中性，观望情绪较重
  操作: 保持正常仓位，谨慎参与
  注意: 严格执行止损，控制风险
"""
            else:
                advice_info += """
  建议: 暂停交易
  理由: 市场情绪极度悲观，风险较大
  操作: 空仓观望，等待市场企稳
  注意: 保护本金，不要盲目抄底
"""

            advice_info += f"""
{'='*80}
"""

            self.advice_text.delete(1.0, tk.END)
            self.advice_text.insert(1.0, advice_info)

        except Exception as e:
            self.advice_text.delete(1.0, tk.END)
            self.advice_text.insert(1.0, f"加载失败: {e}")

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

            spider = ImprovedFinanceNewsSpider()
            news_list = spider.crawl_all(use_sample=False)

            if news_list:
                spider.save_to_json()
                self.log_message(f"成功获取 {len(news_list)} 条新闻")

                analyzer = NewsAnalyzer()
                analyzer.generate_report(news_list)
                self.log_message("情绪分析完成")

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
    app = TushareTradingGUI(root)
    root.mainloop()


if __name__ == '__main__':
    main()
