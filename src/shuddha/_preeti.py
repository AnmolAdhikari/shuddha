"""Preeti (legacy ASCII Nepali font) to Unicode Devanagari, and back.

Preeti stores Nepali as ASCII letters drawn with a Devanagari font, so "g]kfn" shows as "नेपाल" only while that
font is installed. Three glyphs are typed out of Unicode order: the short-i sign "l" (ि) comes *before* its
consonant cluster, the reph "{" (र्) comes *after* its syllable, and "m" joins the glyph before it (k + m = फ).
"""
from __future__ import annotations

import re

from ._normalize import fix_signs as normalize_signs

HALANT = "्"
VIRAMA_PLUS = HALANT

# one glyph -> Unicode. Markers in angle brackets are resolved later.
GLYPH = {
    # lower case
    "a": "ब", "b": "द", "c": "अ", "d": "म", "e": "भ", "f": "ा", "g": "न", "h": "ज", "i": "ष्", "j": "व",
    "k": "प", "l": "<I>", "m": "<M>", "n": "ल", "o": "य", "p": "उ", "q": "त्र", "r": "च", "s": "क", "t": "त",
    "u": "ग", "v": "ख", "w": "ध", "x": "ह", "y": "थ", "z": "श",
    # upper case: mostly half forms
    "A": "ब्", "B": "द्य", "C": "ऋ", "D": "म्", "E": "भ्", "F": "ँ", "G": "न्", "H": "ज्", "I": "क्ष्", "J": "व्",
    "K": "प्", "L": "ी", "M": "ः", "N": "ल्", "O": "इ", "P": "ए", "Q": "त्त", "R": "च्", "S": "क्", "T": "त्",
    "U": "ग्", "V": "ख्", "W": "ध्", "X": "ह्", "Y": "थ्", "Z": "श्",
    # digit row
    "0": "ण्", "1": "ज्ञ", "2": "द्द", "3": "घ", "4": "द्ध", "5": "छ", "6": "ट", "7": "ठ", "8": "ड", "9": "ढ",
    "!": "१", "@": "२", "#": "३", "$": "४", "%": "५", "^": "६", "&": "७", "*": "८", "(": "९", ")": "०",
    # punctuation keys
    "`": "ञ", "~": "ञ्", "-": "(", "_": ")", "=": ".", "+": "ं", "[": "ृ", "{": "<R>", "]": "े", "}": "ै",
    "\\": HALANT, "|": "्र", ";": "स", ":": "स्", "'": "ु", '"': "ू", ",": ",", "<": "?", ".": "।", ">": "श्र",
    "/": "र", "?": "रु",
    # Windows-1252 extras typed with Alt codes
    "¿": "रू", "«": "्र", "Ø": "्य", "§": "ट्ट", "¶": "ठ्ठ", "Ë": "ङ्ग", "Í": "ङ्क", "Ì": "न्न", "Î": "ङ्ख",
    "å": "द्व", "ß": "द्म", "›": "द्र", "•": "ड्ड", "ç": "ॐ", "Å": "हृ", "ˆ": "फ्", "‰": "झ्", "´": "झ", "£": "घ्",
    "¢": "द्घ", "¡": "ज्ञ्", "ª": "ङ", "©": "र", "±": "+", "Ý": "ट्ठ", "Æ": "”", "æ": "“", "Ú": "’", "…": "‘",
    "˜": "ऽ", "÷": "/", "×": "×", "Ö": "=", "Ù": ";", "Û": "!", "Ü": "%", "°": "ङ्ढ", "‹": "ङ्घ", "„": "ध्र",
    "¥": "र्", "‘": "ॅ",
}
# the "m" glyph completes the glyph before it
M_JOIN = {"प": "फ", "भ": "झ", "उ": "ऊ", "त्र": "क्र", "त्त": "क्त", "प्": "फ्"}

