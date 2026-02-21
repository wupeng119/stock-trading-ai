"""
量化交易系统 - 全局配置文件
严格按照PDF要求设置所有参数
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
# 主要交易标的：沪深300ETF（向后兼容）
SYMBOL = '510300'  # 沪深300ETF代码
SYMBOL_NAME = '沪深300ETF'
MARKET = 'SH'  # 上海证券交易所

# 多标的配置
SYMBOLS = {
    '510300': {
        'name': '沪深300ETF',
        'market': 'SH',
        'max_position': 0.30,  # 单标的最大仓位30%
        'strategy': 'ma_cross',
        'short_ma': 10,  # 优化后参数
        'long_ma': 15,   # 优化后参数
    },
    '510050': {
        'name': '上证50ETF',
        'market': 'SH',
        'max_position': 0.25,
        'strategy': 'ma_cross',
        'short_ma': 10,  # 优化后参数
        'long_ma': 15,   # 优化后参数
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
INITIAL_CASH = 100000  # 10万元

# 交易费用
COMMISSION_RATE = 0.0001  # 手续费：万1双向（0.01%）
SLIPPAGE_RATE = 0.001     # 滑点：0.1%

# 交易单位
LOT_SIZE = 100  # 每手100份

# 回测时间范围
BACKTEST_START_DATE = '2019-01-01'  # 回测开始日期
BACKTEST_END_DATE = '2024-12-31'    # 回测结束日期

# ==================== 策略参数配置 ====================
# 均线参数（已优化 - 2026-02-16 使用本地6个月数据）
SHORT_MA_PERIOD = 15  # 短期均线周期（15日）- 优化后
LONG_MA_PERIOD = 20   # 长期均线周期（20日）- 优化后

# 成交量参数
VOLUME_MA_PERIOD = 5      # 成交量均线周期（5日）
VOLUME_THRESHOLD = 1.5    # 成交量阈值（1.5倍）- 优化后

# 止损止盈参数（已优化 - 2026-02-16 使用本地6个月数据）
STOP_LOSS_PCT = 0.05   # 止损比例：5% - 优化后
TAKE_PROFIT_PCT = 0.05 # 止盈比例：5% - 优化后（快进快出）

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
MAX_SINGLE_POSITION = 0.05  # 单次最大开仓比例：5%
MAX_TOTAL_POSITION = 0.70   # 总仓位上限：70%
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
# 监控频率
MONITOR_INTERVAL = 600  # 实盘监控间隔（秒），默认10分钟

# 交易时间（A股交易时间）
TRADING_HOURS = {
    'morning_start': '09:30',
    'morning_end': '11:30',
    'afternoon_start': '13:00',
    'afternoon_end': '15:00'
}

# API配置（从环境变量读取）
BROKER_API = {
    'type': get_config('BROKER_TYPE', 'ths'),  # 券商类型：ths(同花顺), tdx(通达信), xq(雪球), ht(华泰), qmt
    'config_file': get_config('BROKER_CONFIG_FILE', 'ths.json'),  # 券商配置文件
    'host': get_config('BROKER_HOST', 'localhost'),
    'port': get_config_int('BROKER_PORT', 7709),
    'account': get_config('BROKER_ACCOUNT', ''),  # 从环境变量读取
    'password': get_config('BROKER_PASSWORD', '')  # 从环境变量读取
}

# QMT/XtQuant配置
QMT_CONFIG = {
    'enabled': get_config_bool('QMT_ENABLED', False),
    'path': get_config('QMT_PATH', r'C:\国金证券QMT交易端\userdata_mini'),  # MiniQMT路径
    'account_id': get_config('QMT_ACCOUNT', ''),  # QMT资金账号
    'account_type': get_config('QMT_ACCOUNT_TYPE', 'STOCK'),  # STOCK或CREDIT
}

# ==================== 实盘风控配置 ====================
LIVE_RISK_CONTROL = {
    # 频率限制
    'order_per_second': 2,          # 每秒最多下单次数
    'order_per_minute': 20,         # 每分钟最多下单次数
    'order_per_day': 500,           # 每日最多下单次数
    'cancel_per_minute': 10,        # 每分钟最多撤单次数
    'symbol_per_minute': 5,         # 单标的每分钟最多下单次数

    # 资金校验
    'reserve_ratio': 0.05,          # 预留资金比例（5%）
    'max_single_order_ratio': 0.30, # 单笔订单最大占比（30%）
    'max_position_ratio': 0.80,     # 最大持仓比例（80%）
    'min_reserve_amount': 1000,     # 最小预留金额（元）

    # 订单管理
    'order_poll_interval': 3.0,     # 订单状态轮询间隔（秒）
    'order_timeout': 300,           # 订单超时时间（秒）
    'auto_cancel_timeout': True,    # 是否自动撤销超时订单
}

# ==================== 断线重连配置 ====================
RECONNECT_CONFIG = {
    'enabled': True,                # 是否启用断线重连
    'max_attempts': 5,              # 最大重连次数
    'interval': 5,                  # 重连间隔（秒）
    'backoff_multiplier': 1.5,      # 重连间隔递增倍数
}

# ==================== 通知系统配置 ====================
# 通知系统总开关
ENABLE_NOTIFICATIONS = True

# 启用的通知渠道（只用微信）
NOTIFICATION_CHANNELS = ['wechat']  # 只启用微信通知

# 微信通知配置（Server酱）
# 获取SendKey: https://sct.ftqq.com/
# 请在 .env 文件中配置 WECHAT_SENDKEY
WECHAT_SENDKEY = get_config('WECHAT_SENDKEY', '')  # 从环境变量读取

# 邮件通知配置（从环境变量读取）
EMAIL_SMTP_SERVER = get_config('EMAIL_SMTP_SERVER', 'smtp.qq.com')
EMAIL_SMTP_PORT = get_config_int('EMAIL_SMTP_PORT', 465)
EMAIL_SENDER = get_config('EMAIL_SENDER', '')
EMAIL_PASSWORD = get_config('EMAIL_PASSWORD', '')  # 从环境变量读取
EMAIL_RECEIVER = get_config('EMAIL_RECEIVER', '')

# 通知级别配置
NOTIFY_ON_TRADE = True           # 交易时通知 ✓
NOTIFY_ON_RISK_WARNING = True    # 风险预警通知 ✓
NOTIFY_ON_RISK_CRITICAL = True   # 严重风险通知 ✓
DAILY_REPORT = True              # 每日选股报告 ✓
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
DATA_SOURCE = 'akshare'  # 数据源：akshare, tushare

# Tushare配置（如果使用tushare数据源）
# 获取token: https://tushare.pro/register

# 方式1: 直接在这里设置您的token（不推荐，建议使用环境变量）
TUSHARE_TOKEN_DIRECT = ''  # 在这里填入您的Tushare token（或在.env文件中设置TUSHARE_TOKEN）

# 方式2: 从环境变量读取（推荐）
TUSHARE_TOKEN = get_config('TUSHARE_TOKEN', '') or TUSHARE_TOKEN_DIRECT  # 优先使用环境变量

# 数据更新频率
DATA_UPDATE_INTERVAL = 'daily'  # 数据更新频率：daily（每日）

# 数据缓存
USE_CACHE = True           # 是否使用缓存
CACHE_EXPIRE_DAYS = 1      # 缓存过期天数

# 数据验证
DATA_VALIDATION = {
    'check_missing': True,      # 检查缺失值
    'check_outliers': True,     # 检查异常值
    'outlier_std': 5            # 异常值标准差倍数
}

# ==================== 日志配置 ====================
# 日志级别
LOG_LEVEL = 'INFO'  # DEBUG, INFO, WARNING, ERROR, CRITICAL

# 日志格式
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
LOG_DATE_FORMAT = '%Y-%m-%d %H:%M:%S'

# 日志文件
LOG_FILE = os.path.join(LOGS_DIR, f'trading_{datetime.now().strftime("%Y%m%d")}.log')

# ==================== 可视化配置 ====================
# 图表样式
CHART_STYLE = 'seaborn'  # matplotlib样式
FIGURE_SIZE = (12, 6)    # 图表尺寸
DPI = 100                # 图表分辨率

# 中文字体配置（解决中文显示问题）
FONT_CONFIG = {
    'family': 'SimHei',      # 黑体
    'size': 10,
    'weight': 'normal'
}

# ==================== 报告配置 ====================
# 报告生成
GENERATE_EXCEL = True   # 是否生成Excel报告
GENERATE_CHARTS = True  # 是否生成图表

# 报告内容
REPORT_METRICS = [
    'total_return',      # 总收益率
    'annual_return',     # 年化收益率
    'max_drawdown',      # 最大回撤
    'sharpe_ratio',      # 夏普比率
    'win_rate',          # 胜率
    'profit_loss_ratio', # 盈亏比
    'total_trades',      # 总交易次数
    'avg_trades_per_month'  # 月均交易次数
]

# ==================== 其他配置 ====================
# 随机种子（保证结果可复现）
RANDOM_SEED = 42

# 多进程配置
USE_MULTIPROCESSING = True  # 是否使用多进程
N_JOBS = -1                 # 进程数（-1表示使用所有CPU核心）

# 调试模式
DEBUG_MODE = False  # 调试模式（打印更多信息）

# ==================== 配置验证函数 ====================
def validate_config():
    """
    验证配置参数的合理性
    """
    errors = []

    # 验证资金参数
    if INITIAL_CASH <= 0:
        errors.append("初始资金必须大于0")

    # 验证费用参数
    if COMMISSION_RATE < 0 or COMMISSION_RATE > 0.01:
        errors.append("手续费率应在0-1%之间")

    if SLIPPAGE_RATE < 0 or SLIPPAGE_RATE > 0.05:
        errors.append("滑点率应在0-5%之间")

    # 验证策略参数
    if SHORT_MA_PERIOD >= LONG_MA_PERIOD:
        errors.append("短期均线周期必须小于长期均线周期")

    if STOP_LOSS_PCT <= 0 or STOP_LOSS_PCT >= 1:
        errors.append("止损比例应在0-100%之间")

    if TAKE_PROFIT_PCT <= 0 or TAKE_PROFIT_PCT >= 1:
        errors.append("止盈比例应在0-100%之间")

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
