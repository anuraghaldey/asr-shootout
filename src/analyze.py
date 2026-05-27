"""Failure analysis + plots for the ASR shootout.

Reads results/master_transcripts.csv (must exist - run merge_and_rescore first)
and produces:
  - results/by_condition.csv         per-condition entity-match rates
  - results/by_locality.csv          per-locality outcomes (which name breaks which model)
  - results/winner_by_locality.csv   which model wins each locality
  - results/threshold_table.csv      entity_fuzzy_pct at multiple thresholds (60/70/75/85)
  - results/plots/*.png              charts ready to drop into report.md
"""
from __future__ import annotations
import sys
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
PLOTS = RESULTS / "plots"
PLOTS.mkdir(exist_ok=True)
MASTER = RESULTS / "master_transcripts.csv"

MODEL_ORDER = [
    "deepgram-nova-3",
    "sarvam-saarika:v2.5",
    "whisper-large-v3",
    "ai4bharat-indicwav2vec-hindi",
]


def threshold_table(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for model, sub in df.groupby("model"):
        row = {"model": model}
        for t in (60, 70, 75, 85, 95):
            row[f"fuzzy>={t}"] = round(100 * (sub["entity_score"] >= t).sum() / len(sub), 1)
        row["exact"] = round(100 * sub["entity_exact"].sum() / len(sub), 1)
        rows.append(row)
    out = pd.DataFrame(rows).set_index("model").reindex(MODEL_ORDER)
    return out


def by_condition(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby(["condition", "model"]).agg(
        n=("filename", "count"),
        mean_score=("entity_score", "mean"),
        fuzzy85_pct=("entity_fuzzy", lambda s: 100 * s.sum() / len(s)),
    ).round(1).reset_index()
    return g


def by_locality(df: pd.DataFrame) -> pd.DataFrame:
    """One row per (locality, file) showing each model's entity_score."""
    return df.pivot_table(
        index=["filename", "locality", "condition"],
        columns="model",
        values="entity_score",
        aggfunc="first",
    ).round(1).reindex(columns=MODEL_ORDER)


def winner_by_locality(df: pd.DataFrame) -> pd.DataFrame:
    piv = df.pivot_table(
        index=["filename", "locality"],
        columns="model",
        values="entity_score",
        aggfunc="first",
    ).reindex(columns=MODEL_ORDER)
    # compute numeric aggregates BEFORE adding the string 'winner' column
    best_score = piv.max(axis=1)
    winner = piv.idxmax(axis=1)
    any_at_85 = (piv >= 85).any(axis=1)
    piv["best_score"] = best_score
    piv["winner"] = winner
    piv["any_at_85"] = any_at_85
    return piv


def plot_threshold_curve(df: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(8, 5))
    thresholds = list(range(50, 101, 5))
    for model in MODEL_ORDER:
        sub = df[df["model"] == model]
        rates = [100 * (sub["entity_score"] >= t).sum() / len(sub) for t in thresholds]
        ax.plot(thresholds, rates, marker="o", label=model)
    ax.set_xlabel("Fuzzy match threshold")
    ax.set_ylabel("Entity match %")
    ax.set_title("Entity capture rate vs threshold")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(PLOTS / "threshold_curve.png", dpi=120)
    plt.close(fig)


def plot_headline_bars(df: pd.DataFrame) -> None:
    summary = df.groupby("model").agg(
        exact=("entity_exact", lambda s: 100 * s.sum() / len(s)),
        fuzzy85=("entity_fuzzy", lambda s: 100 * s.sum() / len(s)),
        latency=("latency_s", "mean"),
    ).reindex(MODEL_ORDER)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    axes[0].bar(summary.index, summary["fuzzy85"], color="#4c78a8")
    axes[0].set_title("Entity capture (fuzzy >= 85)")
    axes[0].set_ylabel("% of 20 clips")
    axes[0].set_ylim(0, 100)
    for i, v in enumerate(summary["fuzzy85"]):
        axes[0].text(i, v + 1, f"{v:.0f}%", ha="center", fontsize=9)

    axes[1].bar(summary.index, summary["latency"], color="#f58518")
    axes[1].set_title("Mean per-clip latency (s)")
    axes[1].set_ylabel("seconds")
    for i, v in enumerate(summary["latency"]):
        axes[1].text(i, v + 0.05, f"{v:.2f}s", ha="center", fontsize=9)

    for ax in axes:
        ax.tick_params(axis="x", labelrotation=20, labelsize=8)
    fig.tight_layout()
    fig.savefig(PLOTS / "headline.png", dpi=120)
    plt.close(fig)


def plot_per_locality_heatmap(df: pd.DataFrame) -> None:
    piv = df.pivot_table(index="locality", columns="model", values="entity_score", aggfunc="mean")
    piv = piv.reindex(columns=MODEL_ORDER)
    fig, ax = plt.subplots(figsize=(8, 7))
    im = ax.imshow(piv.values, cmap="RdYlGn", vmin=0, vmax=100, aspect="auto")
    ax.set_xticks(range(len(piv.columns)))
    ax.set_xticklabels(piv.columns, rotation=30, ha="right", fontsize=8)
    ax.set_yticks(range(len(piv.index)))
    ax.set_yticklabels(piv.index, fontsize=8)
    for i in range(piv.shape[0]):
        for j in range(piv.shape[1]):
            v = piv.values[i, j]
            ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=7,
                    color="white" if v < 40 or v > 80 else "black")
    ax.set_title("Entity score by locality x model")
    fig.colorbar(im, ax=ax, label="fuzzy score")
    fig.tight_layout()
    fig.savefig(PLOTS / "locality_heatmap.png", dpi=120)
    plt.close(fig)


def main():
    if not MASTER.exists():
        raise SystemExit(f"Missing {MASTER} - run merge_and_rescore.py first")
    df = pd.read_csv(MASTER)
    print(f"Loaded {len(df)} rows ({df['model'].nunique()} models x {df['filename'].nunique()} files)\n")

    print("=== Threshold table (% of clips where model captured locality at each fuzzy threshold) ===")
    tt = threshold_table(df)
    tt.to_csv(RESULTS / "threshold_table.csv")
    print(tt.to_string())
    print()

    bc = by_condition(df)
    bc.to_csv(RESULTS / "by_condition.csv", index=False)
    print("=== By condition (mean entity_score per model) ===")
    pivot_bc = df.groupby(["condition", "model"])["entity_score"].mean().unstack("model").round(1).reindex(columns=MODEL_ORDER)
    print(pivot_bc.to_string())
    print()

    bl = by_locality(df)
    bl.to_csv(RESULTS / "by_locality.csv")

    wb = winner_by_locality(df)
    wb.to_csv(RESULTS / "winner_by_locality.csv")
    print("=== Winners per locality (no ties shown) ===")
    print(wb[["winner", "best_score", "any_at_85"]].to_string())
    print()
    print("Winner counts:")
    print(wb["winner"].value_counts().to_string())
    print()
    print(f"At least one model passed fuzzy>=85 on: {wb['any_at_85'].sum()}/{len(wb)} clips")

    plot_threshold_curve(df)
    plot_headline_bars(df)
    plot_per_locality_heatmap(df)
    print(f"\nPlots written to {PLOTS}")


if __name__ == "__main__":
    main()
