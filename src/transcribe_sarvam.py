"""Sarvam AI Speech-to-Text transcription using saarika model.

Built for Sarvam REST API. Includes retry-on-429 (free tier rate limit).
Returns a dict: {text, latency_s, model, language, raw}.
"""
import os
import time
from pathlib import Path
import requests
from dotenv import load_dotenv

load_dotenv()

_API_URL = "https://api.sarvam.ai/speech-to-text"
_MODEL_NAME = "saarika:v2.5"
_DEFAULT_LANG = "unknown"
MODEL_LABEL = f"sarvam-{_MODEL_NAME}"

_MAX_RETRIES = 5
_BACKOFF_BASE_S = 2.0


def _post_with_retry(headers: dict, data: dict, audio_path: str) -> requests.Response:
    last_exc: Exception | None = None
    for attempt in range(_MAX_RETRIES):
        with open(audio_path, "rb") as f:
            files = {"file": (Path(audio_path).name, f, "audio/wav")}
            response = requests.post(_API_URL, headers=headers, data=data, files=files, timeout=60)
        if response.status_code != 429:
            return response
        # rate-limited: back off and retry
        wait = _BACKOFF_BASE_S * (2 ** attempt)
        retry_after = response.headers.get("Retry-After")
        if retry_after:
            try:
                wait = max(wait, float(retry_after))
            except ValueError:
                pass
        time.sleep(wait)
        last_exc = requests.exceptions.HTTPError(
            f"429 after {attempt + 1} attempts", response=response
        )
    if last_exc is not None:
        raise last_exc
    return response  # pragma: no cover


def transcribe(audio_path: str, language: str | None = None) -> dict:
    api_key = os.getenv("SARVAM_API_KEY")
    if not api_key:
        raise RuntimeError("SARVAM_API_KEY missing in environment")

    lang = _DEFAULT_LANG if language is None else language

    headers = {"api-subscription-key": api_key}
    data = {"model": _MODEL_NAME, "language_code": lang}

    t0 = time.perf_counter()
    response = _post_with_retry(headers, data, audio_path)
    latency = time.perf_counter() - t0

    response.raise_for_status()
    body = response.json()

    return {
        "text": body.get("transcript", ""),
        "latency_s": latency,
        "model": MODEL_LABEL,
        "language": body.get("language_code", lang),
        "raw": body,
    }


if __name__ == "__main__":
    import sys
    audio = sys.argv[1] if len(sys.argv) > 1 else str(
        Path(__file__).resolve().parent.parent / "audio" / "01_bellandur_streetvoice_hindi.wav"
    )
    result = transcribe(audio)
    print(f"Model:    {result['model']}")
    print(f"Latency:  {result['latency_s']:.2f}s")
    print(f"Detected: {result['language']}")
    print(f"Text:     {result['text']}")