CONS = "कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसह"
VOWEL_SIGNS = "ािीुूृेैोौॅ"
MARKS = "ंँः"
_C = f"[{CONS}]\u093c?"                                   # a consonant, optionally with nukta
CLUSTER = re.compile(f"^(?:{_C}{HALANT})*{_C}(?:{HALANT}[रय](?![{VOWEL_SIGNS}{HALANT}]))?")


def _cluster_len(s: str) -> int:
    m = CLUSTER.match(s)
    return m.end() if m else 0


def _place_short_i(text: str) -> str:
    """Move each short-i sign typed before its consonant cluster to after the cluster."""
    out = []
    i = 0
    while i < len(text):
        if text.startswith("<I>", i):
            rest = text[i + 3:]
            n = _cluster_len(rest)
            if n:
                out.append(rest[:n] + "ि")
                i += 3 + n
                continue
            out.append("ि")
            i += 3
            continue
        out.append(text[i])
        i += 1
    return "".join(out)


_SYL_BACK = re.compile(f"((?:{_C}{HALANT})*{_C})([{VOWEL_SIGNS}{MARKS}]*)$")


def _place_reph(text: str) -> str:
    """Move each reph typed after its syllable to before the syllable's consonant cluster."""
    while "<R>" in text:
        i = text.index("<R>")
        head, tail = text[:i], text[i + 3:]
        m = _SYL_BACK.search(head)
        if m:
            head = head[: m.start()] + "र्" + m.group(1) + m.group(2)
        else:
            head = head + "र्"
        text = head + tail
    return text


def preeti_to_unicode(text: str) -> str:
    """Convert text typed in the Preeti font to Unicode Devanagari.

    >>> preeti_to_unicode("g]kfn")
    'नेपाल'
    >>> preeti_to_unicode('sf7df08"')
    'काठमाण्डू'
    """
    if not text:
        return text
    out = []
    for ch in text:
        out.append(GLYPH.get(ch, ch))
    s = "".join(out)
    # "m" joins the glyph before it
    for base, joined in sorted(M_JOIN.items(), key=lambda kv: -len(kv[0])):
        s = s.replace(base + "<M>", joined)
    s = s.replace("<M>", "")
    s = s.replace("इ<R>", "ई")                                # O{ is the long vowel ई
    # a half form followed by the aa-sign is the full letter: 0f = ण, If = क्ष
    s = s.replace(HALANT + "ा", "")
    s = _place_short_i(s)
    s = _place_reph(s)
    return normalize_signs(s)


# ------------------------------------------------------------------ Unicode -> Preeti
_FULL = {"क": "s", "ख": "v", "ग": "u", "घ": "3", "ङ": "ª", "च": "r", "छ": "5", "ज": "h", "झ": "em", "ञ": "`",
         "ट": "6", "ठ": "7", "ड": "8", "ढ": "9", "ण": "0f", "त": "t", "थ": "y", "द": "b", "ध": "w", "न": "g",
         "प": "k", "फ": "km", "ब": "a", "भ": "e", "म": "d", "य": "o", "र": "/", "ल": "n", "व": "j", "श": "z",
         "ष": "if", "स": ";", "ह": "x"}
_HALF = {"क": "S", "ख": "V", "ग": "U", "घ": "£", "च": "R", "ज": "H", "झ": "‰", "ञ": "~", "ण": "0", "त": "T",
         "थ": "Y", "ध": "W", "न": "G", "प": "K", "फ": "ˆ", "ब": "A", "भ": "E", "म": "D", "ल": "N", "व": "J",
         "श": "Z", "ष": "i", "स": ":", "ह": "X"}
_CONJ = {"क्ष": "If", "त्र": "q", "ज्ञ": "1", "श्र": ">", "द्ध": "4", "द्द": "2", "त्त": "Q", "क्र": "qm", "क्त": "Qm",
         "ट्ट": "§", "ठ्ठ": "¶", "ड्ड": "•", "द्व": "å", "द्म": "ß", "द्र": "›", "द्य": "B", "ङ्ग": "Ë", "ङ्क": "Í",
         "न्न": "Ì", "ङ्ख": "Î", "द्घ": "¢", "ट्ठ": "Ý", "हृ": "Å"}
