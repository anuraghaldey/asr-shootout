"""Merge laptop (Deepgram+Sarvam) and Colab (Whisper+IndicWav2Vec) transcripts
into one master CSV, then re-score every row with the improved normalizer.

Re-running this does NOT hit any API — it only re-reads the saved transcripts
and recomputes metrics. Safe to iterate on normalize.py and rerun.

Outputs:
  results/master_transcripts.csv  (one row per audio-model pair)
  results/master_metrics.csv      (per-model summary)
"""
from __future__ import annotations
import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from metrics import (
    compute_wer,
    compute_cer,
    entity_exact_match,
    entity_fuzzy_match,
    entity_fuzzy_score,
)

ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = ROOT / "results"
LOCAL_CSV = RESULTS_DIR / "transcripts.csv"
COLAB_CSV = RESULTS_DIR / "colab_transcripts.csv"
MASTER_TRANSCRIPTS = RESULTS_DIR / "master_transcripts.csv"
MASTER_METRICS = RESULTS_DIR / "master_metrics.csv"


def rescore(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["hypothesis"] = df["hypothesis"].fillna("").astype(str)
    df["reference"] = df["reference"].fillna("").astype(str)

    df["wer"] = df.apply(lambda r: compute_wer(r["reference"], r["hypothesis"]), axis=1)
    df["cer"] = df.apply(lambda r: compute_cer(r["reference"], r["hypothesis"]), axis=1)
    df["entity_exact"] = df.apply(lambda r: entity_exact_match(r["locality"], r["hypothesis"]), axis=1)
    df["entity_fuzzy"] = df.apply(lambda r: entity_fuzzy_match(r["locality"], r["hypothesis"]), axis=1)
    df["entity_score"] = df.apply(lambda r: entity_fuzzy_score(r["locality"], r["hypothesis"]), axis=1)
    return df


def main():
    if not LOCAL_CSV.exists():
        raise SystemExit(f"Missing {LOCAL_CSV}")
    if not COLAB_CSV.exists():
        raise SystemExit(f"Missing {COLAB_CSV}")

    local = pd.read_csv(LOCAL_CSV)
    colab = pd.read_csv(COLAB_CSV)
    print(f"Local rows:  {len(local)}  (models: {sorted(local['model'].unique())})")
    print(f"Colab rows:  {len(colab)}  (models: {sorted(colab['model'].unique())})")

    combined = pd.concat([local, colab], ignore_index=True)
    print(f"\nCombined:    {len(combined)} rows across {combined['model'].nunique()} models")

    rescored = rescore(combined)
    rescored.to_csv(MASTER_TRANSCRIPTS, index=False, encoding="utf-8")
    print(f"\nWrote {MASTER_TRANSCRIPTS}")

    summary = rescored.groupby("model").agg(
        n=("filename", "count"),
        mean_wer=("wer", "mean"),
        mean_cer=("cer", "mean"),
        entity_exact_pct=("entity_exact", lambda s: 100 * s.sum() / len(s)),
        entity_fuzzy_pct=("entity_fuzzy", lambda s: 100 * s.sum() / len(s)),
        mean_entity_score=("entity_score", "mean"),
        mean_latency_s=("latency_s", "mean"),
    ).round(2)
    summary = summary.sort_values("entity_fuzzy_pct", ascending=False)
    summary.to_csv(MASTER_METRICS, encoding="utf-8")
    print(f"Wrote {MASTER_METRICS}")
    print("\n=== Master Summary (sorted by entity_fuzzy_pct) ===")
    print(summary)


if __name__ == "__main__":
    main()
