# 1. 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# 2. 安装依赖
pip install -r requirements.txt

# 3. 配置Tushare Token
export TUSHARE_TOKEN="你的token"  # Linux/Mac
set TUSHARE_TOKEN="你的token"     # Windows