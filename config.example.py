"""
量化交易系统 - 配置文件模板
使用说明：
1. 复制此文件为 config.py（如果需要自定义配置）
2. 或者直接使用默认的 config.py（推荐）
3. 敏感信息请在 .env 文件中配置，不要在此文件中硬编码

注意：
- 本文件仅作为配置参考
- 实际使用时，敏感信息（API密钥、密码等）应通过环境变量配置
- 参考 .env.example 文件配置环境变量
"""

import os
from datetime import datetime

# 导入配置加载器（从环境变量读取敏感信息）
try:
    from config_loader import get_config, get_config_int, get_config_bool
except ImportError:
    # 如果 config_loader 不存在，使用默认实现
    def get_config(key, default=''):
        return os.getenv(key, default)
    def get_config_int(key, default=0):
        value = os.getenv(key)
        return int(value) if value else default
    def get_config_bool(key, default=False):
        value = os.getenv(key)
        return value.lower() in ('true', '1', 'yes') if value else default

# ==================== 项目路径配置 ====================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')
LOGS_DIR = os.path.join(BASE_DIR, 'logs')
REPORTS_DIR = os.path.join(BASE_DIR, 'reports')
CHARTS_DIR = os.path.join(BASE_DIR, 'charts')

# 确保目录存在
for directory in [DATA_DIR, LOGS_DIR, REPORTS_DIR, CHARTS_DIR]:
    os.makedirs(directory, exist_ok=True)

# ==================== 交易标的配置 ====================
# 主要交易标的：沪深300ETF
SYMBOL = '510300'  # 沪深300ETF代码
SYMBOL_NAME = '沪深300ETF'
MARKET = 'SH'  # 上海证券交易所

# 多标的配置（可选）
SYMBOLS = {
    '510300': {
        'name': '沪深300ETF',
        'market': 'SH',
        'max_position': 0.30,  # 单标的最大仓位30%
        'strategy': 'ma_cross',
        'short_ma': 10,
        'long_ma': 15,
    },
    '510050': {
        'name': '上证50ETF',
        'market': 'SH',
        'max_position': 0.25,
        'strategy': 'ma_cross',
        'short_ma': 10,
        'long_ma': 15,
    },
    '159915': {
        'name': '创业板ETF',
        'market': 'SZ',
        'max_position': 0.20,
        'strategy': 'bollinger',
    },
    '510500': {
        'name': '中证500ETF',
        'market': 'SH',
        'max_position': 0.25,
        'strategy': 'macd',
    },
}

# 多标的总仓位限制
MULTI_SYMBOL_MAX_TOTAL_POSITION = 0.80  # 所有标的合计最大80%
MULTI_SYMBOL_ENABLED = False  # 是否启用多标的交易

# ==================== 回测参数配置 ====================
# 初始资金（元）
INITIAL_CASH = 100000  # 10万元（可根据实际情况调整）

# 交易费用
COMMISSION_RATE = 0.0001  # 手续费：万1双向（0.01%）
SLIPPAGE_RATE = 0.001     # 滑点：0.1%

# 交易单位
LOT_SIZE = 100  # 每手100份

# 回测时间范围
BACKTEST_START_DATE = '2019-01-01'  # 回测开始日期
BACKTEST_END_DATE = '2024-12-31'    # 回测结束日期

# ==================== 策略参数配置 ====================
# 均线参数
SHORT_MA_PERIOD = 10  # 短期均线周期（5-20日）
LONG_MA_PERIOD = 15   # 长期均线周期（10-60日）

# 成交量参数
VOLUME_MA_PERIOD = 5      # 成交量均线周期（5日）
VOLUME_THRESHOLD = 1.2    # 成交量阈值（1.2倍）

# 止损止盈参数
STOP_LOSS_PCT = 0.03   # 止损比例：3%（建议2%-5%）
TAKE_PROFIT_PCT = 0.10 # 止盈比例：10%（建议8%-15%）

