# 启动实时预测服务
python main.py --mode service

# 后台运行
nohup python main.py --mode service > service.log 2>&1 &