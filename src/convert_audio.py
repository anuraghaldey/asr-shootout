"""Convert phone recordings (.m4a / .mp3 / .opus) to 16 kHz mono .wav.

Run AFTER you collect 20 recordings. Put your raw phone files in
audio/raw/ and this writes normalized .wav files to audio/.

Requires: ffmpeg installed and on PATH, plus pydub.
"""
import os
from pathlib import Path
from pydub import AudioSegment

RAW_DIR = Path(__file__).resolve().parent.parent / "audio" / "raw"
OUT_DIR = Path(__file__).resolve().parent.parent / "audio"


def convert_one(in_path: Path, out_path: Path) -> None:
    audio = AudioSegment.from_file(in_path)
    audio = audio.set_channels(1).set_frame_rate(16000)
    audio.export(out_path, format="wav")


def main():
    if not RAW_DIR.exists():
        print(f"Create {RAW_DIR} and drop your phone recordings there first.")
        return
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for src in sorted(RAW_DIR.iterdir()):
        if src.suffix.lower() not in {".m4a", ".mp3", ".opus", ".aac", ".wav", ".ogg"}:
            continue
        dst = OUT_DIR / (src.stem + ".wav")
        print(f"{src.name} -> {dst.name}")
        convert_one(src, dst)
    print("Done.")


if __name__ == "__main__":
    main()
