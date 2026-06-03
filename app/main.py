"""G1 导览机器人后端 — FastAPI 入口。"""
import os
import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse

from app.api.v1.routes.guide import router as guide_router

logger = logging.getLogger("g1.main")

app = FastAPI(title="G1 Guide Robot", version="1.0.0")

# CORS：允许手机/平板跨域访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册 API 路由
app.include_router(guide_router)

# 静态目录
STATIC_DIR = Path(__file__).parent / "static"
STATIC_DIR.mkdir(exist_ok=True)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
def index():
    """手机/平板控制页面。"""
    index_file = STATIC_DIR / "index.html"
    if index_file.exists():
        return index_file.read_text(encoding="utf-8")
    return "<h1>控制页面不存在，请检查 static/index.html</h1>"


@app.on_event("startup")
def startup():
    """应用启动时自动尝试连接 G1 机器人。"""
    network_if = os.getenv("G1_NETWORK_INTERFACE", "")
    if not network_if:
        logger.info("未设置 G1_NETWORK_INTERFACE，跳过机器人连接（将使用模拟模式）")
        return

    logger.info(f"正在连接 G1 机器人，网卡：{network_if}...")
    try:
        from app.services.robot import init_robot
        client = init_robot(network_if)
        if client:
            logger.info("G1 机器人连接成功！")
        else:
            logger.warning("G1 机器人连接失败，将使用模拟模式")
    except Exception as e:
        logger.warning(f"G1 机器人连接异常：{e}，将使用模拟模式")
