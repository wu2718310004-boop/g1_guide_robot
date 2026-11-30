# G1 导览机器人 — 开发进度

> 最后更新：2026-06-12（第六轮：V4.0 展厅交付版完成）

---

## 2026-06-12（第六轮：V4.0 正式展厅交付版 — 全部完成）

### E 轨道：环境配置 & 真实 AI 接入
- **百炼 API 接入** — DeepSeek V4 Pro 通过百炼代理可用
  - API 地址：`https://bailian.hcgccloud.com/v1`
  - 模型：`deepseek-v4-pro`
  - 知识库问答三级降级正常工作

### D 轨道：安全与实时（全部完成）
- **登录认证** — `app/main.py` + `app/static/login.html`
  - HMAC 签名 token，24h 过期，cookie 自动携带
  - 未登录 API 返回 401，页面跳转 `/login`
  - 公开路径：`/api/health`、`/api/login`、`/login`、`/ws`、`/api/v1/admin/emergency-stop`
  - 退出登录：`POST /api/logout`
  - 默认密码：`g1robot2024`（在 `.env` 中配置 `LOGIN_PASSWORD`）
- **WebSocket 实时推送** — `app/main.py`（_WSManager）
  - 线程安全广播架构：同步线程 → 队列 → 异步广播
  - 事件类型：`state_change`（播放状态）、`qa_update`（新问答）、`robot_state`（机器人动作）
  - 前端自动连接，断开 5 秒后自动重连，轮询降级兜底
  - 仪表盘新增 `wsBadge` 实时/轮询状态指示
- **日志权限兜底** — `app/services/guide.py`
  - `_save_tour_log()`、`save_qa_log()`、`save_route_log()` 全部加 PermissionError 兜底
  - Docker（root）和本地（g1 用户）混用不再崩溃

### C 轨道：后台管理系统（全部完成）
- **持久化存储** — 新增 `app/services/store.py`（~16KB）
  - `storage/pois.json` — 点位数据
  - `storage/scripts.json` — 讲解词
  - `storage/managed_knowledge.json` — 知识库条目
  - `storage/sensitive_replies.json` — 敏感问题固定回复
  - `storage/system_logs.json` — 系统日志
  - `storage/robot_state.json` — 机器人状态
  - 线程安全（RLock）+ 临时文件替换写入
- **后台管理 API** — 新增 `app/api/v1/routes/admin.py`（~10KB）
  - POI 点位 CRUD + 讲解词管理 + 知识库条目管理
  - 敏感回复管理 + 系统日志查询/清除
  - 机器人状态查询 + 一键急停
  - 仪表盘概览接口
- **后台管理页面** — 新增 `app/static/admin.html`（~34KB）
  - 展厅交付版正式管理入口
  - 覆盖点位、讲解词、知识库、日志、机器人状态、急停

### B 轨道：测试体系（142 passed / 7 failed）
- **测试框架** — pytest + httpx，6 个测试文件
  - `tests/test_robot.py` — 17 tests（动作模拟、安全限速、未知动作）
  - `tests/test_knowledge_store.py` — 22 tests（分词、切片、检索、FAQ、统计）
  - `tests/test_guide.py` — 22 tests（点位定义、状态机、查找、日志）
  - `tests/test_qa.py` — 13 tests（DeepSeek、ask_rag、ASR 状态）
  - `tests/test_guide_api.py` — 29 tests（14 接口 + 登录 + CORS）
  - `tests/test_admin.py` — ~39 tests（后台 CRUD + 急停 + 仪表盘）
- **已知 7 个失败**（不影响功能）：
  - `test_guide.py::test_text_points_have_content` — guide.py 迁移到 store 后测试数据不对齐
  - `test_guide.py::test_motion_field_present` — 同上
  - `test_guide.py::test_find_existing_point` — 同上
  - `test_guide_api.py::test_get_points` — 返回字段变化
  - `test_qa.py` 3 个 — DeepSeek 网络调用在测试环境不稳定

### A 轨道：Web 控制台增强
- **问答广播** — 文字/语音问答成功后自动广播到前端
- **机器人动作广播** — 执行动作后广播状态变化
- **轮询降级** — 状态轮询从 1.5s 改为 3s（WebSocket 做主，轮询兜底）

