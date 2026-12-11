"""What is in a cell: Unicode Nepali, Preeti, romanized Nepali, English, or a mix? And fix it."""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field

from . import _lexicon as lex
from ._normalize import normalize
from ._preeti import preeti_to_unicode
from ._roman import LOAN, POST, SHORT, _expand, roman_to_unicode

_DEV = re.compile(r"[ऀ-ॿ]")
_LAT = re.compile(r"[A-Za-z]")
_WORD_LAT = re.compile(r"[A-Za-z]+")
# Preeti text uses punctuation keys inside words: g]kfn, x'G5, sfo{
_PREETI_INNER = re.compile(r"[A-Za-z0-9][\]\['\";:{}|\\/?][A-Za-z0-9]|[A-Za-z][\]'\"{}]")
ENGLISH = set("""a about after all also am an and any are as at be because been but by can could day did do does
for from get go good got had has have he her here him his how i if in into is it its just know like make me more
my new no not now of on one only or other our out people said say see she so some than that the their them then
there these they this time to two up us use very was way we well were what when which who will with would year
you your thanks thank hello hi please yes ok okay sorry love great nice today tomorrow work home school office
""".split())

KINDS = ("unicode", "preeti", "roman", "english", "mixed", "number", "empty")


def _hit_rate(words: list[str]) -> float:
    words = [w for w in words if len(w) >= 2]
    if not words:
        return 0.0
    return sum(lex.is_word(w) for w in words) / len(words)


def _roman_rate(words: list[str]) -> float:
    words = [w.lower() for w in words if len(w) >= 2]
    if not words:
        return 0.0
    hits = 0
    for w in words:
        if w in LOAN or w in POST or w in SHORT:
            hits += 1
        elif any(lex.is_word(c) for c in _expand(w)):
            hits += 1
    return hits / len(words)


def detect(text) -> str:
    """One of: "unicode", "preeti", "roman", "english", "mixed", "number", "empty".

    >>> detect("नेपाल"), detect("g]kfn"), detect("mero ghar"), detect("my house")
    ('unicode', 'preeti', 'roman', 'english')
    """
    if not isinstance(text, str) or not text.strip():
        return "empty"
    dev = len(_DEV.findall(text))
    lat = len(_LAT.findall(text))
    if dev == 0 and lat == 0:
        return "number" if re.search(r"\d", text) else "empty"
    if dev >= lat:
        return "mixed" if lat >= 3 and lat >= 0.25 * (dev + lat) else "unicode"
    if dev > 0 and dev >= 0.25 * (dev + lat):
        return "mixed"
    latin_words = _WORD_LAT.findall(text)
    lower = [w.lower() for w in latin_words]
    eng = sum(w in ENGLISH for w in lower) / max(len(lower), 1)
    preeti_words = preeti_to_unicode(text).split()
    p_rate = _hit_rate([re.sub(r"[^ऀ-ॿ]", "", w) for w in preeti_words])
    if _PREETI_INNER.search(text):
        p_rate += 0.25
    r_rate = _roman_rate(latin_words) if eng < 0.5 else 0.0
    if p_rate >= 0.5 and p_rate >= r_rate:
        return "preeti"
    if eng >= 0.34 and eng >= r_rate - 0.2:
        return "english"
    if r_rate >= 0.5:
        return "roman"
    return "english" if eng > 0 else ("preeti" if p_rate > r_rate else "roman")


@dataclass
class Fixed:
    """What fix() did to one value."""
    original: object
    text: object
    kind: str
    changes: list = field(default_factory=list)

    @property
    def changed(self) -> bool:
        return self.text is not self.original and self.text != self.original


def _fix_one(text, *, roman: bool, preeti: bool, digits, keep) -> Fixed:
    kind = detect(text)
    if kind in ("empty", "number") and not (kind == "number" and digits):
        return Fixed(text, text, kind)
    out = text
    changes = []
    if kind == "preeti" and preeti:
        out = preeti_to_unicode(out)
        changes.append("Preeti font text converted to Unicode")
    elif kind == "roman" and roman:
        out = roman_to_unicode(out, keep=keep)
        changes.append("romanized Nepali written in Devanagari")
    norm = normalize(out, digits=digits)
    if norm != out and kind not in ("english",):
        changes.append("Unicode repaired (vowel signs, spaces, danda or digits)")
        out = norm
    elif kind == "english" and digits:
        out = normalize(out, digits=digits, danda=False)
    return Fixed(text, out, kind, changes)


def fix(data, *, roman: bool = True, preeti: bool = True, digits: str | None = None, keep=(), explain: bool = False):
    """Make Nepali text clean, searchable Unicode, whatever it was typed in.

    Works on a string, a list, a pandas Series or a DataFrame (every text column). Preeti text is converted,
    romanized Nepali is written in Devanagari (``roman=False`` to leave it), broken vowel signs and spacing
    are repaired, and ``digits="western"`` or ``"devanagari"`` makes all digits one kind. English text is left
    alone. With ``explain=True`` a string gives a ``Fixed`` record and a Series gives a table of changes.

    >>> fix("g]kfn")
    'नेपाल'
    >>> fix("mero ghar kathmandu ma cha")
    'मेरो घर काठमाडौंमा छ'
    """
    kw = dict(roman=roman, preeti=preeti, digits=digits, keep=tuple(keep))
    try:
        import pandas as pd
    except ImportError:                                    # pragma: no cover
        pd = None
    if pd is not None and isinstance(data, pd.DataFrame):
        out = data.copy()
        for c in out.columns:
            if out[c].dtype == object or pd.api.types.is_string_dtype(out[c]):
                out[c] = fix(out[c], **kw)
        return out
    if pd is not None and isinstance(data, pd.Series):
        cache: dict = {}
        recs = []
        for v in data.tolist():
            key = v if isinstance(v, str) else None
            if key is not None and key in cache:
                recs.append(cache[key])
                continue
            r = _fix_one(v, **kw) if isinstance(v, str) else Fixed(v, v, "empty")
            if key is not None:
                cache[key] = r
            recs.append(r)
        if explain:
            return pd.DataFrame({"original": [r.original for r in recs], "fixed": [r.text for r in recs],
                                 "kind": [r.kind for r in recs],
                                 "changes": ["; ".join(r.changes) for r in recs]}, index=data.index)
        return pd.Series([r.text for r in recs], index=data.index, name=data.name, dtype=data.dtype
                         if data.dtype != object else object)
    if isinstance(data, (list, tuple)):
        res = [fix(v, **kw, explain=explain) for v in data]
        return type(data)(res) if isinstance(data, tuple) else res
    if not isinstance(data, str):
        return data
    r = _fix_one(data, **kw)
    return r if explain else r.text


def audit(data) -> dict:
    """Count what a column holds: how many cells are Unicode, Preeti, romanized, English, mixed or empty, and how
    many fix() would change. Returns a dict with counts and a few examples of each kind."""
    values = list(data.tolist() if hasattr(data, "tolist") else data)
    kinds = Counter()
    examples: dict[str, list] = {}
    changed = 0
    for v in values:
        r = _fix_one(v, roman=True, preeti=True, digits=None, keep=()) if isinstance(v, str) else Fixed(v, v, "empty")
        kinds[r.kind] += 1
        if r.changed:
            changed += 1
            ex = examples.setdefault(r.kind, [])
            if len(ex) < 3:
                ex.append((v, r.text))
    return {"cells": len(values), "kinds": dict(kinds.most_common()), "would_change": changed, "examples": examples}
