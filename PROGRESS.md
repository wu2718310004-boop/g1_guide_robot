# G1 导览机器人 — 开发进度

> 最后更新：2026-05-29（第三轮）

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
