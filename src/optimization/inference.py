"""
模型推理性能优化模块
提供模型转换、批量推理、缓存等优化功能
"""

import os
import time
import numpy as np
import logging
from pathlib import Path
from typing import Dict, List, Optional, Union
from functools import lru_cache
import hashlib
import pickle
from datetime import datetime, timedelta
import threading

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PredictionCache:
    """预测结果缓存"""

    def __init__(self, max_size: int = 10000, ttl_seconds: int = 300):
        self.max_size = max_size
        self.ttl_seconds = ttl_seconds
        self.cache = {}
        self._lock = threading.Lock()

    def _make_key(self, features: np.ndarray) -> str:
        """生成缓存键"""
        return hashlib.md5(features.tobytes()).hexdigest()

    def get(self, features: np.ndarray) -> Optional[np.ndarray]:
        """获取缓存的预测结果"""
        key = self._make_key(features)
        with self._lock:
            if key in self.cache:
                entry = self.cache[key]
                if time.time() - entry['timestamp'] < self.ttl_seconds:
                    return entry['prediction']
                else:
                    del self.cache[key]
        return None

    def set(self, features: np.ndarray, prediction: np.ndarray):
        """缓存预测结果"""
        key = self._make_key(features)
        with self._lock:
            # 清理过期缓存
            if len(self.cache) >= self.max_size:
                self._cleanup()

            self.cache[key] = {
                'prediction': prediction,
                'timestamp': time.time()
            }

    def _cleanup(self):
        """清理过期缓存"""
        now = time.time()
        expired_keys = [
            k for k, v in self.cache.items()
            if now - v['timestamp'] > self.ttl_seconds
        ]
        for k in expired_keys:
            del self.cache[k]

        # 如果还是太多，删除最旧的
        if len(self.cache) >= self.max_size:
            sorted_keys = sorted(
                self.cache.keys(),
                key=lambda k: self.cache[k]['timestamp']
            )
            for k in sorted_keys[:len(self.cache) - self.max_size + 100]:
                del self.cache[k]

    def clear(self):
        """清空缓存"""
        with self._lock:
            self.cache.clear()

    def stats(self) -> Dict:
        """获取缓存统计"""
        with self._lock:
            return {
                'size': len(self.cache),
                'max_size': self.max_size,
                'ttl_seconds': self.ttl_seconds
            }


class BatchPredictor:
    """批量预测器"""

    def __init__(self, model, batch_size: int = 64):
        self.model = model
        self.batch_size = batch_size
        self.cache = PredictionCache()

    def predict(self, features: np.ndarray, use_cache: bool = True) -> np.ndarray:
        """单个预测"""
        if use_cache:
            cached = self.cache.get(features)
            if cached is not None:
                return cached

        prediction = self.model.predict(features.reshape(1, -1), verbose=0)

        if use_cache:
            self.cache.set(features, prediction)

        return prediction

    def predict_batch(self, features_list: List[np.ndarray], use_cache: bool = True) -> List[np.ndarray]:
        """批量预测"""
        results = []
        to_predict = []
        to_predict_indices = []

        # 检查缓存
        for i, features in enumerate(features_list):
            if use_cache:
                cached = self.cache.get(features)
                if cached is not None:
                    results.append((i, cached))
                    continue

            to_predict.append(features)
            to_predict_indices.append(i)

        # 批量预测未缓存的
        if to_predict:
            batch_features = np.array(to_predict)

            # 分批处理
            all_predictions = []
            for i in range(0, len(batch_features), self.batch_size):
                batch = batch_features[i:i + self.batch_size]
                predictions = self.model.predict(batch, verbose=0)
                all_predictions.extend(predictions)

            # 缓存结果
            for i, (idx, features) in enumerate(zip(to_predict_indices, to_predict)):
                prediction = all_predictions[i]
                if use_cache:
                    self.cache.set(features, prediction)
                results.append((idx, prediction))

        # 按原始顺序排序
        results.sort(key=lambda x: x[0])
        return [r[1] for r in results]


