#!/usr/bin/env python3
"""麦克风录音测试。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import sounddevice as sd
from scipy.io.wavfile import write
from app.core.config import AUDIO_DIR

SAMPLE_RATE = 16000
DURATION = 5


def main():
    out_file = AUDIO_DIR / "mic_test.wav"
    print("准备录音 5 秒，请对着麦克风说话...")
    audio = sd.rec(
        int(DURATION * SAMPLE_RATE),
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="int16",
    )
    sd.wait()

    write(str(out_file), SAMPLE_RATE, audio)
    print("录音完成，保存到：", out_file)


if __name__ == "__main__":
    main()
