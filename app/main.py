"""G1 导览机器人后端 — FastAPI 入口。"""
import asyncio
import hashlib
import hmac
import json
import os
import queue
import time
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

from app.api.v1.routes.guide import router as guide_router
from app.api.v1.routes.admin import router as admin_router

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
app.include_router(admin_router)

# 静态目录
STATIC_DIR = Path(__file__).parent / "static"
STATIC_DIR.mkdir(exist_ok=True)

# 登录密码（从环境变量读取）
LOGIN_PASSWORD = os.getenv("LOGIN_PASSWORD", "admin")
LOGIN_SECRET = os.getenv("LOGIN_SECRET", "g1-guide-robot-secret-key")


# ======================== 登录认证 ========================

def _make_token(password: str) -> str:
    """生成登录 token（HMAC 签名）。"""
    timestamp = str(int(time.time()))
    msg = f"{password}|{timestamp}"
    sig = hmac.new(LOGIN_SECRET.encode(), msg.encode(), hashlib.sha256).hexdigest()[:16]
    return f"{timestamp}|{sig}"


def _check_token(token: str) -> bool:
    """验证 token 是否有效（有效期 24 小时）。"""
    try:
        parts = token.split("|")
        if len(parts) != 2:
            return False
        ts_str, given_sig = parts
        ts = int(ts_str)
        # 24 小时过期
        if abs(time.time() - ts) > 86400:
            return False
        # 验证签名
        msg = f"{LOGIN_PASSWORD}|{ts_str}"
        expected_sig = hmac.new(LOGIN_SECRET.encode(), msg.encode(), hashlib.sha256).hexdigest()[:16]
        return hmac.compare_digest(given_sig, expected_sig)
    except Exception:
        return False


# 公开路径（无需登录）
_PUBLIC_PATHS = {"/api/login", "/login", "/api/health", "/ws", "/api/v1/admin/emergency-stop"}


@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    """简单的 cookie 认证中间件。"""
    path = request.url.path

    # 公开路径跳过
    if path in _PUBLIC_PATHS or path.startswith("/login"):
        return await call_next(request)

    # WebSocket 升级请求特殊处理
    if path == "/ws":
        return await call_next(request)

    # 检查 cookie
    token = request.cookies.get("g1_token", "")
    if token and _check_token(token):
        return await call_next(request)

    # API 请求返回 JSON 错误
    if path.startswith("/api/"):
        return JSONResponse({"detail": "未登录"}, status_code=401)

    # HTML 请求重定向到登录页
    return RedirectResponse(url="/login", status_code=302)


# ======================== WebSocket 实时推送 ========================


class _WSManager:
    """管理所有 WebSocket 连接，提供线程安全的广播能力。"""

    def __init__(self):
        self._connections: list[WebSocket] = []
        self._broadcast_queue: queue.Queue = queue.Queue()
        self._worker_task = None

    def _start_worker(self):
        if self._worker_task is None:
            self._worker_task = asyncio.create_task(self._broadcast_worker())

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self._connections.append(ws)

    def disconnect(self, ws: WebSocket):
        if ws in self._connections:
            self._connections.remove(ws)

    def send(self, event_type: str, data: dict):
        self._broadcast_queue.put({"type": event_type, **data})

    async def _broadcast_worker(self):
        while True:
            try:
                try:
                    payload = self._broadcast_queue.get(timeout=0.1)
                except queue.Empty:
                    await asyncio.sleep(0.05)
                    continue

                message = json.dumps(payload, ensure_ascii=False)
                dead = []
                for ws in self._connections:
                    try:
                        await ws.send_text(message)
                    except Exception:
                        dead.append(ws)
                for ws in dead:
                    self.disconnect(ws)
            except Exception:
                await asyncio.sleep(0.5)

    @property
    def client_count(self) -> int:
        return len(self._connections)


ws_manager = _WSManager()


@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    """WebSocket 实时推送：播放状态、机器人状态、问答更新。"""
    ws_manager._start_worker()
    await ws_manager.connect(ws)
    print(f"[WebSocket] 客户端连接，当前连接数：{ws_manager.client_count}")
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        ws_manager.disconnect(ws)
        print(f"[WebSocket] 客户端断开，当前连接数：{ws_manager.client_count}")


def broadcast(event_type: str, data: dict):
    """供其他模块调用的同步广播入口。线程安全。"""
    ws_manager.send(event_type, data)


# ======================== HTTP 路由 ========================

@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/login")
def api_login(body: dict):
    """验证密码并返回 token。"""
    password = body.get("password", "")
    if not password:
        return {"success": False, "message": "请输入密码"}

    if password == LOGIN_PASSWORD:
        token = _make_token(password)
        response = JSONResponse({"success": True, "redirect": "/"})
        # 设置 cookie（HttpOnly，24小时有效）
        response.set_cookie(
            key="g1_token",
            value=token,
            max_age=86400,
            httponly=True,
            samesite="lax",
        )
        return response
    else:
        return {"success": False, "message": "密码错误"}


@app.post("/api/logout")
def api_logout():
    """清除登录状态。"""
    response = JSONResponse({"success": True})
    response.delete_cookie("g1_token")
    return response


@app.get("/login", response_class=HTMLResponse)
def login_page():
    """登录页面。"""
    login_file = STATIC_DIR / "login.html"
    if login_file.exists():
        return login_file.read_text(encoding="utf-8")
    return "<h1>登录页面不存在</h1>"


@app.get("/", response_class=HTMLResponse)
def index():
    """手机/平板控制页面（需登录）。"""
    index_file = STATIC_DIR / "index.html"
    if index_file.exists():
        return index_file.read_text(encoding="utf-8")
    return "<h1>控制页面不存在，请检查 static/index.html</h1>"


@app.get("/admin", response_class=HTMLResponse)
def admin_page():
    """展厅交付版后台管理页面（需登录）。"""
    admin_file = STATIC_DIR / "admin.html"
    if admin_file.exists():
        return admin_file.read_text(encoding="utf-8")
    return "<h1>后台管理页面不存在，请检查 static/admin.html</h1>"


@app.on_event("startup")
def startup():
    """应用启动时自动尝试连接 G1 机器人。"""
    network_if = os.getenv("G1_NETWORK_INTERFACE", "")
    if not network_if:
        print("[G1] 未设置 G1_NETWORK_INTERFACE，跳过机器人连接（将使用模拟模式）")
        return

    print(f"[G1] 正在连接机器人，网卡：{network_if}...")
    try:
        from app.services.robot import init_robot
        client = init_robot(network_if)
        if client:
            print("[G1] 机器人连接成功！动作联动已就绪。")
        else:
            print("[G1] 机器人连接失败，将使用模拟模式。")
    except Exception as e:
        print(f"[G1] 机器人连接异常：{e}，将使用模拟模式。")
