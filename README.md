# ASR Shootout

Benchmark of ASR systems for Indian conversational speech, focused on Bangalore locality name recognition under realistic telephony conditions.

## Structure

```
.
├── audio/                       # 20 .wav recordings (16 kHz mono)
│   └── raw/                     # raw phone files before conversion
├── ground_truth.csv             # filename, locality, full_sentence, language, condition
├── src/
│   ├── convert_audio.py         # phone files -> 16 kHz mono .wav
│   ├── normalize.py             # text normalization for fair comparison
│   ├── metrics.py               # WER, CER, entity match
│   ├── transcribe_deepgram.py
│   ├── transcribe_sarvam.py
│   ├── transcribe_whisper.py    # stub - notebook is canonical
│   ├── transcribe_indic.py      # stub - notebook is canonical
│   ├── run_benchmark.py         # orchestrator (laptop APIs)
│   ├── merge_and_rescore.py     # merge laptop + Colab CSVs, re-score
│   ├── analyze.py               # failure analysis + plots
│   ├── package_for_colab.py     # zip audio + ground truth for upload
│   └── build_report_docx.py     # generate report.docx from analysis
├── notebooks/
│   └── colab_open_source.ipynb  # Whisper + AI4Bharat IndicWav2Vec on T4 GPU
├── results/                     # transcripts, metrics, plots
├── requirements.txt
├── .env.example
├── Plan.md                      # working notes / decisions log
├── report.docx                  # final 3-page report (Word, with embedded plots)
└── WALKTHROUGH.md               # 10-minute walkthrough speaker notes
```

## Setup

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Fill in DEEPGRAM_API_KEY, SARVAM_API_KEY, HUGGINGFACE_TOKEN
```

ffmpeg is also required for `src/convert_audio.py`:
```powershell
winget install ffmpeg
```

## Workflow

1. Record 20 phone audio samples following the matrix in `Plan.md`
2. Drop raw files into `audio/raw/`
3. `python src/convert_audio.py` to produce 16 kHz mono .wav in `audio/`
4. Fill the `full_sentence` column in `ground_truth.csv` with what was actually said
5. `python src/run_benchmark.py --models deepgram,sarvam` (runs on laptop)
6. `python src/package_for_colab.py` to create `colab_upload.zip`
7. Upload to Colab, run `notebooks/colab_open_source.ipynb` end-to-end, download `colab_transcripts.csv` into `results/`
8. `python src/merge_and_rescore.py` to combine and re-score with normalized metrics
9. `python src/analyze.py` to produce per-condition / per-locality breakdowns and plots
10. `python src/build_report_docx.py` to render the Word report

## Outputs

- `results/master_transcripts.csv` — 80 rows, every audio×model pair
- `results/master_metrics.csv` — per-model summary
- `results/by_condition.csv`, `results/by_locality.csv`, `results/winner_by_locality.csv`, `results/threshold_table.csv` — analysis slices
- `results/plots/headline.png`, `threshold_curve.png`, `locality_heatmap.png` — figures embedded in the report
- `report.docx` — the final 3-page deliverable
