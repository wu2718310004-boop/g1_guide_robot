#!/usr/bin/env python3
import sounddevice as sd
from scipy.io.wavfile import write
from pathlib import Path


OUT_DIR = Path.home() / "g1_guide_robot" / "logs"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SAMPLE_RATE = 16000
DURATION = 5
OUT_FILE = OUT_DIR / "mic_test.wav"


def main():
    print("准备录音 5 秒，请对着麦克风说话...")
    audio = sd.rec(
        int(DURATION * SAMPLE_RATE),
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="int16",
    )
    sd.wait()

    write(str(OUT_FILE), SAMPLE_RATE, audio)
    print("录音完成，保存到：", OUT_FILE)


if __name__ == "__main__":
    main()