# 动态止损止盈配置（基于ATR）
USE_DYNAMIC_STOP_LOSS = True    # 是否使用动态止损
ATR_PERIOD = 14                 # ATR计算周期
ATR_STOP_MULTIPLIER = 2.0       # 止损倍数（2倍ATR）
ATR_PROFIT_MULTIPLIER = 4.0     # 止盈倍数（4倍ATR）
MIN_STOP_LOSS_PCT = 0.03        # 最小止损比例（3%）
MAX_STOP_LOSS_PCT = 0.10        # 最大止损比例（10%）
USE_TRAILING_STOP = True        # 是否使用移动止损
TRAILING_STOP_ACTIVATION = 0.05 # 移动止损激活阈值（盈利5%后启动）

# 仓位管理参数
MAX_SINGLE_POSITION = 0.05  # 单次最大开仓比例：5%（建议3%-10%）
MAX_TOTAL_POSITION = 0.70   # 总仓位上限：70%（建议50%-80%）
PROFIT_ADD_POSITION = 0.10  # 浮盈加仓阈值：10%

# RSI参数（辅助指标）
RSI_PERIOD = 14        # RSI周期
RSI_OVERBOUGHT = 70    # 超买阈值
RSI_OVERSOLD = 30      # 超卖阈值

# MACD策略参数
MACD_FAST = 12         # MACD快线周期
MACD_SLOW = 26         # MACD慢线周期
MACD_SIGNAL = 9        # MACD信号线周期

# KDJ策略参数
KDJ_PERIOD = 9         # KDJ周期
KDJ_OVERSOLD = 20      # 超卖阈值
KDJ_OVERBOUGHT = 80    # 超买阈值

# 海龟策略参数
TURTLE_ENTRY_PERIOD = 20    # 入场周期（突破N日最高价）
TURTLE_EXIT_PERIOD = 10     # 出场周期（跌破N日最低价）
TURTLE_ATR_PERIOD = 20      # ATR计算周期
TURTLE_RISK_PER_TRADE = 0.02  # 每次交易风险比例（2%）
TURTLE_MAX_UNITS = 4        # 最大加仓单位数
TURTLE_UNIT_ADD_ATR = 0.5   # 加仓ATR倍数

# ==================== 风控参数配置 ====================
# 单标的风控
SINGLE_LOSS_ALERT = 0.05   # 单标的浮亏预警：5%
SINGLE_LOSS_LIMIT = 0.10   # 单标的浮亏限制：10%

# 总账户风控
TOTAL_LOSS_ALERT = 0.10    # 总账户浮亏预警：10%
TOTAL_LOSS_LIMIT = 0.15    # 总账户浮亏限制：15%（触发清仓）
POSITION_ALERT = 0.70      # 总仓位预警：70%

# 暂停交易时间
SUSPEND_DAYS = 30  # 触发清仓后暂停交易天数

# ==================== 实盘交易配置 ====================
# ⚠️ 注意：实盘交易功能未完整实现，仅支持模拟交易
# 如需实盘交易，请参考 LIVE_TRADING_IMPLEMENTATION_GUIDE.md

# 监控频率
MONITOR_INTERVAL = 600  # 实盘监控间隔（秒），默认10分钟

# 交易时间（A股交易时间）
TRADING_HOURS = {
    'morning_start': '09:30',
    'morning_end': '11:30',
    'afternoon_start': '13:00',
    'afternoon_end': '15:00'
}

# API配置（从环境变量读取，不要在此处硬编码）
# 请在 .env 文件中配置以下变量：
# BROKER_TYPE=tdx
# BROKER_HOST=localhost
# BROKER_PORT=7709
# BROKER_ACCOUNT=your_account
# BROKER_PASSWORD=your_password
BROKER_API = {
    'type': get_config('BROKER_TYPE', 'tdx'),  # 通达信：tdx，同花顺：ths
    'host': get_config('BROKER_HOST', 'localhost'),
    'port': get_config_int('BROKER_PORT', 7709),
    'account': get_config('BROKER_ACCOUNT', ''),  # 从环境变量读取
    'password': get_config('BROKER_PASSWORD', '')  # 从环境变量读取
}

# ==================== 通知系统配置 ====================
# 通知系统总开关
ENABLE_NOTIFICATIONS = True

# 启用的通知渠道
NOTIFICATION_CHANNELS = ['wechat']  # 可选：'wechat', 'email'

