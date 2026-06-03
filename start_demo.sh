#!/usr/bin/env bash

cd ~/g1_guide_robot || exit 1

export ENABLE_TTS=1

if [ -z "$DEEPSEEK_API_KEY" ]; then
  echo "未检测到 DEEPSEEK_API_KEY"
  echo "请先执行："
  echo "export DEEPSEEK_API_KEY='你的公司API_KEY'"
  exit 1
fi

echo "启动 G1 公司导览演示系统..."
echo "当前模式：菜单式导览 + DeepSeek 问答 + 本地语音播报"
echo ""

python3 scripts/run_menu.py