_CONJ_HALF = {"क्ष": "I", "ज्ञ": "¡"}
_INDEP = {"अ": "c", "आ": "cf", "इ": "O", "ई": "O{", "उ": "p", "ऊ": "pm", "ऋ": "C", "ए": "P", "ऐ": "P]", "ओ": "cf]",
          "औ": "cf}", "ॐ": "ç", "ऽ": "˜"}
_SIGN = {"ा": "f", "ी": "L", "ु": "'", "ू": '"', "ृ": "[", "े": "]", "ै": "}", "ो": "f]", "ौ": "f}", "ं": "+",
         "ँ": "F", "ः": "M", "ॅ": "‘"}
_DIGIT = dict(zip("०१२३४५६७८९", ")!@#$%^&*(", strict=True))
_PUNCT = {"।": ".", "(": "-", ")": "_", "?": "<", "‘": "…", "’": "Ú", "“": "æ", "”": "Æ", "+": "±", "/": "÷",
          ".": "=", "!": "Û", "%": "Ü", ";": "Ù", "=": "Ö"}


def _encode_cluster(cl: str) -> str:
    """A consonant cluster (letters joined by halant, maybe ending in halant) as Preeti glyphs."""
    out = ""
    i = 0
    while i < len(cl):
        piece = cl[i:i + 3]
        if len(piece) == 3 and piece in _CONJ:
            if i + 3 == len(cl):                            # conjunct glyph ends the cluster: क्ष, त्र
                return out + _CONJ[piece]
            if cl[i + 3] == HALANT and piece in _CONJ_HALF and i + 4 < len(cl):
                out += _CONJ_HALF[piece]
                i += 4
                continue
        c = cl[i]
        if cl[i + 1:i + 2] == HALANT:
            after = cl[i + 2:i + 3]
            if after == "र" and i + 3 == len(cl):           # subscript ra: प्र
                return out + _FULL.get(c, c) + "|"
            if after == "य" and i + 3 == len(cl) and c in "टठडढदङछह":
                return out + _FULL.get(c, c) + "Ø"
            out += _HALF[c] if c in _HALF else _FULL.get(c, c) + "\\"
            i += 2
        else:
            out += _FULL.get(c, c)
            i += 1
    return out


_SYL = re.compile(f"(र{HALANT}(?=[{CONS}]))?((?:{_C}{HALANT})*{_C}{HALANT}?)([{VOWEL_SIGNS}]?)([{MARKS}]?)")


def unicode_to_preeti(text: str) -> str:
    """Convert Unicode Devanagari to Preeti font text (for old forms and print templates)."""
    out = []
    i = 0
    while i < len(text):
        m = _SYL.match(text, i) if text[i] in CONS else None
        if m and m.group(2):
            reph, cluster, sign, mark = m.group(1), m.group(2), m.group(3), m.group(4)
            if cluster.startswith("र" + HALANT) and len(cluster) > 2 and not reph:
                reph, cluster = "र" + HALANT, cluster[2:]
            body = _encode_cluster(cluster)
            if sign == "ि":
                s = "l" + body
            elif sign == "ु" and cluster == "र":
                s = "?"
            elif sign == "ू" and cluster == "र":
                s = "¿"
            else:
                s = body + _SIGN.get(sign, "")
            if reph:
                s += "{"
            s += _SIGN.get(mark, "")
            out.append(s)
            i = m.end()
            continue
        ch = text[i]
        if ch in _INDEP:
            out.append(_INDEP[ch])
        elif ch in _SIGN:
            out.append(_SIGN[ch])
        elif ch in _DIGIT:
            out.append(_DIGIT[ch])
        elif ch in _PUNCT:
            out.append(_PUNCT[ch])
        elif ch == HALANT:
            out.append("\\")
        else:
            out.append(ch)
        i += 1
    return "".join(out)