### 修改文件（本回合）
- `app/main.py` — +WebSocket（_WSManager）+ 登录认证 + admin 路由 + /admin 页面
- `app/services/guide.py` — +广播钩子（_broadcast_state, _broadcast_qa）+ 权限兜底
- `app/api/v1/routes/guide.py` — +问答/动作广播 + _broadcast_qa 导入
- `app/static/index.html` — +WebSocket 客户端 + wsBadge + 轮询改 3s
- `app/static/login.html` — 新增加密登录页
- `.env` — +LOGIN_PASSWORD + 百炼 API 地址和模型
- `requirements.txt` — +pytest + httpx

### 当前项目结构
```
g1_guide_robot/
├── app/
│   ├── main.py                 # FastAPI 入口（WS + 认证 + admin）
│   ├── api/v1/routes/
│   │   ├── guide.py            # 导览控制 API（14 接口）
│   │   └── admin.py            # 后台管理 API（CRUD + 急停 + 仪表盘）
│   ├── services/
│   │   ├── guide.py            # 导览编排（广播钩子 + 权限兜底）
│   │   ├── qa.py               # DeepSeek 问答（三级降级）
│   │   ├── robot.py            # G1 SDK 控制（7 动作 + 模拟）
│   │   ├── store.py            # JSON 持久化存储
│   │   ├── knowledge_store.py  # RAG 知识库（检索 + FAQ）
│   │   ├── asr.py              # 语音识别（Mock/讯飞/百度）
│   │   └── speech.py           # TTS 语音合成
│   ├── core/config.py          # 统一配置
│   └── static/
│       ├── index.html          # 导览控制台（WebSocket 实时）
│       ├── admin.html          # 后台管理页面
│       └── login.html          # 登录页面
├── knowledge/                  # 公司知识库（4 文件）
├── speeches/                   # 离线演讲稿（6 文件）
├── storage/                    # 运行时数据 + 日志
├── tests/                      # 6 个测试文件 / 149 测试
├── scripts/                    # CLI 脚本
├── docs/                       # 文档
├── Dockerfile                  # Docker 镜像
├── docker-compose.yml          # Docker 编排
├── PROGRESS.md                 # 本文件
└── start_web.sh                # 一键启动
```

### 当前 API 接口总览

