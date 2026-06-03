#!/usr/bin/env python3
"""G1 自带 TTS 播报测试（需要连机器人网线）。"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from unitree_sdk2py.core.channel import ChannelFactoryInitialize
from unitree_sdk2py.g1.audio.g1_audio_client import AudioClient


def main():
    if len(sys.argv) < 2:
        print("用法：python3 scripts/g1_say_test.py ens33")
        sys.exit(1)

    network_interface = sys.argv[1]

    print("初始化 DDS，网卡：", network_interface)
    ChannelFactoryInitialize(0, network_interface)

    client = AudioClient()
    client.SetTimeout(10.0)
    client.Init()

    text = "您好，欢迎来到黑龙江大数据产业发展有限公司。"
    print("让 G1 播报：", text)
    ret = client.TtsMaker(text, 0)
    print("TtsMaker ret =", ret)

    time.sleep(3)


if __name__ == "__main__":
    main()
