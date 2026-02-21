"""
生产环境API服务器
整合安全认证、监控告警、推理优化
"""

import os
import sys
import time
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
from contextlib import asynccontextmanager

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import numpy as np

# 导入自定义模块
from src.security import JWTAuth, RateLimiter, APIKeyManager, SecurityConfig
from src.monitoring import get_monitoring_service, MonitoringService
from src.optimization import OptimizedPredictor, PredictionCache

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ==================== 配置 ====================
class ProductionConfig:
    """生产环境配置"""
    APP_NAME = "量化交易预测系统"
    VERSION = "1.0.0"
    DEBUG = False

    # 模型路径
    MODEL_PATH = "data/dl_models/dnn_model.h5"

    # 安全配置
    JWT_SECRET = os.getenv("JWT_SECRET", "your-production-secret-key")
    JWT_EXPIRE_HOURS = 24

    # 限流配置
    RATE_LIMIT_REQUESTS = 100
    RATE_LIMIT_WINDOW = 60

    # 缓存配置
    CACHE_MAX_SIZE = 10000
    CACHE_TTL = 300


config = ProductionConfig()


# ==================== 请求/响应模型 ====================
class PredictRequest(BaseModel):
    stock_code: str
    features: List[float]


class PredictResponse(BaseModel):
    stock_code: str
    prediction: float
    confidence: float
    signal: str
    timestamp: str


class BatchPredictRequest(BaseModel):
    predictions: List[PredictRequest]


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


# ==================== 全局组件 ====================
jwt_auth: JWTAuth = None
rate_limiter: RateLimiter = None
api_key_manager: APIKeyManager = None
monitoring: MonitoringService = None
predictor = None


class MockPredictor:
    """模拟预测器（用于测试）"""
    def __init__(self):
        self.cache = {}

    def predict(self, features: np.ndarray, use_cache: bool = True) -> np.ndarray:
        # 基于特征生成模拟预测
        np.random.seed(int(abs(features.sum() * 1000)) % 2**31)
        pred = np.random.random()
        return np.array([[pred]])

    def predict_batch(self, features_list: List[np.ndarray], use_cache: bool = True) -> List[np.ndarray]:
        return [self.predict(f) for f in features_list]

    def get_cache_stats(self) -> Dict:
        return {'size': 0, 'max_size': 0, 'ttl_seconds': 0}

    def clear_cache(self):
        pass


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    logger.info("正在启动生产服务...")

    # 初始化安全组件
    app.state.jwt_auth = JWTAuth(secret_key=config.JWT_SECRET)
    app.state.rate_limiter = RateLimiter(max_requests=config.RATE_LIMIT_REQUESTS, window=config.RATE_LIMIT_WINDOW)
    app.state.api_key_manager = APIKeyManager()

    # 初始化监控
    app.state.monitoring = get_monitoring_service()
    app.state.monitoring.start()

    # 初始化预测器 - 使用绝对路径
    base_dir = Path(__file__).parent.parent.parent
    model_path = base_dir / config.MODEL_PATH
    if model_path.exists():
        try:
            app.state.predictor = OptimizedPredictor(str(model_path))
            logger.info("模型加载成功")
        except (ImportError, ModuleNotFoundError) as e:
            logger.warning(f"TensorFlow未安装，使用模拟预测器: {e}")
            app.state.predictor = MockPredictor()
        except Exception as e:
            logger.warning(f"模型加载失败: {e}")
            app.state.predictor = MockPredictor()
    else:
        logger.warning(f"模型文件不存在: {model_path}，使用模拟预测器")
        app.state.predictor = MockPredictor()

    logger.info("生产服务启动完成")
    yield

    # 清理
    logger.info("正在关闭服务...")
    if hasattr(app.state, 'monitoring') and app.state.monitoring:
        app.state.monitoring.stop()
    logger.info("服务已关闭")


