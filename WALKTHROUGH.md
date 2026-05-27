# 10-Minute Walkthrough — Speaker Notes

This is what you actually say during the presentation. Time-budgeted. Practice once out loud, time yourself, trim where needed.

---

## Min 0:00–1:00 — Context (don't skip)

> "The task was to benchmark ASR for the platform — Hindi/Hinglish phone audio, locality names as the critical entity. I'm going to frame this differently from a normal transcription benchmark: this is entity extraction disguised as ASR. The locality is the only token in the utterance that actually matters downstream."

**Why say this:** Sets up your headline metric (entity match, not WER). If you start with WER you've lost.

---

## Min 1:00–2:30 — Setup

> "20 recordings, 18 unique localities, 7 audio conditions — quiet, streetvoice, phone, wind, whispered, background talks, far-from-mic. Hindi and Hinglish split 13/7. Everything is phone-mic recorded with natural fillers, stutters, code-switching — not a clean script reading.
>
> Four models, chosen as a 2×2 grid: API vs open-source, multilingual vs India-specific. Deepgram and Sarvam on the API side, Whisper-large-v3 and AI4Bharat IndicWav2Vec on open-source. APIs ran from my laptop; open-source ran on Colab T4.
>
> Headline metric is entity fuzzy match at threshold 85 on rapidfuzz partial_ratio, after Devanagari-to-Latin transliteration. WER is reported but it's misleading because my ground truth keeps the disfluencies — models clean them up and get penalized."

**If they push back on metric choice:** "I also report exact match, fuzzy at 60/70/75/95, and raw scores. The 85 threshold is defensible but tight. At 70 the rankings hold."

---

## Min 2:30–5:00 — Results (the meat)

Pull up `results/plots/headline.png` if screen-sharing.

> "Deepgram wins. Best exact match at 25%, ties Sarvam on strict fuzzy at 40%. Wins 14 of 20 locality clips outright. WER 0.82 — best among the four.
>
> Whisper's WER is 1.45 — more errors than reference words. That's hallucination, not lost content; Whisper captures the locality and invents filler around it. For entity extraction that's fine; for full transcripts it's not.
>
> IndicWav2Vec is the fastest at 1.4 seconds but loses on accuracy — 5% strict entity match. India-specific does not mean better; model size matters more, and this is a 95M-parameter model.
>
> But the aggregate isn't the interesting story. Look at conditions."

Pull up `results/plots/locality_heatmap.png` or `by_condition` table.

> "Deepgram dominates 5 of 7 conditions but collapses in two: phone and wind. In wind, Deepgram's mean score is 39 — it returned outright `nan` on two clips. Whisper handles wind better, at 72.
>
> Phone is more surprising. Whisper scores 92 on the phone clip versus Deepgram's 58. Whisper trains heavily on YouTube including phone interviews; it's *tuned* for that audio profile. That's a counterintuitive finding — the general-purpose multilingual model beats the India-specific models on the noisiest channel."

---

## Min 5:00–7:00 — Failure Analysis (concrete examples)

Have these four ready to pull up in `results/master_transcripts.csv`:

> "Four failures explain the recommendation.
>
> **One.** File 11, Rajajinagar in wind. Deepgram heard `आदर्शी नगर` — Adarshi Nagar — a *different* Bangalore neighborhood. Sarvam got it right. This is where India-specific tuning matters: when you have to disambiguate between two plausible Indic places.
>
> **Two.** File 14, Hebbal in wind. Sarvam heard `मैं टेबल में रहता हूँ` — 'I live in *Table*'. Deepgram returned nothing. Only Whisper got it. Short proper nouns die first in wind.
>
> **Three.** File 19, Whitefield in heavy wind. Deepgram, Sarvam, IndicWav2Vec all returned empty. Even Whisper only scored 40. **No model handles heavy wind.** Production needs to detect this acoustic condition and trigger a fallback flow.
>
> **Four.** File 16, Electronic City. Deepgram heard `इलेक्ट्रोमिक` — 'electromic' — a single phoneme substitution. Sarvam got it perfectly. For English-rooted localities spoken in Hindi, Deepgram fumbles and Sarvam shines. This is the inverse of failure #1 and the reason Sarvam isn't redundant."

---

## Min 7:00–8:30 — Recommendation

> "**Primary: Deepgram nova-3.** Best on aggregate, best on streetvoice which is 50% of our recording mix. 2.7 seconds latency, mature API.
>
> **Fallback: Whisper-large-v3** for wind-band-heavy audio and detected phone calls. Self-host on T4 GPU or use Hugging Face Inference at $0.0036/min.
>
> **Backup API: Sarvam** if India data residency or cost dominate. It wins on Indic-name disambiguation.
>
> **Drop: IndicWav2Vec-Hindi.** Fast but loses on accuracy. Reconsider when the 600M Conformer model is tested.
>
> **And — non-negotiable — the platform needs a confirmation UX.** The ensemble ceiling is 55%: even with all four models voting, only 11 of 20 clips passed strict fuzzy. That means 45% of candidate locality utterances will need a confirmation flow regardless of which model we pick. The model choice changes how often we hit the fallback UX. It does not remove the need."

---

## Min 8:30–10:00 — Limitations + Q&A buffer

> "Three honest limits.
>
> One, n=20 and a single speaker — me. A real benchmark needs ≥3 speakers across age, gender, and region.
>
> Two, I substituted IndicWav2Vec for IndicConformer because NeMo install was fragile on Colab. That understates AI4Bharat's actual ceiling — Conformer-600M might change the open-source story.
>
> Three, I didn't test Deepgram's `keyterm` keyword boosting. Passing the 30 locality names as hints should significantly improve entity capture. That's the obvious next experiment.
>
> Happy to take questions."

---

## Likely Questions — Prepared Answers

**"Why fuzzy match at 85 and not exact?"**
> "Exact match is artificially low because models output Devanagari and my ground truth is in Latin. The transliteration is lossy in both directions. I report exact, fuzzy at multiple thresholds, and raw scores so the choice is auditable. At threshold 70 the rankings hold but absolute numbers improve."

**"Why isn't Sarvam the winner if it's India-specific?"**
> "It ties Deepgram on strict fuzzy at 40% but loses on exact match by 15 points. Deepgram's transliterations are cleaner; Sarvam adds more diacritics. Where Sarvam wins specifically is Indic-name disambiguation — Rajajinagar didn't become Adarshi Nagar."

**"What about Google STT or Azure?"**
> "Time-boxed at four models. Google STT would have rounded out the API multilingual category; that's the obvious extension. My hypothesis is it lands close to Deepgram, with Deepgram winning on the keyword-boost feature."

**"How does this hold up with multiple speakers?"**
> "I can't claim from this dataset. Single-speaker limits external validity. But the failure modes — wind, phone, English-rooted localities — are acoustic and lexical, not speaker-specific. The directional findings should generalize; the absolute numbers won't."

**"Why didn't you fine-tune anything?"**
> "5-day window, 20-sample dataset, the assignment was benchmark not build. Fine-tuning on 20 clips would overfit and tell us nothing about production. The honest experiment is: pick the best off-the-shelf model and design the UX around its failure modes."

**"Cost at production scale?"**
> "Deepgram nova-3 is ~$0.0043 per 60-second clip — so 1000 calls is about $4.30. If we route 20% of audio to the Whisper fallback via Hugging Face Inference at $0.0036/min, blended cost is ~$0.004/clip. At 10,000 candidate calls per day that's $40/day, $1200/month. Self-hosting Whisper on a T4 instance is ~$170/month and breaks even at ~430 calls/day."
