"""
Language Detector for English, Telugu Unicode, Romanized Telugu (Tenglish), and Code-Mixed text.
"""
import re
from typing import Dict, Any

TELUGU_UNICODE_RE = re.compile(r"[\u0C00-\u0C7F]")

ROMANIZED_TELUGU_MARKERS = {
    "lo", "ki", "nundi", "valla", "chala", "undi", "unnayi", "unnaru",
    "avtundi", "avtunnayi", "vastundi", "vastunnayi", "cheyandi", "cheyali",
    "cheyatledu", "raledu", "ravatledu", "ledu", "levu", "pedda", "kavali",
    "pampandi", "pampinchandi", "mettandi", "pettandi", "ekkuva", "takkva",
    "roju", "nela", "varsham", "neeru", "chetta", "bandi", "guntalu", "guuntalu",
    "teega", "stambham", "kadu", "kosam", "daggara", "pakkana", "meeda",
    "bayataki", "mottam", "mottham", "ibbandi", "pramadam", "ventane",
    "dayachesi", "kudaradu", "teliyadu", "jarugutundi", "tirugutunnaru",
    "padindi", "padipoyindi", "paadై", "karab", "kharab", "godava", "sir",
}


def detect_language(text: str) -> Dict[str, Any]:
    """
    Detect language among:
    - 'te' (Telugu Unicode)
    - 'en' (English)
    - 'te-en' (Romanized Telugu)
    - 'mixed' (Telugu-English code-mixed)
    """
    if not text or not text.strip():
        return {"language": "en", "confidence": 0.5, "telugu_chars": 0, "romanized_hits": 0}

    telugu_chars = len(TELUGU_UNICODE_RE.findall(text))
    total_alpha = sum(1 for c in text if c.isalpha())

    tokens = re.findall(r"[a-zA-Z]+", text.lower())
    romanized_hits = sum(1 for t in tokens if t in ROMANIZED_TELUGU_MARKERS)

    if telugu_chars > 0:
        ratio = telugu_chars / max(total_alpha, 1)
        if ratio >= 0.55 and len(tokens) < 4:
            return {
                "language": "te",
                "confidence": round(min(0.99, 0.70 + ratio * 0.29), 3),
                "telugu_chars": telugu_chars,
                "romanized_hits": romanized_hits,
            }
        return {
            "language": "mixed" if len(tokens) >= 3 else "te",
            "confidence": 0.90,
            "telugu_chars": telugu_chars,
            "romanized_hits": romanized_hits,
        }

    if romanized_hits >= 2:
        eng_ratio = (len(tokens) - romanized_hits) / max(len(tokens), 1)
        lang = "mixed" if eng_ratio > 0.65 and len(tokens) >= 6 else "te-en"
        return {
            "language": lang,
            "confidence": round(min(0.95, 0.65 + 0.08 * romanized_hits), 3),
            "telugu_chars": 0,
            "romanized_hits": romanized_hits,
        }
    elif romanized_hits == 1:
        return {
            "language": "mixed",
            "confidence": 0.72,
            "telugu_chars": 0,
            "romanized_hits": 1,
        }

    return {
        "language": "en",
        "confidence": 0.92,
        "telugu_chars": 0,
        "romanized_hits": 0,
    }
