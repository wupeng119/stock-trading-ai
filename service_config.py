"""
综合交易服务配置文件
"""

# Server酱微信推送配置
# 获取SendKey: https://sct.ftqq.com/
SERVERCHAN_SENDKEY = ""  # 留空则不推送微信

# 推送时间配置
PUSH_TIME = "14:30"  # 下午2:30推送

# 数据更新配置
DATA_UPDATE_INTERVAL = 300  # 每5分钟更新一次行情数据（秒）

# 模型训练配置
ML_TRAINING_ENABLED = True  # 是否启用机器学习训练
ML_TRAINING_INTERVAL = 86400  # 每24小时训练一次（秒）

# 股票池配置
STOCK_POOL = "hs300"  # 股票池: hs300, sz50, zz500

# 推荐股票数量
RECOMMENDATION_COUNT = 5  # 每次推荐5只股票

# 日志配置
LOG_LEVEL = "INFO"  # DEBUG, INFO, WARNING, ERROR
