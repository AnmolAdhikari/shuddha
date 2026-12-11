"""Fix the invisible mistakes in Nepali Unicode text.

Most of them look perfect on screen but break search, matching and counting: ो typed as ा + े, अ + ो for ओ,
a short-i or reph typed in the wrong place (old Preeti habits), zero-width characters, Devanagari and Western
digits mixed in one column, and a pipe "|" used as the full stop "।".
"""
from __future__ import annotations

import re
import unicodedata

HALANT = "्"
ZWJ, ZWNJ = "\u200d", "\u200c"
CONS = "कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसहक\u093cख\u093cग\u093cज\u093cड\u093cढ\u093cफ\u093cय\u093c"
VS = "ािीुूृॄेैोौॅॉ"                                       # dependent vowel signs
MARK = "ंँः"
_C = f"[{CONS}]\u093c?"
DEV_DIGITS = "०१२३४५६७८९"
_TO_WEST = str.maketrans(DEV_DIGITS, "0123456789")
_TO_DEV = str.maketrans("0123456789", DEV_DIGITS)

# pairs that are two characters but should be one
_JOIN = (("अाे", "ओ"), ("अाै", "औ"), ("आे", "ओ"), ("आै", "औ"), ("अा", "आ"), ("अो", "ओ"), ("अौ", "औ"),
         ("अॅ", "ॲ"), ("एे", "ऐ"), ("ाे", "ो"), ("ाै", "ौ"), ("ेा", "ो"), ("ैा", "ौ"), ("इ्र", "ई"),
         ("ेे", "े"), ("ैै", "ै"), ("ुु", "ु"), ("ूू", "ू"), ("ंं", "ं"), ("ँँ", "ँ"), ("िि", "ि"), ("ीी", "ी"),
         ("ाा", "ा"), ("््", "्"))

_RULES = [
    # a vowel sign typed before a halant + consonant belongs after the conjunct: केन्दि्रत -> केन्द्रित, गु्रप -> ग्रुप
    (re.compile(f"([{VS}])({HALANT}{_C})"), r"\2\1"),
    # a reph typed after its syllable: वषर्ा -> वर्षा, कणर्ाली -> कर्णाली
    (re.compile(f"((?:{_C}{HALANT})*{_C})र{HALANT}([{VS}])"), rf"र{HALANT}\1\2"),
    # a half letter followed by the aa-sign is the full letter (a common bug of old converters): शिक्ष्ाा -> शिक्षा
    (re.compile(f"{HALANT}ा"), ""),
    # a short-i after another vowel sign belongs to the next consonant: लािग -> लागि
    (re.compile(f"([{VS.replace('ि', '')}])ि({_C})"), r"\1\2ि"),
    # a vowel sign typed between a halant and its consonant: अस्ट्ेरलिया -> अस्ट्रेलिया
    (re.compile(f"{HALANT}([{VS.replace('ि', '')}])({_C})"), rf"{HALANT}\2\1"),
    # a short-i typed right after a halant belongs after the next consonant: इन्स्िटच्युट -> इन्स्टिच्युट
    (re.compile(f"{HALANT}ि({_C})"), rf"{HALANT}\1ि"),
    # an anusvara or chandrabindu typed before the vowel sign goes after it: हँु -> हुँ
    (re.compile(f"([{MARK}])([{VS}]+)"), r"\2\1"),
]


def fix_signs(s: str) -> str:
    """Repair misplaced and split vowel signs. Safe to run on correct text: it leaves it unchanged."""
    prev = None
    while prev != s:
        prev = s
        for rx, rep in _RULES:
            s = rx.sub(rep, s)
        for a, b in _JOIN:
            s = s.replace(a, b)
        s = _RI_NEXT.sub(r"\1\2ृ", s)                     # अधिृकत -> अधिकृत
        s = _STACKED.sub(r"\1", s)                         # two vowel signs on one letter: keep the first
    return s


_RI_NEXT = re.compile(f"([{VS}])ृ({_C})")
_STACKED = re.compile(f"([{VS}])[{VS.replace('ॅ', '')}]")


def normalize(text: str, *, digits: str | None = None, danda: bool = True, zero_width: bool = True,
              spaces: bool = True) -> str:
    """Return ``text`` with invisible Nepali typing problems fixed.

    - Unicode NFC, and vowel signs that were typed in pieces or in the wrong place
    - ``digits``: ``"western"`` (१२३ -> 123), ``"devanagari"`` (123 -> १२३) or ``None`` to keep them
    - ``danda``: a pipe "|" or a lone "l"-free bar after Nepali text becomes "।", and "।।" becomes "॥"
    - ``zero_width``: drop zero-width joiners, except the one in an eyelash ra (र्\u200dय, as in गर्\u200dयो)
    - ``spaces``: no space before "।", one space after it, runs of spaces and no-break spaces collapsed
    """
    if not isinstance(text, str) or not text:
        return text
    s = unicodedata.normalize("NFC", text)
    if zero_width:
        s = s.replace("\ufeff", "").replace("\u00ad", "")
        s = re.sub(f"(?<!र{HALANT}){ZWJ}", "", s)
        s = s.replace(ZWNJ, "")
    s = fix_signs(s)
    if danda:
        s = re.sub(r"(?<=[\u0900-\u097F])\s*\|\s*\|", " ॥", s)
        s = re.sub(r"(?<=[\u0900-\u097F])\s*\|", "।", s)
        s = s.replace("।।", "॥")
    if spaces:
        s = s.replace("\u00a0", " ").replace("\u2009", " ")
        s = re.sub(r"[ \t]+([।॥?!,])", r"\1", s)
        s = re.sub(r"([।॥])(?=[^\s।॥\"'”’)\]])", r"\1 ", s)
        s = re.sub(r"[ \t]{2,}", " ", s)
        s = s.strip()
    if digits == "western":
        s = s.translate(_TO_WEST)
    elif digits == "devanagari":
        s = s.translate(_TO_DEV)
    elif digits is not None:
        raise ValueError('digits must be "western", "devanagari" or None')
    return s


def to_western_digits(text: str) -> str:
    """१२३ -> 123"""
    return text.translate(_TO_WEST)


def to_devanagari_digits(text: str) -> str:
    """123 -> १२३"""
    return text.translate(_TO_DEV)
