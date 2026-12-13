"""Small text helpers: split into sentences and words, and write Devanagari in Latin letters."""
from __future__ import annotations

import re

HALANT = "्"
_SENT = re.compile(r"(?<=[।॥?!])\s+|(?<=\.)\s+(?=[\u0900-\u097F])")
_WORD = re.compile(r"[\u0900-ॣ०-\u097F\u200c\u200d]+|[A-Za-z]+(?:'[A-Za-z]+)?|\d+(?:[.,]\d+)*|[^\s]")


def sentences(text: str) -> list[str]:
    """Split Nepali text into sentences at ।, ॥, ? and !"""
    return [s.strip() for s in _SENT.split(text) if s.strip()]


def words(text: str, *, punctuation: bool = False) -> list[str]:
    """Split text into words. Devanagari words keep their vowel signs and halants together."""
    toks = _WORD.findall(text)
    if punctuation:
        return toks
    return [t for t in toks if t[0].isalnum() or ("\u0900" <= t[0] <= "\u097F" and t[0] not in "।॥")]


_C = {"क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "ng", "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "ny",
      "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n", "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
      "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m", "य": "y", "र": "r", "ल": "l", "व": "v", "श": "sh",
      "ष": "sh", "स": "s", "ह": "h"}
_V = {"अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo", "ऋ": "ri", "ए": "e", "ऐ": "ai", "ओ": "o",
      "औ": "au"}
_S = {"ा": "aa", "ि": "i", "ी": "ee", "ु": "u", "ू": "oo", "ृ": "ri", "े": "e", "ै": "ai", "ो": "o", "ौ": "au"}
_M = {"ं": "n", "ँ": "n", "ः": "h"}
_D = dict(zip("०१२३४५६७८९", "0123456789", strict=True))


_CASUAL = {"aa": "a", "ee": "i", "oo": "u"}


_SUFFIX = ("हरूलाई", "हरूले", "हरूको", "हरू", "लाई", "बाट", "देखि", "सँग", "सम्म", "को", "का", "की", "ले", "मा")


def to_roman(text: str, *, style: str = "casual") -> str:
    """Write Devanagari in Latin letters: "नमस्ते नेपाल" -> "namaste nepal".

    ``style="casual"`` writes long and short vowels alike, the way Nepali is usually typed and names are spelled
    (काठमाडौं -> "kathamadaun"); ``style="precise"`` keeps them apart ("aa", "ee", "oo"), so it can be read back
    more exactly. The inherent vowel is dropped at the end of a word (घर -> ghar). Useful for search keys, file
    names and URLs; it is not a scholarly transliteration.
    """
    if style not in ("casual", "precise"):
        raise ValueError('style must be "casual" or "precise"')
    out = []
    for w in re.split(r"([^\u0900-\u097F\u200c\u200d]+)", text):
        if not w or not ("\u0900" <= w[0] <= "\u097F" or w[0] in "\u200c\u200d"):
            out.append(w)
            continue
        from ._lexicon import is_word
        suf = next((x for x in _SUFFIX if w.endswith(x) and len(w) > len(x) + 1 and is_word(w[: -len(x)])), None)
        if suf:
            out.append(to_roman(w[: -len(suf)], style=style) + to_roman(suf, style=style))
            continue
        # syllables: [consonants, vowel, vowel_is_inherent]
        syl: list[list] = []
        cur, n_cons = "", 0
        chars = list(w)
        for i, ch in enumerate(chars):
            nxt = chars[i + 1] if i + 1 < len(chars) else ""
            if ch in _C:
                cur += _C[ch]
                n_cons += 1
                if nxt == HALANT or nxt == "\u093c":
                    continue
                if nxt in _S:
                    continue
                syl.append([cur, "a", True, n_cons])
                cur, n_cons = "", 0
            elif ch in _S:
                syl.append([cur, _S[ch], False, n_cons])
                cur, n_cons = "", 0
            elif ch in _V:
                if cur:
                    syl.append([cur, "", False, n_cons])
                    cur, n_cons = "", 0
                syl.append(["", _V[ch], False, 0])
            elif ch in _M and syl:
                syl[-1][1] += _M[ch]
            elif ch in _D:
                syl.append([cur + _D[ch], "", False, 0])
                cur = ""
            elif ch == "।":
                syl.append([cur + ".", "", False, 0])
                cur = ""
            elif ch in (HALANT, "\u093c", "\u200c", "\u200d"):
                continue
            else:
                syl.append([cur + ch, "", False, 0])
                cur = ""
        if cur:
            syl.append([cur, "", False, n_cons])
        # the inherent vowel is silent at the end of a word (घर -> ghar) and between two pronounced syllables
        # when a consonant and vowel follow (अनमोल -> anmol, सरकार -> sarkar)
        if len(syl) > 1 and syl[-1][2] and syl[-1][0]:
            syl[-1][1] = ""
        for i in range(1, len(syl) - 1):
            prev, me, nxt = syl[i - 1], syl[i], syl[i + 1]
            if (me[2] and me[3] == 1 and nxt[3] == 1 and not nxt[2] and nxt[1]
                    and (prev[2] or (prev[0] == "" and prev[1]))):
                me[1] = ""
        s = "".join(c + v for c, v, _, _ in syl)
        if style == "casual":
            for a, b in _CASUAL.items():
                s = s.replace(a, b)
        out.append(s)
    return "".join(out)
