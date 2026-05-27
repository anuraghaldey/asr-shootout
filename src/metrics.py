"""Metrics for ASR benchmarking.

Computes WER, CER, exact entity match, fuzzy entity match. Entity here
means the locality name that should appear in the transcript.
"""
from jiwer import wer, cer
from rapidfuzz import fuzz
from normalize import normalize_for_comparison


def compute_wer(reference: str, hypothesis: str) -> float:
    ref = normalize_for_comparison(reference)
    hyp = normalize_for_comparison(hypothesis)
    if not ref:
        return 0.0
    return wer(ref, hyp)


def compute_cer(reference: str, hypothesis: str) -> float:
    ref = normalize_for_comparison(reference)
    hyp = normalize_for_comparison(hypothesis)
    if not ref:
        return 0.0
    return cer(ref, hyp)


def entity_exact_match(locality: str, hypothesis: str) -> bool:
    loc = normalize_for_comparison(locality).replace(" ", "")
    hyp = normalize_for_comparison(hypothesis).replace(" ", "")
    return loc in hyp


def entity_fuzzy_match(locality: str, hypothesis: str, threshold: int = 85) -> bool:
    loc = normalize_for_comparison(locality)
    hyp = normalize_for_comparison(hypothesis)
    score = fuzz.partial_ratio(loc, hyp)
    return score >= threshold


def entity_fuzzy_score(locality: str, hypothesis: str) -> int:
    loc = normalize_for_comparison(locality)
    hyp = normalize_for_comparison(hypothesis)
    return fuzz.partial_ratio(loc, hyp)