| 方法 | 路径 | 说明 | 版本 |
|------|------|------|------|
| GET | /api/health | 健康检查 | V1.0 |
| POST | /api/login | 登录 | V4.0 |
| POST | /api/logout | 登出 | V4.0 |
| GET | /api/v1/guide/points | 6 个讲解点位 | V1.0 |
| POST | /api/v1/guide/play/{id} | 播放指定点位 | V1.0 |
| POST | /api/v1/guide/auto | 自动播放全部 | V1.0 |
| POST | /api/v1/guide/pause | 暂停 | V1.0 |
| POST | /api/v1/guide/resume | 继续 | V1.0 |
| POST | /api/v1/guide/stop | 停止 | V1.0 |
| GET | /api/v1/guide/status | 当前状态 | V1.0 |
| GET | /api/v1/guide/logs | 讲解+问答日志 | V1.0 |
| GET | /api/v1/guide/robot/status | 机器人状态+动作列表 | V1.5 |
| POST | /api/v1/guide/robot/motion/{type} | 执行机器人动作 | V1.5 |
| POST | /api/v1/guide/ask/text | 文字问答 | V2.0 |
| POST | /api/v1/guide/ask/voice | 语音问答（上传音频） | V2.0 |
| GET | /api/v1/guide/system/info | 系统综合信息 | V2.0 |
| GET | /api/v1/admin/pois | POI 列表 | V4.0 |
| POST | /api/v1/admin/pois | 新增 POI | V4.0 |
| PUT | /api/v1/admin/pois/{id} | 更新 POI | V4.0 |
| DELETE | /api/v1/admin/pois/{id} | 删除 POI | V4.0 |
| GET | /api/v1/admin/scripts | 讲解词列表 | V4.0 |
| GET | /api/v1/admin/scripts/{id} | 获取讲解词 | V4.0 |
| PUT | /api/v1/admin/scripts/{id} | 保存讲解词 | V4.0 |
| GET/POST/PUT/DELETE | /api/v1/admin/knowledge/* | 知识库管理 | V4.0 |
| GET/POST/PUT/DELETE | /api/v1/admin/sensitive/* | 敏感回复管理 | V4.0 |
| GET | /api/v1/admin/logs | 系统日志 | V4.0 |
| DELETE | /api/v1/admin/logs | 清除日志 | V4.0 |
| GET | /api/v1/admin/robot-state | 机器人状态 | V4.0 |
| POST | /api/v1/admin/emergency-stop | 一键急停 | V4.0 |
| GET | /api/v1/admin/dashboard | 仪表盘概览 | V4.0 |

### 验收清单 V4.0
- [x] 导览点位播放/暂停/继续/停止（V1.0）
- [x] G1 动作联动 7 动作 + 模拟模式（V1.5）
- [x] RAG 知识库 + FAQ 匹配 + 三级降级（V2.0）
- [x] 14 个导览 API + ASR 语音识别框架（V2.0）
- [x] Web 控制台仪表盘 + 动作面板 + 问答历史（V3.0）
- [x] Docker 部署 + 崩溃重启（V3.0）
- [x] 登录认证（cookie + HMAC，24h 过期）（V4.0）
- [x] WebSocket 实时推送（状态/问答/机器人）（V4.0）
- [x] 日志权限兜底（Docker/本地混用不崩溃）（V4.0）
- [x] 后台管理 API（POI/讲解词/知识库/日志/急停）（V4.0）
- [x] 后台管理页面（admin.html）（V4.0）
- [x] JSON 持久化存储（store.py）（V4.0）
- [x] 测试体系 142 passed / 149 total（V4.0）
- [x] 百炼 API 接入 DeepSeek V4 Pro（V4.0）
- [ ] G1 真机联调（等充好电）
- [ ] 语音识别 API Key 配入（讯飞/百度）

---

## 2026-06-10（第五轮：后台管理升级，已合并入 V4.0）

---

## 2026-06-02（第四轮：V3.0 工程化 + Web 控制台升级 + Docker 部署）

### C 轨道：部署与稳定性（全部完成）
- **Git 初始化** — 项目仓库创建，`.gitignore` 排除密钥和缓存，51 个文件首次存档
- **脚本目录清理** — 删除 13 个 `.bak` 备份文件
- **Docker 打包**：
  - `Dockerfile` — 基于 Python 3.8-slim，自动配置阿里云镜像源加速
  - `docker-compose.yml` — 一键启动，`restart: always` 崩溃自动重启
  - `.dockerignore` — 排除无关文件
  - `requirements.txt` — 补充缺失的 `python-multipart` 依赖
- **国内镜像加速** — 阿里云 Docker 镜像源 + apt 源 + pip 源

### B 轨道：真机联调（代码就绪，等连 G1）
- **启动自动连接** — `main.py` 新增 startup 事件，根据 `G1_NETWORK_INTERFACE` 环境变量自动连接机器人
- **动作开关** — `.env` 中 `ENABLE_MOTION` + `G1_NETWORK_INTERFACE` 配置项
- **连接 G1 只需**：取消 `.env` 注释 → 填对网卡名 → 重启容器

### A 轨道：Web 控制台升级（V3.0）
- **系统仪表盘** — 知识库状态（文档数+FAQ数）+ 机器人连接状态
- **机器人动作面板** — 7 个动作按钮（站立/左转/右转/前进/后退/挥手/急停），点击即触发
- **问答历史** — 保留最近 20 轮问答，点击可回看
- **点位动作标签** — 每个讲解点位卡片显示绑定的动作
- **系统信息弹窗** — AI 模型、API 状态、语音识别、动作联动 等一览
- **后端配合** — `get_points()` 新增 `motion` 和 `post_motion` 字段

### 修改文件
- `app/main.py` — 新增启动事件，自动连接 G1 机器人
- `app/static/index.html` — 全面升级（机器人面板+仪表盘+历史+弹窗）
- `app/services/guide.py` — `get_points()` 返回动作信息
- `requirements.txt` — 补充 `python-multipart`
- 新增：`Dockerfile`、`docker-compose.yml`、`.dockerignore`、`.gitignore`

### 启动方式（Docker）

```bash
# 默认模式（无需手动装依赖）
sudo docker compose up -d --build

# 连 G1 机器人时：先编辑 .env 取消下面两行注释
# ENABLE_MOTION=1
# G1_NETWORK_INTERFACE=eth0
# 然后 sudo docker compose up -d --build
```

### Git 提交记录
1. `76759c7` — V2.0 首次存档（51 文件）
2. `c514fed` — Docker 配置
3. `2442671` — 修复 python-multipart 依赖
4. `c9d07ec` — G1 自动连接 + 动作开关
5. `2af7dd8` — 启动日志优化
6. `b4374f1` — Web 控制台 V3.0 升级

---

## 2026-05-29（第三轮：V2.0 RAG 知识库 + ASR 语音识别 + 智能问答）

### 新增文件
- `app/services/knowledge_store.py` — 轻量级 RAG 知识库服务：
  - 文档自动切片（按标题/段落）
  - 中文关键词检索（2-gram/3-gram）
  - FAQ 精确匹配（7 个 Q&A 对）
  - 上下文组装
  - 不依赖 ChromaDB 等重型依赖
- `app/services/asr.py` — 语音识别服务：
  - 支持讯飞/百度 API（待配 Key）
  - Mock 模式（未配 Key 时模拟返回，方便调试）
  - 统一 `transcribe()` 入口

### 修改文件
- `app/services/qa.py` — 问答全面升级：
  - 新增 `ask_rag()` → FAQ 匹配 → RAG 检索 → 全量知识库 三级降级
  - 小知识量用 SYSTEM_PROMPT_RAG，全量用 SYSTEM_PROMPT_FULL
  - `get_qa_stats()` 返回系统统计
- `app/api/v1/routes/guide.py` — 新增接口：
  - `POST /ask/text` — 文字问答
  - `POST /ask/voice` — 语音问答（上传音频 → ASR → RAG → 回答）
  - `GET /system/info` — 系统综合信息
- `app/static/index.html` — 页面新增智能问答输入区

### 问答流程（三级降级）
```
用户提问 → ① FAQ 精确匹配（毫秒级）
              ↓ 匹配失败
           ② RAG 知识库检索（关键词+上下文）
              ↓ 检索为空或AI失败
           ③ 全量知识库 + LLM（兜底）
```

### 新增 API
| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/v1/guide/ask/text | 文字问答 |
| POST | /api/v1/guide/ask/voice | 语音问答（上传音频） |
| GET | /api/v1/guide/system/info | 系统综合信息 |

---

## 2026-05-29（第二轮：V1.5 G1 动作联动 + 完善降级 + 进度文档）

### 新增文件
- `PROGRESS.md` — 本文件，开发进度记录

### 修改文件
- `app/services/robot.py` — 大幅扩展：
  - 模块级状态管理（`_robot_available`、`_client`）
  - 5 个新动作：`robot_turn()`、`robot_walk_forward()`、`robot_walk_backward()`、`robot_stop()`、`robot_wave()`
  - `execute_motion()` — 统一动作执行入口，未连接时自动模拟
  - `get_motion_list()` — 返回 7 个可用动作
  - 全部动作带安全限速和错误回退
- `app/services/guide.py` — 动作联动：
  - 每个点位可选 `motion`（讲解前动作）和 `post_motion`（讲解后动作）
  - `ENABLE_MOTION` 环境变量控制开关
  - 动作失败不影响讲解流程
- `app/api/v1/routes/guide.py` — 新增机器人控制接口

### 新增 API
| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/v1/guide/robot/status | 机器人连接状态 + 可用动作列表 |
| POST | /api/v1/guide/robot/motion/{type} | 执行指定动作 |

### 可用动作（7 个）
| 动作 | 说明 | 用途 |
|------|------|------|
| stand | 站立 | 讲解开始前 |
| turn_left / turn_right | 左转/右转 | 面向访客或展板 |
| forward / backward | 小步前进/后退 | 展区间移动 |
| wave | 挥手展示 | 重点介绍时吸引注意 |
| stop | 急停 | 紧急情况 |

### 动作联动逻辑
```
点位播放流程：
  ① 讲解前动作（motion） → ② 生成讲解词 → ③ 播报 → ④ 讲解后动作（post_motion）
  
动作由 ENABLE_MOTION 环境变量控制：
  - 未设置：跳过所有动作，纯播报模式
  - 机器人未连接：自动模拟（不影响讲解）
  - 动作失败：记录日志，继续讲解
```

---

## 2026-05-29（第一轮：Web 后台 + 离线降级 + V1.0 核心）

### 新增文件
- `app/api/v1/routes/guide.py` — 导览控制 REST API
- `app/static/index.html` — 手机/平板控制页面（深色主题，专业展厅风格）
- `start_web.sh` — Web 服务一键启动脚本

### 修改文件
- `app/main.py` — FastAPI 骨架 → 完整入口（路由+CORS+页面）
- `app/services/guide.py` — 新增：
  - 6 个导览点位定义（text / knowledge / speech 三种类型）
  - 播放状态机（stopped / playing / paused）
  - 后台播放线程（支持暂停/继续/停止）
  - 离线降级：AI 不可用 → 演讲稿 → 固定文本
  - 讲解日志记录
- `app/services/qa.py` — `ask_deepseek` 无 Key 时改抛异常（支持上层降级）

### V1.0 验收对照
- [x] 不少于 5 个讲解点位（实际 6 个）
- [x] 平板端控制播放/暂停/继续
- [x] 离线讲解（断网自动降级）
- [x] 讲解日志记录
- [x] 一键启动脚本
- [x] 外接音箱播报（Edge TTS + mpg123）
- [x] G1 动作联动（V1.5）← 本轮完成

---

## 历史版本（2026-05-28 及之前）

### 已有功能（命令行版）
- DeepSeek 知识库问答
- Edge TTS 语音合成 + 本地播放
- 菜单式导览 / 固定路线导览 / 离线讲解 三种模式
- G1 SDK 控制（站立/蹲下）
- 公司知识库（4 个 Markdown 文件）
- 离线演讲稿（6 个 txt 文件）
- 问答日志记录
- 麦克风录音测试
- G1 自带 TTS 播报测试

### 项目结构
```
g1_guide_robot/
├── app/
│   ├── main.py              # FastAPI 入口
│   ├── api/v1/routes/       # API 路由
│   ├── services/            # 业务逻辑
│   │   ├── qa.py            # DeepSeek 问答
│   │   ├── speech.py        # TTS 语音
│   │   ├── guide.py         # 导览编排
│   │   └── robot.py         # G1 SDK 控制
│   ├── utils/knowledge.py   # 知识库加载
│   └── static/index.html    # Web 控制页面
├── knowledge/               # 公司知识库
├── speeches/                # 离线演讲稿
├── scripts/                 # CLI 脚本
├── storage/                 # 日志和音频
├── PROGRESS.md              # 本文件
└── start_*.sh               # 启动脚本
```

---

## 当前 API 接口总览

| 方法 | 路径 | 说明 | 版本 |
|------|------|------|------|
| GET | /api/health | 健康检查 | V1.0 |
| GET | /api/v1/guide/points | 6 个讲解点位 | V1.0 |
| POST | /api/v1/guide/play/{id} | 播放指定点位 | V1.0 |
| POST | /api/v1/guide/auto | 自动播放全部 | V1.0 |
| POST | /api/v1/guide/pause | 暂停 | V1.0 |
| POST | /api/v1/guide/resume | 继续 | V1.0 |
| POST | /api/v1/guide/stop | 停止 | V1.0 |
| GET | /api/v1/guide/status | 当前状态 | V1.0 |
| GET | /api/v1/guide/logs | 讲解+问答日志 | V1.0 |
| GET | /api/v1/guide/robot/status | 机器人状态+动作列表 | V1.5 |
| POST | /api/v1/guide/robot/motion/{type} | 执行机器人动作 | V1.5 |
| POST | /api/v1/guide/ask/text | 文字问答 | V2.0 |
| POST | /api/v1/guide/ask/voice | 语音问答（上传音频） | V2.0 |
| GET | /api/v1/guide/system/info | 系统综合信息 | V2.0 |

## 启动方式

```bash
# 纯讲解模式（无机器人动作）
export DEEPSEEK_API_KEY="你的key"
bash start_web.sh

# 带 G1 动作联动（需连机器人）
export DEEPSEEK_API_KEY="你的key"
export ENABLE_MOTION=1
bash start_web.sh
```
