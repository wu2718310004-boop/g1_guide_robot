#!/usr/bin/env bash

cd ~/g1_guide_robot || exit 1

export ENABLE_TTS=1

if [ -z "$DEEPSEEK_API_KEY" ]; then
  echo "未检测到 DEEPSEEK_API_KEY"
  echo "请先执行："
  echo "export DEEPSEEK_API_KEY='你的公司API_KEY'"
  exit 1
fi

echo "启动 G1 公司固定点位导览演示..."
echo "当前模式：固定点位讲解 + DeepSeek 生成讲解词 + 本地语音播报"
echo ""

python3 scripts/run_route.py
