#!/usr/bin/env bash

cd ~/g1_guide_robot || exit 1
export ENABLE_TTS=1

echo "启动离线固定讲解演示..."
python3 scripts/run_offline.py
