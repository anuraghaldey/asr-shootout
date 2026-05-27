"""Create colab_upload.zip containing the audio/ folder and ground_truth.csv.

Upload this single zip to the Colab notebook. The notebook unzips it
and runs Whisper + IndicWav2Vec on the audio.
"""
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "colab_upload.zip"
AUDIO_DIR = ROOT / "audio"
GROUND_TRUTH = ROOT / "ground_truth.csv"


def main():
    if not GROUND_TRUTH.exists():
        raise SystemExit(f"Missing {GROUND_TRUTH}")
    if not AUDIO_DIR.exists():
        raise SystemExit(f"Missing {AUDIO_DIR}")

    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(GROUND_TRUTH, arcname="ground_truth.csv")
        wav_count = 0
        for wav in sorted(AUDIO_DIR.glob("*.wav")):
            z.write(wav, arcname=f"audio/{wav.name}")
            wav_count += 1
    print(f"Wrote {OUT}")
    print(f"  - ground_truth.csv")
    print(f"  - {wav_count} .wav files")
    size_mb = OUT.stat().st_size / (1024 * 1024)
    print(f"  - {size_mb:.1f} MB total")


if __name__ == "__main__":
    main()