# ==================== FastAPI应用 ====================
app = FastAPI(
    title=config.APP_NAME,
    version=config.VERSION,
    lifespan=lifespan
)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================== 中间件 ====================
@app.middleware("http")
async def request_middleware(request: Request, call_next):
    """请求中间件：限流、监控"""
    start_time = time.time()
    client_ip = request.client.host

    # 限流检查
    rate_limiter = getattr(request.app.state, 'rate_limiter', None)
    if rate_limiter and not rate_limiter.is_allowed(client_ip):
        return JSONResponse(
            status_code=429,
            content={"detail": "请求过于频繁，请稍后再试"}
        )

    # 处理请求
    response = await call_next(request)

    # 记录指标
    duration_ms = (time.time() - start_time) * 1000
    monitoring = getattr(request.app.state, 'monitoring', None)
    if monitoring:
        monitoring.record_request(
            endpoint=request.url.path,
            duration_ms=duration_ms,
            status_code=response.status_code
        )

    return response


# ==================== 依赖注入 ====================
async def verify_token(request: Request) -> Dict:
    """验证JWT Token"""
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="未提供认证令牌")

    token = auth_header.split(" ")[1]
    jwt_auth = getattr(request.app.state, 'jwt_auth', None)
    if not jwt_auth:
        raise HTTPException(status_code=500, detail="认证服务未初始化")

    payload = jwt_auth.verify_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="无效的认证令牌")

    return payload


async def verify_api_key(request: Request) -> Dict:
    """验证API Key"""
    api_key = request.headers.get("X-API-Key")
    if not api_key:
        raise HTTPException(status_code=401, detail="未提供API Key")

    api_key_manager = getattr(request.app.state, 'api_key_manager', None)
    if not api_key_manager:
        raise HTTPException(status_code=500, detail="API Key服务未初始化")

    key_info = api_key_manager.verify_key(api_key)
    if not key_info:
        raise HTTPException(status_code=401, detail="无效的API Key")

    return key_info


# PLACEHOLDER_ENDPOINTS


# ==================== API端点 ====================
@app.get("/")
async def root():
    """根路径"""
    return {
        "name": config.APP_NAME,
        "version": config.VERSION,
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "model_loaded": predictor is not None,
        "timestamp": datetime.now().isoformat()
    }


@app.post("/auth/login", response_model=TokenResponse)
async def login(request: LoginRequest, req: Request):
    """用户登录"""
    # 简单验证（生产环境应使用数据库）
    valid_users = {
        "admin": "admin123",
        "trader": "trader123"
    }

    if request.username not in valid_users:
        raise HTTPException(status_code=401, detail="用户不存在")

    if valid_users[request.username] != request.password:
        raise HTTPException(status_code=401, detail="密码错误")

    jwt_auth = req.app.state.jwt_auth
    token = jwt_auth.generate_token(
        user_id=request.username,
        extra_data={"role": "admin" if request.username == "admin" else "user"}
    )

    return TokenResponse(
        access_token=token,
        expires_in=config.JWT_EXPIRE_HOURS * 3600
    )


@app.post("/predict", response_model=PredictResponse)
async def predict(
    request: PredictRequest,
    req: Request,
    user: Dict = Depends(verify_token)
):
    """单个预测"""
    predictor = getattr(req.app.state, 'predictor', None)
    if predictor is None:
        raise HTTPException(status_code=503, detail="模型未加载")

    try:
        features = np.array(request.features)
        result = predictor.predict(features)

        # 解析预测结果
        pred_value = float(result[0][0]) if len(result.shape) > 1 else float(result[0])
        confidence = abs(pred_value - 0.5) * 2

        if pred_value > 0.6:
            signal = "买入"
        elif pred_value < 0.4:
            signal = "卖出"
        else:
            signal = "持有"

        # 记录预测
        monitoring = getattr(req.app.state, 'monitoring', None)
        if monitoring:
            monitoring.record_prediction(request.stock_code, pred_value, confidence)

        return PredictResponse(
            stock_code=request.stock_code,
            prediction=pred_value,
            confidence=confidence,
            signal=signal,
            timestamp=datetime.now().isoformat()
        )

    except Exception as e:
        logger.error(f"预测失败: {e}")
        raise HTTPException(status_code=500, detail=f"预测失败: {str(e)}")


