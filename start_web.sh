#!/usr/bin/env bash

cd ~/g1_guide_robot || exit 1

# 加载敏感配置（API Key 等）
if [ -f .env ]; then
  set -a
  source .env
  set +a
fi

export ENABLE_TTS=1

if [ -z "$DEEPSEEK_API_KEY" ]; then
  echo "⚠️  未检测到 DEEPSEEK_API_KEY，AI 生成模式不可用。"
  echo "   请在项目目录创建 .env 文件并写入："
  echo "   DEEPSEEK_API_KEY='你的公司API_KEY'"
  echo ""
fi

echo "========================================"
echo "  G1 导览机器人 — Web 控制台"
echo "  手机/平板打开浏览器访问："
echo "  http://$(hostname -I | awk '{print $1}'):8000"
echo "========================================"
echo ""

uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
