"""Deepgram transcription using nova-3 with multilingual mode.

Built for Deepgram Python SDK v7+.
Returns a dict: {text, latency_s, model, language, raw}.
"""
import os
import time
from pathlib import Path
from dotenv import load_dotenv
from deepgram import DeepgramClient

load_dotenv()

_MODEL_NAME = "nova-3"
_LANGUAGE = "multi"
MODEL_LABEL = f"deepgram-{_MODEL_NAME}"


def transcribe(audio_path: str, language: str | None = None) -> dict:
    api_key = os.getenv("DEEPGRAM_API_KEY")
    if not api_key:
        raise RuntimeError("DEEPGRAM_API_KEY missing in environment")

    lang = _LANGUAGE if language is None else language

    client = DeepgramClient(api_key=api_key)
    with open(audio_path, "rb") as f:
        audio_bytes = f.read()

    t0 = time.perf_counter()
    response = client.listen.v1.media.transcribe_file(
        request=audio_bytes,
        model=_MODEL_NAME,
        language=lang,
        smart_format=True,
        punctuate=True,
    )
    latency = time.perf_counter() - t0

    text = ""
    try:
        text = response.results.channels[0].alternatives[0].transcript
    except (AttributeError, IndexError, TypeError):
        text = ""

    raw = response.model_dump() if hasattr(response, "model_dump") else str(response)

    return {
        "text": text,
        "latency_s": latency,
        "model": f"deepgram-{_MODEL_NAME}",
        "language": lang,
        "raw": raw,
    }


if __name__ == "__main__":
    import sys
    audio = sys.argv[1] if len(sys.argv) > 1 else str(
        Path(__file__).resolve().parent.parent / "audio" / "01_bellandur_streetvoice_hindi.wav"
    )
    result = transcribe(audio)
    print(f"Model:    {result['model']}")
    print(f"Latency:  {result['latency_s']:.2f}s")
    print(f"Text:     {result['text']}")
