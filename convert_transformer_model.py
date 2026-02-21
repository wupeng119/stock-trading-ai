"""
将 Transformer 模型转换为新格式
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import logging
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 导入深度学习模型
from deep_learning_models import DeepLearningModels

def main():
    """主函数"""
    logger.info("=" * 80)
    logger.info("重建 Transformer 模型")
    logger.info("=" * 80)

    # 初始化深度学习模型（使用训练时的参数）
    dl_models = DeepLearningModels(
        sequence_length=1,
        n_features=15
    )

    # 构建新的 Transformer 模型
    logger.info("构建新的 Transformer 模型...")
    transformer_model = dl_models.build_transformer_model(
        num_heads=4,
        ff_dim=128,
        num_blocks=2,
        dropout=0.1
    )

    # 尝试加载旧模型的权重
    old_model_path = Path('data/dl_models/transformer_model.h5')
    if old_model_path.exists():
        try:
            logger.info("尝试加载旧模型权重...")
            import tensorflow as tf
            old_model = tf.keras.models.load_model(old_model_path, compile=False)

            # 复制权重
            for new_layer, old_layer in zip(transformer_model.layers, old_model.layers):
                try:
                    new_layer.set_weights(old_layer.get_weights())
                    logger.info(f"  ✓ 复制层权重: {new_layer.name}")
                except:
                    logger.warning(f"  ✗ 无法复制层权重: {new_layer.name}")

            logger.info("权重加载完成")
        except Exception as e:
            logger.warning(f"无法加载旧模型权重: {e}")
            logger.info("将使用新初始化的模型")

    # 保存为新格式
    logger.info("=" * 80)
    logger.info("保存模型为新格式")
    logger.info("=" * 80)

    new_model_path = Path('data/dl_models/transformer_model.keras')
    transformer_model.save(new_model_path)
    logger.info(f"✓ 模型已保存: {new_model_path}")

    logger.info("=" * 80)
    logger.info("转换完成！")
    logger.info("=" * 80)


if __name__ == '__main__':
    main()