class OptimizedPredictor:
    """优化的预测器"""

    def __init__(self, model_path: str, use_onnx: bool = False):
        self.model_path = Path(model_path)
        self.use_onnx = use_onnx
        self.model = None
        self.onnx_session = None
        self.batch_predictor = None
        self.scaler = None

        self._load_model()

    def _load_model(self):
        """加载模型"""
        logger.info(f"Loading model from {self.model_path}")

        if self.use_onnx and self.model_path.with_suffix('.onnx').exists():
            self._load_onnx_model()
        else:
            self._load_keras_model()

        # 加载scaler
        scaler_path = self.model_path.parent / 'scaler.pkl'
        if scaler_path.exists():
            with open(scaler_path, 'rb') as f:
                self.scaler = pickle.load(f)
            logger.info("Scaler loaded")

    def _load_keras_model(self):
        """加载Keras模型"""
        from tensorflow import keras
        self.model = keras.models.load_model(str(self.model_path))
        self.batch_predictor = BatchPredictor(self.model)
        logger.info("Keras model loaded")

    def _load_onnx_model(self):
        """加载ONNX模型"""
        try:
            import onnxruntime as ort
            onnx_path = self.model_path.with_suffix('.onnx')
            self.onnx_session = ort.InferenceSession(str(onnx_path))
            logger.info("ONNX model loaded")
        except ImportError:
            logger.warning("onnxruntime not installed, falling back to Keras")
            self._load_keras_model()

    def convert_to_onnx(self, output_path: str = None):
        """将Keras模型转换为ONNX格式"""
        if self.model is None:
            logger.error("No Keras model loaded")
            return False

        try:
            import tf2onnx
            import tensorflow as tf

            output_path = output_path or str(self.model_path.with_suffix('.onnx'))

            # 获取模型输入形状
            input_shape = self.model.input_shape
            spec = (tf.TensorSpec(input_shape, tf.float32, name="input"),)

            # 转换
            model_proto, _ = tf2onnx.convert.from_keras(self.model, input_signature=spec)

            # 保存
            with open(output_path, 'wb') as f:
                f.write(model_proto.SerializeToString())

            logger.info(f"Model converted to ONNX: {output_path}")
            return True

        except ImportError:
            logger.error("tf2onnx not installed. Run: pip install tf2onnx")
            return False
        except Exception as e:
            logger.error(f"ONNX conversion failed: {e}")
            return False

    def predict(self, features: np.ndarray, use_cache: bool = True) -> np.ndarray:
        """预测"""
        # 预处理
        if self.scaler:
            features = self.scaler.transform(features.reshape(1, -1))
        features = np.nan_to_num(features, nan=0, posinf=0, neginf=0)

        # ONNX推理
        if self.onnx_session:
            input_name = self.onnx_session.get_inputs()[0].name
            result = self.onnx_session.run(None, {input_name: features.astype(np.float32)})
            return result[0]

        # Keras推理
        if self.batch_predictor:
            return self.batch_predictor.predict(features.flatten(), use_cache)

        return self.model.predict(features, verbose=0)

    def predict_batch(self, features_list: List[np.ndarray], use_cache: bool = True) -> List[np.ndarray]:
        """批量预测"""
        # 预处理
        processed = []
        for features in features_list:
            if self.scaler:
                features = self.scaler.transform(features.reshape(1, -1)).flatten()
            features = np.nan_to_num(features, nan=0, posinf=0, neginf=0)
            processed.append(features)

        # ONNX批量推理
        if self.onnx_session:
            batch = np.array(processed, dtype=np.float32)
            input_name = self.onnx_session.get_inputs()[0].name
            result = self.onnx_session.run(None, {input_name: batch})
            return list(result[0])

        # Keras批量推理
        if self.batch_predictor:
            return self.batch_predictor.predict_batch(processed, use_cache)

        batch = np.array(processed)
        return list(self.model.predict(batch, verbose=0))

    def benchmark(self, num_samples: int = 1000, feature_dim: int = 10) -> Dict:
        """性能基准测试"""
        logger.info(f"Running benchmark with {num_samples} samples...")

        # 生成测试数据
        test_data = [np.random.randn(feature_dim) for _ in range(num_samples)]

        # 单个预测测试
        start = time.time()
        for features in test_data[:100]:
            self.predict(features, use_cache=False)
        single_time = (time.time() - start) / 100

        # 批量预测测试
        start = time.time()
        self.predict_batch(test_data, use_cache=False)
        batch_time = (time.time() - start) / num_samples

        # 缓存测试
        start = time.time()
        for features in test_data[:100]:
            self.predict(features, use_cache=True)
        # 第二次应该命中缓存
        for features in test_data[:100]:
            self.predict(features, use_cache=True)
        cache_time = (time.time() - start) / 200

        results = {
            'single_prediction_ms': single_time * 1000,
            'batch_prediction_ms': batch_time * 1000,
            'cached_prediction_ms': cache_time * 1000,
            'speedup_batch': single_time / batch_time if batch_time > 0 else 0,
            'speedup_cache': single_time / cache_time if cache_time > 0 else 0,
            'samples_tested': num_samples
        }

        logger.info(f"Benchmark results:")
        logger.info(f"  Single prediction: {results['single_prediction_ms']:.2f} ms")
        logger.info(f"  Batch prediction: {results['batch_prediction_ms']:.2f} ms")
        logger.info(f"  Cached prediction: {results['cached_prediction_ms']:.2f} ms")
        logger.info(f"  Batch speedup: {results['speedup_batch']:.1f}x")
        logger.info(f"  Cache speedup: {results['speedup_cache']:.1f}x")

        return results

    def get_cache_stats(self) -> Dict:
        """获取缓存统计"""
        if self.batch_predictor:
            return self.batch_predictor.cache.stats()
        return {}

    def clear_cache(self):
        """清空缓存"""
        if self.batch_predictor:
            self.batch_predictor.cache.clear()


def optimize_model(model_path: str) -> OptimizedPredictor:
    """创建优化的预测器"""
    return OptimizedPredictor(model_path)


if __name__ == '__main__':
    # 测试
    predictor = OptimizedPredictor('data/dl_models/dnn_model.h5')
    results = predictor.benchmark(num_samples=500, feature_dim=10)
    print(f"\nBenchmark completed!")
    print(f"Cache stats: {predictor.get_cache_stats()}")
