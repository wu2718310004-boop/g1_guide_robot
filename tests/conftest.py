"""pytest 公共配置和 fixtures。

所有测试共享的：
- FastAPI TestClient（自动以模拟模式启动，不连接真实机器人）
- 临时知识库文件（不影响正式数据）
- 环境变量重置
"""

import os
import sys
import json
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

# 确保项目根目录在 sys.path 中
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# 加载 .env 文件中的环境变量（测试时也需要 API Key 等配置）
_ENV_FILE = PROJECT_ROOT / ".env"
if _ENV_FILE.exists():
    with open(_ENV_FILE, "r", encoding="utf-8") as _f:
        for _line in _f:
            _line = _line.strip()
            if _line and not _line.startswith("#") and "=" in _line:
                _key, _, _val = _line.partition("=")
                _key = _key.strip()
                _val = _val.strip().strip('"').strip("'")
                if _key and _val and _key not in os.environ:
                    os.environ[_key] = _val

# ---- 环境变量保护 ----
# 测试前保存，测试后恢复，防止污染其他测试
_ENV_BACKUP = {}


@pytest.fixture(autouse=True)
def _backup_env():
    """自动在每个测试前后备份/恢复环境变量。"""
    _ENV_BACKUP.clear()
    for k in os.environ:
        _ENV_BACKUP[k] = os.environ[k]
    yield
    # 恢复
    for k in list(os.environ.keys()):
        if k not in _ENV_BACKUP:
            del os.environ[k]
    for k, v in _ENV_BACKUP.items():
        os.environ[k] = v


# ---- FastAPI TestClient ----

@pytest.fixture
def client():
    """FastAPI TestClient — 以模拟模式运行，自动带认证 cookie。"""
    import app.main as main_mod
    # 强制模拟模式，同时修补模块级变量（防止导入顺序问题）
    os.environ["G1_NETWORK_INTERFACE"] = ""
    os.environ["ENABLE_MOTION"] = "1"
    os.environ["LOGIN_PASSWORD"] = "test123"
    main_mod.LOGIN_PASSWORD = "test123"
    # 不让 startup 事件尝试连接机器人
    with patch.object(main_mod, "startup", lambda: None):
        from fastapi.testclient import TestClient
        tc = TestClient(main_mod.app)
        # 生成 token，后续请求自动附加
        tc._auth_token = main_mod._make_token("test123")
        # Monkey-patch 请求方法，自动注入 cookie
        _orig_get = tc.get
        _orig_post = tc.post
        _orig_put = tc.put
        _orig_delete = tc.delete
        _orig_options = tc.options
        def _get(path, **kwargs):
            kwargs.setdefault("cookies", {})["g1_token"] = tc._auth_token
            return _orig_get(path, **kwargs)
        def _post(path, **kwargs):
            kwargs.setdefault("cookies", {})["g1_token"] = tc._auth_token
            return _orig_post(path, **kwargs)
        def _put(path, **kwargs):
            kwargs.setdefault("cookies", {})["g1_token"] = tc._auth_token
            return _orig_put(path, **kwargs)
        def _delete(path, **kwargs):
            kwargs.setdefault("cookies", {})["g1_token"] = tc._auth_token
            return _orig_delete(path, **kwargs)
        def _options(path, **kwargs):
            kwargs.setdefault("cookies", {})["g1_token"] = tc._auth_token
            return _orig_options(path, **kwargs)
        tc.get = _get
        tc.post = _post
        tc.put = _put
        tc.delete = _delete
        tc.options = _options
        yield tc


# ---- 模块级 Fixtures ----

@pytest.fixture
def robot_module():
    """导入 robot 服务模块（初始状态：未连接）。"""
    import app.services.robot as robot
    # 重置模块状态
    robot._robot_available = False
    robot._client = None
    return robot


@pytest.fixture
def guide_module():
    """导入 guide 服务模块。"""
    import app.services.guide as guide
    # 重置播放状态
    guide._state.state = guide._PlayState.STOPPED
    guide._state.current_point_id = None
    return guide


@pytest.fixture
def knowledge_store():
    """导入 knowledge_store 模块。"""
    import app.services.knowledge_store as ks
    return ks


@pytest.fixture
def qa_module():
    """导入 qa 服务模块。"""
    import app.services.qa as qa
    return qa


@pytest.fixture
def asr_module():
    """导入 asr 服务模块。"""
    import app.services.asr as asr_mod
    return asr_mod


# ---- 测试数据 ----

@pytest.fixture
def sample_chunks():
    """模拟的文档切片数据。"""
    return [
        {
            "source": "test.md",
            "title": "公司简介",
            "text": "黑龙江大数据产业发展有限公司成立于2017年，注册资本5000万元。",
        },
        {
            "source": "test.md",
            "title": "业务范围",
            "text": "公司主要提供AI应用、系统集成、云算、信创等服务。",
        },
        {
            "source": "test.md",
            "title": "联系方式",
            "text": "地址：哈尔滨经开区南岗集中区化工路194号。",
        },
    ]
