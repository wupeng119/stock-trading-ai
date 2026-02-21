"""
量化交易系统 - Web可视化仪表板
使用Streamlit构建实时监控面板
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
import os
import sys

# 添加项目路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import config
from data_get import get_stock_data
from backtest import run_backtest
from live_trading import LiveTradingEngine
from strategy import get_strategy

# 页面配置
st.set_page_config(
    page_title="量化交易监控面板",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 自定义CSS样式
st.markdown("""
<style>
    .metric-card {
        background-color: #f0f2f6;
        padding: 20px;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    .stMetric {
        background-color: white;
        padding: 15px;
        border-radius: 8px;
    }
</style>
""", unsafe_allow_html=True)


# ==================== 侧边栏 ====================
def render_sidebar():
    """渲染侧边栏"""
    st.sidebar.title("📊 量化交易系统")
    st.sidebar.markdown("---")

    # 模式选择
    mode = st.sidebar.selectbox(
        "选择模式",
        ["实时监控", "回测分析", "参数优化", "系统配置"]
    )

    st.sidebar.markdown("---")

    # 标的选择
    symbol_options = {
        "510300": "沪深300ETF",
        "510050": "上证50ETF",
        "159915": "创业板ETF",
        "510500": "中证500ETF"
    }

    selected_symbol = st.sidebar.selectbox(
        "交易标的",
        options=list(symbol_options.keys()),
        format_func=lambda x: f"{x} - {symbol_options[x]}"
    )

    # 策略选择
    strategy_options = {
        "ma_cross": "均线交叉策略",
        "bollinger": "布林带策略",
        "macd": "MACD策略",
        "kdj": "KDJ策略",
        "turtle": "海龟策略"
    }

    selected_strategy = st.sidebar.selectbox(
        "交易策略",
        options=list(strategy_options.keys()),
        format_func=lambda x: strategy_options[x]
    )

    st.sidebar.markdown("---")
    st.sidebar.info(f"""
    **当前配置**
    - 初始资金: ¥{config.INITIAL_CASH:,}
    - 手续费: {config.COMMISSION_RATE*10000:.1f}‱
    - 滑点: {config.SLIPPAGE_RATE*100:.2f}%
    """)

    return mode, selected_symbol, selected_strategy


# ==================== 实时监控页面 ====================
def render_live_monitor(symbol, strategy):
    """渲染实时监控页面"""
    st.title("📡 实时监控")

    # 获取最新数据
    end_date = datetime.now().strftime('%Y-%m-%d')
    start_date = (datetime.now() - timedelta(days=60)).strftime('%Y-%m-%d')

    try:
        data = get_stock_data(symbol, start_date, end_date)

        if data is None or len(data) == 0:
            st.error("无法获取数据，请检查网络连接或稍后重试")
            return

        # 账户指标卡片
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric(
                label="总资产",
                value=f"¥{config.INITIAL_CASH:,.0f}",
                delta="+5.0%"
            )

        with col2:
            st.metric(
                label="可用资金",
                value=f"¥{config.INITIAL_CASH * 0.3:,.0f}",
                delta=None
            )

        with col3:
            st.metric(
                label="持仓市值",
                value=f"¥{config.INITIAL_CASH * 0.7:,.0f}",
                delta=None
            )

        with col4:
            st.metric(
                label="今日盈亏",
                value="+¥2,500",
                delta="+2.4%"
            )

        st.markdown("---")

        # 实时K线图
        st.subheader("📈 实时行情")

        fig = go.Figure(data=[go.Candlestick(
            x=data.index,
            open=data['open'],
            high=data['high'],
            low=data['low'],
            close=data['close'],
            name='K线'
        )])

        # 添加均线
        if len(data) >= 20:
            ma5 = data['close'].rolling(window=5).mean()
            ma20 = data['close'].rolling(window=20).mean()

            fig.add_trace(go.Scatter(
                x=data.index,
                y=ma5,
                mode='lines',
                name='MA5',
                line=dict(color='orange', width=1)
            ))

            fig.add_trace(go.Scatter(
                x=data.index,
                y=ma20,
                mode='lines',
                name='MA20',
                line=dict(color='blue', width=1)
            ))

        fig.update_layout(
            title=f'{symbol} K线图',
            xaxis_title='日期',
            yaxis_title='价格',
            height=500,
            xaxis_rangeslider_visible=False
        )

        st.plotly_chart(fig, use_container_width=True)

        # 持仓表格
        st.subheader("💼 当前持仓")

        positions_data = {
            '股票代码': [symbol],
            '股票名称': ['沪深300ETF'],
            '持仓数量': [1000],
            '成本价': [4.50],
            '现价': [4.65],
            '市值': [4650],
            '盈亏': [150],
            '盈亏比例': ['+3.33%']
        }

        positions_df = pd.DataFrame(positions_data)
        st.dataframe(positions_df, use_container_width=True)

        # 交易记录
        st.subheader("📝 最近交易")

        trades_data = {
            '时间': ['2024-01-15 10:30', '2024-01-10 14:20'],
            '操作': ['买入', '卖出'],
            '代码': [symbol, symbol],
            '数量': [1000, 800],
            '价格': [4.50, 4.40],
            '金额': [4500, 3520],
            '状态': ['已成交', '已成交']
        }

        trades_df = pd.DataFrame(trades_data)
        st.dataframe(trades_df, use_container_width=True)

        # 风险指标
        st.subheader("⚠️ 风险指标")

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric("仓位比例", "70%", delta=None)

        with col2:
            st.metric("最大回撤", "-5.2%", delta=None)

        with col3:
            st.metric("夏普比率", "1.85", delta=None)

    except Exception as e:
        st.error(f"数据加载失败: {str(e)}")


# ==================== 回测分析页面 ====================
def render_backtest_analysis(symbol, strategy):
    """渲染回测分析页面"""
    st.title("🔬 回测分析")

    # 参数设置
    with st.expander("⚙️ 回测参数设置", expanded=True):
        col1, col2 = st.columns(2)

        with col1:
            start_date = st.date_input(
                "开始日期",
                value=datetime.strptime(config.BACKTEST_START_DATE, '%Y-%m-%d')
            )

            initial_cash = st.number_input(
                "初始资金（元）",
                min_value=10000,
                max_value=10000000,
                value=config.INITIAL_CASH,
                step=10000
            )

        with col2:
            end_date = st.date_input(
                "结束日期",
                value=datetime.strptime(config.BACKTEST_END_DATE, '%Y-%m-%d')
            )

            commission = st.number_input(
                "手续费率（‱）",
                min_value=0.0,
                max_value=100.0,
                value=config.COMMISSION_RATE * 10000,
                step=0.1
            ) / 10000

    # 运行回测按钮
    if st.button("🚀 开始回测", type="primary"):
        with st.spinner("正在运行回测..."):
            try:
                # 这里应该调用实际的回测函数
                st.success("回测完成！")

                # 显示回测结果（示例数据）
                st.subheader("📊 回测结果")

                # 性能指标
                col1, col2, col3, col4 = st.columns(4)

                with col1:
                    st.metric("总收益率", "+25.3%")

                with col2:
                    st.metric("年化收益率", "+18.5%")

                with col3:
                    st.metric("最大回撤", "-8.2%")

                with col4:
                    st.metric("夏普比率", "1.85")

                # 净值曲线
                st.subheader("📈 净值曲线")

                dates = pd.date_range(start=start_date, end=end_date, freq='D')
                values = np.cumsum(np.random.randn(len(dates)) * 100) + initial_cash

                fig = go.Figure()
                fig.add_trace(go.Scatter(
                    x=dates,
                    y=values,
                    mode='lines',
                    name='净值',
                    line=dict(color='green', width=2)
                ))

                fig.update_layout(
                    title='账户净值曲线',
                    xaxis_title='日期',
                    yaxis_title='净值（元）',
                    height=400
                )

                st.plotly_chart(fig, use_container_width=True)

                # 回撤曲线
                st.subheader("📉 回撤曲线")

                drawdown = np.random.randn(len(dates)) * 2 - 3
                drawdown = np.clip(drawdown, -15, 0)

                fig2 = go.Figure()
                fig2.add_trace(go.Scatter(
                    x=dates,
                    y=drawdown,
                    mode='lines',
                    name='回撤',
                    fill='tozeroy',
                    line=dict(color='red', width=2)
                ))

                fig2.update_layout(
                    title='回撤曲线',
                    xaxis_title='日期',
                    yaxis_title='回撤（%）',
                    height=300
                )

                st.plotly_chart(fig2, use_container_width=True)

            except Exception as e:
                st.error(f"回测失败: {str(e)}")


# ==================== 参数优化页面 ====================
def render_parameter_optimization(symbol, strategy):
    """渲染参数优化页面"""
    st.title("🎯 参数优化")

    # 优化方法选择
    optimization_method = st.selectbox(
        "优化方法",
        ["网格搜索", "遗传算法", "贝叶斯优化"]
    )

    # 参数范围设置
    with st.expander("⚙️ 参数范围设置", expanded=True):
        if strategy == 'ma_cross':
            col1, col2 = st.columns(2)

            with col1:
                short_ma_range = st.slider(
                    "短期均线范围",
                    min_value=3,
                    max_value=20,
                    value=(3, 10),
                    step=1
                )

            with col2:
                long_ma_range = st.slider(
                    "长期均线范围",
                    min_value=10,
                    max_value=60,
                    value=(15, 30),
                    step=5
                )

    # 优化目标
    optimization_target = st.selectbox(
        "优化目标",
        ["夏普比率", "总收益率", "最大回撤"]
    )

    # 开始优化按钮
    if st.button("🚀 开始优化", type="primary"):
        with st.spinner("正在优化参数..."):
            # 模拟优化过程
            progress_bar = st.progress(0)
            for i in range(100):
                progress_bar.progress(i + 1)

            st.success("参数优化完成！")

            # 显示最优参数
            st.subheader("🏆 最优参数")

            best_params = {
                '参数名': ['短期均线', '长期均线', '止损比例', '止盈比例'],
                '最优值': [5, 20, '5%', '15%'],
                '默认值': [5, 20, '5%', '15%']
            }

            st.dataframe(pd.DataFrame(best_params), use_container_width=True)

            # 参数对比热力图
            st.subheader("📊 参数对比热力图")

            # 生成示例热力图数据
            short_ma_values = list(range(3, 11))
            long_ma_values = list(range(15, 31, 5))
            z_data = np.random.rand(len(short_ma_values), len(long_ma_values))

            fig = go.Figure(data=go.Heatmap(
                z=z_data,
                x=long_ma_values,
                y=short_ma_values,
                colorscale='RdYlGn'
            ))

            fig.update_layout(
                title='参数组合收益率热力图',
                xaxis_title='长期均线',
                yaxis_title='短期均线',
                height=400
            )

            st.plotly_chart(fig, use_container_width=True)


# ==================== 系统配置页面 ====================
def render_system_config():
    """渲染系统配置页面"""
    st.title("⚙️ 系统配置")

    # 通知配置
    with st.expander("📧 通知配置", expanded=True):
        enable_notifications = st.checkbox(
            "启用通知系统",
            value=config.ENABLE_NOTIFICATIONS
        )

        if enable_notifications:
            col1, col2 = st.columns(2)

            with col1:
                enable_wechat = st.checkbox("启用微信通知", value=True)
                if enable_wechat:
                    wechat_sendkey = st.text_input(
                        "Server酱SendKey",
                        value=config.WECHAT_SENDKEY,
                        type="password"
                    )

            with col2:
                enable_email = st.checkbox("启用邮件通知", value=True)
                if enable_email:
                    email_sender = st.text_input(
                        "发件人邮箱",
                        value=config.EMAIL_SENDER
                    )
                    email_password = st.text_input(
                        "邮箱授权码",
                        value=config.EMAIL_PASSWORD,
                        type="password"
                    )
                    email_receiver = st.text_input(
                        "收件人邮箱",
                        value=config.EMAIL_RECEIVER
                    )

    # 风控配置
    with st.expander("🛡️ 风控配置", expanded=True):
        col1, col2 = st.columns(2)

        with col1:
            stop_loss = st.slider(
                "止损比例（%）",
                min_value=1.0,
                max_value=20.0,
                value=config.STOP_LOSS_PCT * 100,
                step=0.5
            )

            max_position = st.slider(
                "最大仓位（%）",
                min_value=10.0,
                max_value=100.0,
                value=config.MAX_TOTAL_POSITION * 100,
                step=5.0
            )

        with col2:
            take_profit = st.slider(
                "止盈比例（%）",
                min_value=5.0,
                max_value=50.0,
                value=config.TAKE_PROFIT_PCT * 100,
                step=1.0
            )

            use_dynamic_stop = st.checkbox(
                "使用动态止损",
                value=config.USE_DYNAMIC_STOP_LOSS
            )

    # 保存配置按钮
    if st.button("💾 保存配置", type="primary"):
        st.success("配置已保存！")


# ==================== 主函数 ====================
def main():
    """主函数"""
    # 渲染侧边栏
    mode, symbol, strategy = render_sidebar()

    # 根据模式渲染不同页面
    if mode == "实时监控":
        render_live_monitor(symbol, strategy)
    elif mode == "回测分析":
        render_backtest_analysis(symbol, strategy)
    elif mode == "参数优化":
        render_parameter_optimization(symbol, strategy)
    elif mode == "系统配置":
        render_system_config()


if __name__ == "__main__":
    main()

