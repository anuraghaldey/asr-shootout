"""Text normalization for ASR outputs and ground-truth references.

Used before computing WER/CER and entity matching so transliteration and
punctuation differences do not unfairly penalize models.

The transliteration cleanup is important: ITRANS output from Devanagari uses
double letters (aa, ii), retroflex caps (T, D, N), and anusvara markers (M),
none of which a Latin-typed reference like 'Bellandur' contains. Without
cleanup, fuzzy matching scores ~70-77 (under the 85 threshold) for cases
where the model actually got the locality right.
"""
import re
import unicodedata


def basic_normalize(text: str) -> str:
    if text is None:
        return ""
    text = unicodedata.normalize("NFKC", str(text))
    text = text.lower()
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _collapse_itrans(text: str) -> str:
    """Post-process ITRANS-style transliteration to a Latin form closer to
    how Hindi/Hinglish speakers spell English-rooted words informally."""
    text = text.lower()
    # collapse long vowels: aa->a, ii->i, uu->u, oo->u (most Indic 'oo' phones map to 'u' in informal Latin)
    text = re.sub(r"a+", "a", text)
    text = re.sub(r"i+", "i", text)
    text = re.sub(r"u+", "u", text)
    text = re.sub(r"o+", "o", text)
    text = re.sub(r"e+", "e", text)
    # strip itrans anusvara/visarga markers
    text = text.replace(".n", "n").replace(".m", "m").replace(".h", "")
    # collapse h-runs (aspirated markers): bh -> b? leave alone; just collapse 'hh'
    text = re.sub(r"h+", "h", text)
    return text


def devanagari_to_latin(text: str) -> str:
    """Best-effort Devanagari -> simplified Latin via indic_transliteration."""
    if text is None:
        return ""
    try:
        from indic_transliteration import sanscript
        from indic_transliteration.sanscript import transliterate
        out = transliterate(str(text), sanscript.DEVANAGARI, sanscript.ITRANS)
        return _collapse_itrans(out)
    except Exception:
        return str(text)


def normalize_for_comparison(text: str) -> str:
    return basic_normalize(devanagari_to_latin(text))


def normalize_entity(text: str) -> str:
    """Same as normalize_for_comparison but also strips spaces — used so
    'Electronic City' and 'electroniccity' compare equal after normalization."""
    s = normalize_for_comparison(text)
    return s.replace(" ", "")
