"""Benchmark orchestrator.

Reads ground_truth.csv, runs the chosen ASR models on each audio file,
computes WER/CER/entity metrics, and writes:
  - results/transcripts.csv  (one row per (audio, model))
  - results/metrics.csv      (per-model summary)

Usage:
  python src/run_benchmark.py --models deepgram
  python src/run_benchmark.py --models deepgram,sarvam
  python src/run_benchmark.py --models all
  python src/run_benchmark.py --models deepgram --files 01,02,03
"""
from __future__ import annotations

import argparse
import json
import sys
import traceback
from pathlib import Path

import pandas as pd
from tqdm import tqdm

sys.path.insert(0, str(Path(__file__).resolve().parent))

import transcribe_deepgram
import transcribe_sarvam
from metrics import (
    compute_wer,
    compute_cer,
    entity_exact_match,
    entity_fuzzy_match,
    entity_fuzzy_score,
)

ROOT = Path(__file__).resolve().parent.parent
AUDIO_DIR = ROOT / "audio"
RESULTS_DIR = ROOT / "results"
GROUND_TRUTH = ROOT / "ground_truth.csv"

MODELS = {
    "deepgram": (transcribe_deepgram.transcribe, transcribe_deepgram.MODEL_LABEL),
    "sarvam":   (transcribe_sarvam.transcribe,   transcribe_sarvam.MODEL_LABEL),
}


def filter_rows(df: pd.DataFrame, only: str | None) -> pd.DataFrame:
    if not only:
        return df
    wanted = {x.strip() for x in only.split(",")}
    return df[df["filename"].str.split("_").str[0].isin(wanted)]


def resolve_models(arg: str) -> list[str]:
    if arg == "all":
        return list(MODELS.keys())
    chosen = [m.strip() for m in arg.split(",")]
    unknown = [m for m in chosen if m not in MODELS]
    if unknown:
        raise SystemExit(f"Unknown model(s): {unknown}. Available: {list(MODELS)}")
    return chosen


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", default="deepgram",
                        help="Comma-separated: deepgram,sarvam or 'all'")
    parser.add_argument("--files", default=None,
                        help="Comma-separated row indices to limit (e.g. 01,02)")
    args = parser.parse_args()

    models = resolve_models(args.models)
    print(f"Running models: {models}")

    df = pd.read_csv(GROUND_TRUTH)
    df = filter_rows(df, args.files)
    print(f"Processing {len(df)} audio files")

    RESULTS_DIR.mkdir(exist_ok=True)
    rows = []

    for _, row in tqdm(list(df.iterrows()), desc="audio"):
        audio_path = AUDIO_DIR / row["filename"]
        if not audio_path.exists():
            print(f"  MISSING: {audio_path}")
            continue

        for model_name in models:
            fn, label = MODELS[model_name]
            try:
                result = fn(str(audio_path))
                hyp = result["text"]
                err = ""
            except Exception as e:
                hyp = ""
                result = {"latency_s": 0, "model": label, "language": "", "raw": {}}
                err = f"{type(e).__name__}: {e}"
                traceback.print_exc()

            ref = row["full_sentence"]
            locality = row["locality"]
            rec = {
                "filename":     row["filename"],
                "locality":     locality,
                "language":     row["language"],
                "condition":    row["condition"],
                "model":        result["model"],
                "reference":    ref,
                "hypothesis":   hyp,
                "wer":          compute_wer(ref, hyp),
                "cer":          compute_cer(ref, hyp),
                "entity_exact": entity_exact_match(locality, hyp),
                "entity_fuzzy": entity_fuzzy_match(locality, hyp),
                "entity_score": entity_fuzzy_score(locality, hyp),
                "latency_s":    result["latency_s"],
                "error":        err,
            }
            rows.append(rec)

    out = pd.DataFrame(rows)
    transcripts_path = RESULTS_DIR / "transcripts.csv"
    out.to_csv(transcripts_path, index=False, encoding="utf-8")
    print(f"\nWrote {transcripts_path} ({len(out)} rows)")

    summary = out.groupby("model").agg(
        n=("filename", "count"),
        mean_wer=("wer", "mean"),
        mean_cer=("cer", "mean"),
        entity_exact_pct=("entity_exact", lambda s: 100 * s.sum() / len(s)),
        entity_fuzzy_pct=("entity_fuzzy", lambda s: 100 * s.sum() / len(s)),
        mean_latency_s=("latency_s", "mean"),
        errors=("error", lambda s: (s != "").sum()),
    ).round(3)
    metrics_path = RESULTS_DIR / "metrics.csv"
    summary.to_csv(metrics_path, encoding="utf-8")
    print(f"Wrote {metrics_path}")
    print("\n=== Summary ===")
    print(summary)


if __name__ == "__main__":
    main()
