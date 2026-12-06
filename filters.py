"""Filtre par mots-clés, repérage de dates, empreinte anti-doublons, traduction optionnelle."""
import hashlib
import re
import unicodedata

KHMER = re.compile(r"[ក-៿]")


def fold(text: str) -> str:
    """Minuscules, accents latins retirés (é -> e). Le khmer est laissé intact."""
    out = []
    for ch in text.lower():
        if ord(ch) < 0x250:
            ch = "".join(c for c in unicodedata.normalize("NFKD", ch) if not unicodedata.combining(c))
        out.append(ch)
    return "".join(out)


def compile_keywords(keywords):
    """Mots latins : mot entier. Khmer (pas d'espaces entre les mots) : simple présence."""
    patterns = []
    for kw in keywords:
        kw = fold(str(kw).strip())
        if not kw:
            continue
        if KHMER.search(kw):
            patterns.append(re.compile(re.escape(kw)))
        else:
            patterns.append(re.compile(r"(?<!\w)" + re.escape(kw) + r"(?!\w)"))
    return patterns


def is_relevant(text: str, source: dict, keyword_patterns) -> bool:
    if not text or len(text.strip()) < int(source.get("min_length", 0)):
        return False
    if source.get("theatre_only"):
        return True
    folded = fold(text)
    return any(p.search(folded) for p in keyword_patterns)


def fingerprint(text: str) -> str:
    """Même annonce relayée par deux sources -> même empreinte (début du texte, sans ponctuation)."""
    folded = fold(text)
    folded = re.sub(r"https?://\S+", " ", folded)
    folded = re.sub(r"[^\wក-៿]+", " ", folded).strip()
    return hashlib.sha1(folded[:150].encode("utf-8")).hexdigest()


_MONTHS = (
    r"jan(?:vier|uary)?|f[eé]v(?:rier)?|feb(?:ruary)?|mars|mar(?:ch)?|avr(?:il)?|apr(?:il)?|mai|may|"
    r"juin|june?|juil(?:let)?|july?|ao[uû]t|aug(?:ust)?|sept?(?:embre|ember)?|oct(?:obre|ober)?|"
    r"nov(?:embre|ember)?|d[eé]c(?:embre|ember)?"
)
DATE_RE = re.compile(
    rf"\b(?:\d{{1,2}}(?:er|st|nd|rd|th)?\s+(?:{_MONTHS})\b(?:\s+\d{{4}})?"
    rf"|(?:{_MONTHS})\s+\d{{1,2}}(?:st|nd|rd|th)?\b(?:,?\s+\d{{4}})?"
    rf"|\d{{1,2}}[/.]\d{{1,2}}(?:[/.]\d{{2,4}})?)",
    re.IGNORECASE,
)
TIME_RE = re.compile(r"\b(?:\d{1,2}[:h]\d{2}|\d{1,2}\s?(?:am|pm)|\d{1,2}h)\b", re.IGNORECASE)


def find_date(text: str):
    """Première date et première heure faciles à repérer, sinon None."""
    d = DATE_RE.search(text or "")
    t = TIME_RE.search(text or "")
    return (d.group(0) if d else None), (t.group(0) if t else None)


def translate(text: str, target: str):
    """Traduction gratuite des annonces en khmer. Renvoie None si inutile ou en cas d'échec."""
    if not target or not KHMER.search(text or ""):
        return None
    from deep_translator import GoogleTranslator, MyMemoryTranslator

    region = {"fr": "fr-FR", "en": "en-GB"}.get(target, target)
    services = [
        lambda: GoogleTranslator(source="auto", target=target).translate(text[:400]),
        # Secours gratuit (environ 5 000 caractères par jour sans compte)
        lambda: MyMemoryTranslator(source="km-KH", target=region).translate(text[:400]),
    ]
    for service in services:
        try:
            result = service()
            if result and result.strip():
                return result
        except Exception as exc:  # le bot ne doit jamais s'arrêter pour une traduction
            print(f"  (traduction : {str(exc)[:80]})")
    return None
