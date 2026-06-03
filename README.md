# G1 导览机器人后端

基于宇树 G1 人形机器人的展厅导览系统后端。

## 项目结构

```
g1_guide_robot/
├── app/                    # 主应用包
│   ├── main.py             # FastAPI 入口（V2.0 启用）
│   ├── core/config.py      # 统一配置
│   ├── services/           # 业务逻辑
│   │   ├── qa.py           # DeepSeek 问答
│   │   ├── speech.py       # TTS 语音合成
│   │   ├── guide.py        # 导览编排
│   │   └── robot.py        # G1 SDK 控制
│   ├── utils/knowledge.py  # 知识库加载
│   └── api/v1/routes/      # FastAPI 路由（V2.0）
├── scripts/                # CLI 入口脚本
├── knowledge/              # 公司知识库（Markdown）
├── speeches/               # 离线讲解稿
├── storage/                # 运行时产物
│   ├── logs/               # 问答日志
│   └── audio/              # 生成的语音文件
├── docs/                   # 文档
└── tests/                  # 测试
```

## 运行方式

### 菜单式导览
```bash
export DEEPSEEK_API_KEY="你的key"
bash start_demo.sh
```

### 离线固定讲解
```bash
bash start_offline.sh
```

### 固定路线导览
```bash
export DEEPSEEK_API_KEY="你的key"
bash start_route.sh
```

## 依赖安装

```bash
pip install -r requirements.txt
```
