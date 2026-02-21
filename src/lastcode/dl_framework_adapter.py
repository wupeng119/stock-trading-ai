"""
深度学习框架适配器
自动检测并使用可用的深度学习框架（TensorFlow或PyTorch）
防止TensorFlow未安装的错误提示
"""

import logging
import warnings

logger = logging.getLogger(__name__)

# 检测可用的深度学习框架
TENSORFLOW_AVAILABLE = False
PYTORCH_AVAILABLE = False
PREFERRED_FRAMEWORK = None

# 尝试导入TensorFlow
try:
    import tensorflow as tf
    TENSORFLOW_AVAILABLE = True
    logger.info(f"✓ TensorFlow 可用: {tf.__version__}")
except ImportError:
    logger.info("✗ TensorFlow 未安装")

# 尝试导入PyTorch
try:
    import torch
    PYTORCH_AVAILABLE = True
    logger.info(f"✓ PyTorch 可用: {torch.__version__}")
except ImportError:
    logger.info("✗ PyTorch 未安装")

# 确定首选框架
if TENSORFLOW_AVAILABLE:
    PREFERRED_FRAMEWORK = 'tensorflow'
elif PYTORCH_AVAILABLE:
    PREFERRED_FRAMEWORK = 'pytorch'
else:
    warnings.warn("警告: 未检测到任何深度学习框架 (TensorFlow/PyTorch)")
    PREFERRED_FRAMEWORK = None

logger.info(f"首选深度学习框架: {PREFERRED_FRAMEWORK}")


def get_framework_info():
    """获取框架信息"""
    return {
        'tensorflow_available': TENSORFLOW_AVAILABLE,
        'pytorch_available': PYTORCH_AVAILABLE,
        'preferred_framework': PREFERRED_FRAMEWORK
    }


def require_framework(framework_name=None):
    """
    检查所需框架是否可用

    参数:
        framework_name: 'tensorflow', 'pytorch' 或 None (自动选择)

    返回:
        框架名称

    抛出:
        ImportError: 如果所需框架不可用
    """
    if framework_name is None:
        if PREFERRED_FRAMEWORK is None:
            raise ImportError(
                "未检测到深度学习框架。请安装 TensorFlow 或 PyTorch:\n"
                "  pip install tensorflow  # 推荐 Python 3.9-3.12\n"
                "  pip install torch       # 支持 Python 3.8+\n"
            )
        return PREFERRED_FRAMEWORK

    if framework_name == 'tensorflow' and not TENSORFLOW_AVAILABLE:
        raise ImportError(
            "TensorFlow 未安装。请安装:\n"
            "  pip install tensorflow\n"
            "注意: TensorFlow 需要 Python 3.9-3.12\n"
            "当前 Python 版本可能不兼容，建议使用 PyTorch 替代"
        )

    if framework_name == 'pytorch' and not PYTORCH_AVAILABLE:
        raise ImportError(
            "PyTorch 未安装。请安装:\n"
            "  pip install torch\n"
        )

    return framework_name


def get_device(framework=None):
    """获取计算设备 (CPU/GPU)"""
    framework = framework or PREFERRED_FRAMEWORK

    if framework == 'tensorflow' and TENSORFLOW_AVAILABLE:
        import tensorflow as tf
        gpus = tf.config.list_physical_devices('GPU')
        return 'GPU' if gpus else 'CPU'

    elif framework == 'pytorch' and PYTORCH_AVAILABLE:
        import torch
        return 'cuda' if torch.cuda.is_available() else 'cpu'

    return 'CPU'


class FrameworkAdapter:
    """深度学习框架适配器基类"""

    def __init__(self, framework=None):
        self.framework = require_framework(framework)
        self.device = get_device(self.framework)
        logger.info(f"使用框架: {self.framework}, 设备: {self.device}")

    def create_model(self, model_type, **kwargs):
        """创建模型（子类实现）"""
        raise NotImplementedError

    def train_model(self, model, X_train, y_train, **kwargs):
        """训练模型（子类实现）"""
        raise NotImplementedError

    def predict(self, model, X):
        """预测（子类实现）"""
        raise NotImplementedError


# 使用示例
if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)

    print("=" * 60)
    print("深度学习框架检测")
    print("=" * 60)

    info = get_framework_info()
    print(f"\nTensorFlow 可用: {info['tensorflow_available']}")
    print(f"PyTorch 可用: {info['pytorch_available']}")
    print(f"首选框架: {info['preferred_framework']}")
    print(f"计算设备: {get_device()}")

    print("\n" + "=" * 60)
    print("建议:")
    print("=" * 60)

    if not TENSORFLOW_AVAILABLE and not PYTORCH_AVAILABLE:
        print("\n[!] 未检测到深度学习框架")
        print("\n请安装以下之一:")
        print("  1. PyTorch (推荐, 支持 Python 3.8+)")
        print("     pip install torch")
        print("\n  2. TensorFlow (需要 Python 3.9-3.12)")
        print("     pip install tensorflow")

    elif not TENSORFLOW_AVAILABLE:
        print("\n[OK] PyTorch 已安装，可以正常使用")
        print("[X] TensorFlow 未安装")
        print("\n如需使用 TensorFlow 模型，请:")
        print("  1. 检查 Python 版本 (需要 3.9-3.12)")
        print("  2. 安装 TensorFlow: pip install tensorflow")
        print("  3. 或继续使用 PyTorch (已自动适配)")

    elif not PYTORCH_AVAILABLE:
        print("\n[OK] TensorFlow 已安装，可以正常使用")
        print("[X] PyTorch 未安装")
        print("\n如需使用 PyTorch 模型，请:")
        print("  pip install torch")

    else:
        print("\n[OK] 两个框架都已安装，功能完整")
