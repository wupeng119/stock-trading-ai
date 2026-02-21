# 训练模型
python main.py --mode train --config configs/config.yaml

# 使用GPU加速训练
CUDA_VISIBLE_DEVICES=0 python main.py --mode train