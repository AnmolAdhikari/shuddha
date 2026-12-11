"""Nepali numbers: words (एक लाख पच्चीस हजार), lakh/crore grouping (12,34,567) and Devanagari digits."""
from __future__ import annotations

import re

from ._normalize import to_devanagari_digits, to_western_digits

# 1-99 have their own words in Nepali. Spellings follow the Nepali dictionary where usage varies;
# common variants are accepted when reading.
ONES = ("एक दुई तीन चार पाँच छ सात आठ नौ दश एघार बाह्र तेह्र चौध पन्ध्र सोह्र सत्र अठार उन्नाइस बीस "
        "एक्काइस बाइस तेइस चौबीस पच्चीस छब्बीस सत्ताइस अठ्ठाइस उनन्तीस तीस एकतीस बत्तीस तेत्तीस चौंतीस "
        "पैँतीस छत्तीस सैँतीस अठतीस उनन्चालीस चालीस एकचालीस बयालीस त्रिचालीस चवालीस पैँतालीस छयालीस "
        "सतचालीस अठचालीस उनन्चास पचास एकाउन्न बाउन्न त्रिपन्न चवन्न पचपन्न छपन्न सन्ताउन्न अन्ठाउन्न "
        "उनन्साठी साठी एकसट्ठी बैसट्ठी त्रिसट्ठी चौसट्ठी पैँसट्ठी छयसट्ठी सतसट्ठी अठसट्ठी उनन्सत्तरी सत्तरी "
        "एकहत्तर बहत्तर त्रिहत्तर चौहत्तर पचहत्तर छयहत्तर सतहत्तर अठहत्तर उनासी असी एकासी बयासी त्रियासी "
        "चौरासी पचासी छयासी सतासी अठासी उनान्नब्बे नब्बे एकानब्बे बयानब्बे त्रियानब्बे चौरानब्बे पन्चानब्बे "
        "छयानब्बे सन्तानब्बे अन्ठानब्बे उनान्सय").split()
assert len(ONES) == 99
VARIANTS = {"दस": 10, "पाच": 5, "बाह्र": 12, "उन्नाईस": 19, "तेईस": 23, "अठाइस": 28, "अठाईस": 28,
            "उन्तीस": 29, "चौँतीस": 34, "चौतीस": 34, "पैंतीस": 35, "सैंतीस": 37, "उन्चालीस": 39,
            "उनान्चालीस": 39, "पैंतालीस": 45, "सत्चालीस": 47, "उनन्पचास": 49, "बैसठ्ठी": 62, "चौसठ्ठी": 64,
            "पैंसट्ठी": 65, "छैसट्ठी": 66, "उनान्साठी": 59, "उनान्सत्तरी": 69, "ब्यासी": 82, "शून्य": 0,
            "सुन्ना": 0,}
SCALES = (("खर्ब", 10**11), ("अर्ब", 10**9), ("करोड", 10**7), ("लाख", 10**5), ("हजार", 10**3), ("सय", 100))
_SCALE = dict(SCALES) | {"अरब": 10**9, "खरब": 10**11, "सये": 100, "हजारौं": 10**3}
_WORD = {w: i for i, w in enumerate(ONES, 1)} | {k: v for k, v in VARIANTS.items() if isinstance(v, int)}


def num_to_words(n: int) -> str:
    """125000 -> 'एक लाख पच्चीस हजार'. Works up to 99 खर्ब (10^13 - 1); negatives get 'ऋण'."""
    if isinstance(n, float):
        if not n.is_integer():
            raise ValueError("num_to_words takes whole numbers")
        n = int(n)
    if n < 0:
        return "ऋण " + num_to_words(-n)
    if n == 0:
        return "शून्य"
    if n >= 10**13:
        raise ValueError("numbers up to 99 खर्ब (10^13 - 1) are supported")
    parts = []
    for name, value in SCALES:
        k, n = divmod(n, value)
        if k:
            parts.append(f"{num_to_words(k)} {name}")
    if n:
        parts.append(ONES[n - 1])
    return " ".join(parts)


def words_to_num(text: str) -> int:
    """'एक लाख पच्चीस हजार' -> 125000. Digits may be mixed in: '२ करोड ५० लाख' -> 25000000."""
    total = 0
    current = 0
    seen = False
    for tok in re.split(r"[\s,]+", text.strip()):
        if not tok:
            continue
        w = to_western_digits(tok)
        if re.fullmatch(r"\d+(\.\d+)?", w):
            current += float(w) if "." in w else int(w)
            seen = True
        elif tok in _WORD:
            current += _WORD[tok]
            seen = True
        elif tok in _SCALE:
            scale = _SCALE[tok]
            if scale == 100:
                current = (current or 1) * 100
            else:
                total += (current or 1) * scale
                current = 0
            seen = True
        elif tok in ("र", "रुपैयाँ", "रु", "रु.", "जना", "वटा"):
            continue
        else:
            raise ValueError(f"not a Nepali number word: {tok!r}")
    if not seen:
        raise ValueError("no number found")
    out = total + current
    return int(out) if float(out).is_integer() else out


def format_number(n, *, devanagari: bool = False, decimals: int | None = None) -> str:
    """Group digits the South Asian way: 1234567 -> '12,34,567' (lakh, crore). Optionally in Devanagari digits."""
    neg = n < 0
    n = abs(n)
    if decimals is not None:
        s = f"{n:.{decimals}f}"
    else:
        s = str(int(n)) if float(n).is_integer() else repr(float(n))
    whole, _, frac = s.partition(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        head = ",".join(re.findall(r"\d{1,2}", head[::-1]))[::-1]
        whole = f"{head},{tail}"
    out = ("-" if neg else "") + whole + ("." + frac if frac else "")
    return to_devanagari_digits(out) if devanagari else out