# 微信通知配置（Server酱）
# 获取SendKey: https://sct.ftqq.com/
# 请在 .env 文件中配置 WECHAT_SENDKEY
WECHAT_SENDKEY = get_config('WECHAT_SENDKEY', '')  # 从环境变量读取

# 邮件通知配置（从环境变量读取）
# 请在 .env 文件中配置以下变量：
# EMAIL_SMTP_SERVER=smtp.qq.com
# EMAIL_SMTP_PORT=465
# EMAIL_SENDER=your_email@qq.com
# EMAIL_PASSWORD=your_email_auth_code
# EMAIL_RECEIVER=receiver_email@qq.com
EMAIL_SMTP_SERVER = get_config('EMAIL_SMTP_SERVER', 'smtp.qq.com')
EMAIL_SMTP_PORT = get_config_int('EMAIL_SMTP_PORT', 465)
EMAIL_SENDER = get_config('EMAIL_SENDER', '')
EMAIL_PASSWORD = get_config('EMAIL_PASSWORD', '')  # 从环境变量读取
EMAIL_RECEIVER = get_config('EMAIL_RECEIVER', '')

# 通知级别配置
NOTIFY_ON_TRADE = True           # 交易时通知
NOTIFY_ON_RISK_WARNING = True    # 风险预警通知
NOTIFY_ON_RISK_CRITICAL = True   # 严重风险通知
DAILY_REPORT = True              # 每日选股报告
WEEKLY_REPORT = False            # 每周报告

# ==================== 机器学习配置 ====================
# 参数优化配置
OPTIMIZE_PARAMS = {
    'short_ma': [3, 5, 7, 10],           # 短期均线候选值
    'long_ma': [15, 20, 25, 30],         # 长期均线候选值
    'volume_threshold': [1.1, 1.2, 1.3, 1.5],  # 成交量阈值候选值
    'stop_loss': [0.03, 0.05, 0.07],     # 止损比例候选值
    'take_profit': [0.10, 0.15, 0.20]    # 止盈比例候选值
}

# 优化目标
OPTIMIZE_OBJECTIVE = 'sharpe'  # 优化目标：sharpe（夏普比率）、return（收益率）、drawdown（最大回撤）

# 市场风格识别配置
MARKET_STYLE_WINDOW = 30  # 市场风格识别窗口期（天）
MARKET_STYLE_FEATURES = ['return', 'volatility', 'ma_alignment']  # 识别特征

# 学习频率
DAILY_OPTIMIZE = True      # 是否每日微调参数
MONTHLY_RETRAIN = True     # 是否每月重新训练
STYLE_CHECK_INTERVAL = 1   # 市场风格检查间隔（天）

# 策略有效性监控
PERFORMANCE_THRESHOLD = 0.5  # 实盘收益低于回测收益的阈值（50%）
UNDERPERFORM_WEEKS = 3       # 连续低于阈值的周数触发预警

# ==================== 数据获取配置 ====================
# 数据源
DATA_SOURCE = 'akshare'  # 数据源：akshare（免费）, tushare（需要token）

# Tushare配置（如果使用tushare数据源）
# 获取token: https://tushare.pro/register
# 请在 .env 文件中配置 TUSHARE_TOKEN
TUSHARE_TOKEN = get_config('TUSHARE_TOKEN', '')  # 从环境变量读取

# 数据更新频率
DATA_UPDATE_INTERVAL = 'daily'  # 数据更新频率：daily（每日）

# 数据缓存
USE_CACHE = True           # 是否使用缓存
CACHE_EXPIRE_DAYS = 1      # 缓存过期天数

# 数据验证
DATA_VALIDATION = {
    'min_records': 100,     # 最少数据条数
    'max_missing_pct': 0.05,  # 最大缺失比例（5%）
    'check_duplicates': True,  # 检查重复数据
    'check_outliers': True     # 检查异常值
}

# ==================== 日志配置 ====================
# 日志级别
LOG_LEVEL = 'INFO'  # DEBUG, INFO, WARNING, ERROR, CRITICAL