@app.post("/predict/batch")
async def batch_predict(
    request: BatchPredictRequest,
    req: Request,
    user: Dict = Depends(verify_token)
):
    """批量预测"""
    predictor = getattr(req.app.state, 'predictor', None)
    if predictor is None:
        raise HTTPException(status_code=503, detail="模型未加载")

    try:
        features_list = [np.array(p.features) for p in request.predictions]
        results = predictor.predict_batch(features_list)

        responses = []
        for i, (pred_req, result) in enumerate(zip(request.predictions, results)):
            # 处理不同格式的结果
            if hasattr(result, 'shape') and len(result.shape) > 1:
                pred_value = float(result[0][0])
            elif hasattr(result, '__len__') and len(result) > 0:
                if hasattr(result[0], '__len__'):
                    pred_value = float(result[0][0])
                else:
                    pred_value = float(result[0])
            else:
                pred_value = float(result)
            confidence = abs(pred_value - 0.5) * 2

            if pred_value > 0.6:
                signal = "买入"
            elif pred_value < 0.4:
                signal = "卖出"
            else:
                signal = "持有"

            responses.append({
                "stock_code": pred_req.stock_code,
                "prediction": pred_value,
                "confidence": confidence,
                "signal": signal
            })

        return {
            "predictions": responses,
            "count": len(responses),
            "timestamp": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"批量预测失败: {e}")
        raise HTTPException(status_code=500, detail=f"批量预测失败: {str(e)}")


# PLACEHOLDER_ADMIN


# ==================== 管理端点 ====================
@app.get("/admin/dashboard")
async def admin_dashboard(req: Request, user: Dict = Depends(verify_token)):
    """管理仪表板"""
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="需要管理员权限")

    monitoring = getattr(req.app.state, 'monitoring', None)
    predictor = getattr(req.app.state, 'predictor', None)

    data = monitoring.get_dashboard_data() if monitoring else {}
    data["model_status"] = {
        "loaded": predictor is not None,
        "cache_stats": predictor.get_cache_stats() if predictor else {}
    }
    return data


@app.get("/admin/metrics")
async def get_metrics(req: Request, user: Dict = Depends(verify_token)):
    """获取系统指标"""
    monitoring = getattr(req.app.state, 'monitoring', None)
    if not monitoring:
        return {"metrics": {}}

    return {
        "metrics": monitoring.collector.get_all_metrics(),
        "timestamp": datetime.now().isoformat()
    }


@app.get("/admin/alerts")
async def get_alerts(req: Request, user: Dict = Depends(verify_token)):
    """获取告警"""
    monitoring = getattr(req.app.state, 'monitoring', None)
    if not monitoring:
        return {"alerts": []}

    return {
        "alerts": monitoring.alert_manager.get_active_alerts(),
        "timestamp": datetime.now().isoformat()
    }


@app.post("/admin/cache/clear")
async def clear_cache(req: Request, user: Dict = Depends(verify_token)):
    """清空预测缓存"""
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="需要管理员权限")

    predictor = getattr(req.app.state, 'predictor', None)
    if predictor:
        predictor.clear_cache()
        return {"message": "缓存已清空"}

    return {"message": "预测器未加载"}


@app.post("/admin/api-key/generate")
async def generate_api_key(
    name: str,
    req: Request,
    user: Dict = Depends(verify_token)
):
    """生成API Key"""
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="需要管理员权限")

    api_key_manager = getattr(req.app.state, 'api_key_manager', None)
    if not api_key_manager:
        raise HTTPException(status_code=500, detail="API Key服务未初始化")

    key = api_key_manager.generate_key(name, permissions=["predict"])
    return {"api_key": key, "name": name}


# ==================== 启动入口 ====================
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "production_server:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        workers=4
    )

