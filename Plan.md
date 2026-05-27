# ASR Shootout — Project Plan

Working notes I wrote before starting. Kept here as the audit trail of decisions.

---

## Locked decisions

| Decision | Choice |
|---|---|
| Recordings | 20 (per the brief) |
| Baseline | Deepgram nova-3 (required) |
| Additional models | Sarvam saarika v2.5, Whisper-large-v3, AI4Bharat IndicWav2Vec-Hindi |
| Headline metric | Entity fuzzy match (WER + CER as supporting) |
| Compute | Laptop for APIs; Colab T4 (free) for open-source |
| Language for recordings | Mix of Hindi + Hinglish (most realistic for the platform's users) |

### Why these models — a 2×2 grid

|  | Multilingual | India-specific |
|---|---|---|
| **API** | Deepgram nova-3 | Sarvam saarika v2.5 |
| **Open source** | Whisper-large-v3 | AI4Bharat IndicWav2Vec-Hindi |

This is the smallest model set that lets me draw a real conclusion about (a) is paying for India-specific worth it, and (b) is open-source competitive with the APIs.

### Why these metrics

- **WER** — standard but misleading here (ground truth keeps disfluencies)
- **CER** — better than WER for transliteration mismatches
- **Entity exact + fuzzy match** — the headline; this is what production actually cares about
- **Entity fuzzy score** (0-100) — kept so the threshold choice is auditable
- **Latency** — first-byte + total response time
- **Cost** — extrapolated from each provider's pricing page

The expected story: best-WER model is not the best-entity model. That is the "surprising insight" worth reporting.

---

## Step-by-step plan

### Step 1 — Confirm scope
Lock the decisions above. Pick 20 of the 30 listed localities (the brief says "20 audio samples" but lists 30 names, so I picked the 20 most varied).

### Step 2 — Project skeleton
```
ASR(Automatic Speech Recognition)/
├── audio/                        # filled by me
├── ground_truth.csv              # 20 rows, full_sentence to be filled
├── src/
│   ├── transcribe_deepgram.py
│   ├── transcribe_sarvam.py
│   ├── transcribe_whisper.py
│   ├── transcribe_indic.py
│   ├── metrics.py
│   ├── normalize.py
│   ├── run_benchmark.py
│   ├── merge_and_rescore.py
│   ├── analyze.py
│   ├── convert_audio.py
│   └── package_for_colab.py
├── notebooks/
│   └── colab_open_source.ipynb
├── results/
├── requirements.txt
├── .env.example
└── report.md / report.docx
```

### Step 3 — API signups
- Deepgram (free $200 credit)
- Sarvam AI (free tier)
- Hugging Face access token (for IndicWav2Vec model download)
- Google Colab (free T4 GPU)

### Step 4 — Record 20 audio samples (target ~1 hour)

Phone mic, not laptop. One natural Hinglish/Hindi sentence per locality. Vary conditions.

#### Recording matrix (assignment of localities to conditions)

| # | Locality | Condition |
|---|---|---|
| 1 | Bellandur | streetvoice |
| 2 | Marathahalli | streetvoice |
| 3 | BTM Layout | streetvoice |
| 4 | Hesaraghatta | phone |
| 5 | Indiranagar | streetvoice |
| 6 | Koramangala | streetvoice |
| 7 | KR Puram | normalroom |
| 8 | Majestic | streetvoice |
| 9 | Marathahalli | wind |
| 10 | Peenya | streetvoice |
| 11 | Rajajinagar | wind |
| 12 | Sarjapur | backgroundtalks |
| 13 | Silk Board | room (slightly whispered) |
| 14 | Hebbal | wind |
| 15 | Thanisandra | streetvoice |
| 16 | Electronic City | streetvoice |
| 17 | HSR Layout | streetvoice |
| 18 | Whitefield | streetvoice, far from mic |
| 19 | Whitefield | wind |
| 20 | Yeshwanthpur | streetvoice |

Naming convention: `NN_locality_condition_language.wav`
Example: `01_bellandur_streetvoice_hindi.wav`

### Step 5 — Fill ground truth
For each clip, type word-for-word what I actually said. Keep fillers, pauses (`..`), and disfluencies — those are part of the test.

### Step 6 — Build the benchmark pipeline
- API transcribers (Deepgram + Sarvam) — laptop, with retry-on-429 for Sarvam free tier
- Metric calculators (WER, CER, entity matchers)
- Normalization (lowercase, Devanagari→Latin transliteration with ITRANS, collapse double vowels)
- Orchestrator (`run_benchmark.py`)
- Colab notebook for Whisper + IndicWav2Vec

### Step 7 — Run
- Laptop: `python src/run_benchmark.py --models deepgram,sarvam`
- Colab: upload zip, run notebook, download `colab_transcripts.csv`
- Merge: `python src/merge_and_rescore.py` → master_transcripts.csv

### Step 8 — Analyze
- Per-condition breakdown
- Per-locality winners
- Plots (headline bars, threshold curve, locality heatmap)
- Identify 4-5 concrete failure examples for the report

### Step 9 — Report (3 pages max)
1. TL;DR + recommendation
2. Method
3. Results (tables + charts)
4. Failure analysis
5. Beyond accuracy (latency, cost)
6. Limitations + final recommendation

### Step 10 — Walkthrough prep
2-page speaker notes, time-budgeted by minute. Practice once aloud.

---

## Time budget

| Day | Focus |
|---|---|
| Day 1 | Skeleton + API signups + record all 20 + ground truth |
| Day 2 | API transcribers + metrics module + first benchmark run |
| Day 3 | Colab notebook for open-source models + full Colab run |
| Day 4 | Failure analysis, plots, qualitative examples |
| Day 5 | Report + walkthrough prep |

---

## Risks and contingencies

- **If IndicConformer doesn't run on Colab** → fall back to IndicWav2Vec-Hindi (same lineage, easier install). Flag this honestly in the report's limitations section.
- **If a model is gated** → accept the gating on Hugging Face, or pick a non-gated alternative and document it.
- **If Sarvam free tier rate-limits in batch** → add exponential backoff retry. Already happened (hit 429 at clip 11/20); retry logic fixed it.
- **If Deepgram outputs Devanagari instead of expected Latin** → improve transliteration in normalize.py (post-process ITRANS to collapse double vowels). This affected first-pass entity_exact scores; re-scoring with improved normalization recovered most of the gap.

---

## What "win" looks like

A strong submission has:
- Recordings that feel real (varied conditions, natural speech)
- Deepgram + 2 more models with a justification for each pick
- Multiple metrics beyond WER
- At least one surprising insight from the data
- Honest acknowledgement of limitations
- Code that runs without hand-holding
- A concise, opinionated report that tells the team what to do

I'm building toward all of these.