# 日志格式
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
LOG_DATE_FORMAT = '%Y-%m-%d %H:%M:%S'

# 日志文件
LOG_FILE = os.path.join(LOGS_DIR, f'trading_{datetime.now().strftime("%Y%m%d")}.log')

# 日志轮转（建议实现）
LOG_MAX_BYTES = 10 * 1024 * 1024  # 10MB
LOG_BACKUP_COUNT = 5  # 保留5个备份

# ==================== Web界面配置 ====================
# Streamlit配置
WEB_PORT = 8501
WEB_HOST = 'localhost'
WEB_TITLE = '量化交易系统监控面板'

# 图表配置
CHART_STYLE = 'seaborn'  # matplotlib样式
CHART_DPI = 100          # 图表分辨率

# 中文字体配置
FONT_CONFIG = {
    'family': 'SimHei',  # Windows: SimHei, Mac: PingFang SC, Linux: WenQuanYi Micro Hei
    'size': 10
}

# ==================== 其他配置 ====================
# 调试模式
DEBUG_MODE = False  # 调试模式（打印更多信息）

# 性能监控
ENABLE_PROFILING = False  # 是否启用性能分析

# 数据库配置（可选，用于存储历史数据）
DATABASE = {
    'enabled': False,
    'type': 'sqlite',  # sqlite, mysql, postgresql
    'path': os.path.join(DATA_DIR, 'trading.db')
}

# ==================== 配置验证 ====================
def validate_config():
    """
    验证配置参数的合法性

    返回:
        bool: 配置是否有效

    抛出:
        ValueError: 配置参数不合法
    """
    errors = []

    # 验证均线参数
    if SHORT_MA_PERIOD >= LONG_MA_PERIOD:
        errors.append("短期均线周期必须小于长期均线周期")

    if SHORT_MA_PERIOD < 3 or SHORT_MA_PERIOD > 60:
        errors.append("短期均线周期应在3-60之间")

    if LONG_MA_PERIOD < 10 or LONG_MA_PERIOD > 120:
        errors.append("长期均线周期应在10-120之间")

    # 验证止损止盈参数
    if STOP_LOSS_PCT <= 0 or STOP_LOSS_PCT > 0.20:
        errors.append("止损比例应在0-20%之间")

    if TAKE_PROFIT_PCT <= 0 or TAKE_PROFIT_PCT > 0.50:
        errors.append("止盈比例应在0-50%之间")

    if STOP_LOSS_PCT >= TAKE_PROFIT_PCT:
        errors.append("止损比例应小于止盈比例")

    # 验证仓位参数
    if MAX_SINGLE_POSITION <= 0 or MAX_SINGLE_POSITION > 1:
        errors.append("单次开仓比例应在0-100%之间")

    if MAX_TOTAL_POSITION <= 0 or MAX_TOTAL_POSITION > 1:
        errors.append("总仓位上限应在0-100%之间")

    if MAX_SINGLE_POSITION > MAX_TOTAL_POSITION:
        errors.append("单次开仓比例不能大于总仓位上限")

    # 验证日期参数
    try:
        start = datetime.strptime(BACKTEST_START_DATE, '%Y-%m-%d')
        end = datetime.strptime(BACKTEST_END_DATE, '%Y-%m-%d')
        if start >= end:
            errors.append("回测开始日期必须早于结束日期")
    except ValueError:
        errors.append("日期格式错误，应为YYYY-MM-DD")

    if errors:
        raise ValueError("配置参数验证失败：\n" + "\n".join(errors))

    return True

# 启动时验证配置
if __name__ == '__main__':
    try:
        validate_config()
        print("✓ 配置参数验证通过")
        print(f"交易标的: {SYMBOL_NAME} ({SYMBOL})")
        print(f"初始资金: {INITIAL_CASH:,.0f}元")
        print(f"回测周期: {BACKTEST_START_DATE} 至 {BACKTEST_END_DATE}")
        print(f"策略参数: MA({SHORT_MA_PERIOD},{LONG_MA_PERIOD}), 止损{STOP_LOSS_PCT*100}%, 止盈{TAKE_PROFIT_PCT*100}%")
    except ValueError as e:
        print(f"✗ {e}")
