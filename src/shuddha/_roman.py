"""Romanized Nepali ("ma ghar jadai chu") to Devanagari ("म घर जाँदै छु").

Romanized Nepali is ambiguous: "t" can be त or ट, "i" can be ि or ी, "sh" can be श or ष, a final "n" may need a
halant (छन्) and an "n" before a consonant may be a dot above (संसार). Rule-based converters pick one reading per
letter and get many words wrong. Here every plausible spelling is generated, and the one that is a real Nepali
word, the most frequent one, wins. Words that are not in the word list fall back to the most likely spelling.
"""
from __future__ import annotations

import math
import re
from functools import lru_cache

from . import _lexicon as lex

HALANT = "्"

# consonants: roman -> Devanagari options, most likely first
CONS = {
    "ksh": ["क्ष"], "chh": ["छ"], "shr": ["श्र"], "gy": ["ज्ञ", "ग्य"],
    "kh": ["ख"], "gh": ["घ"], "ch": ["च", "छ"], "jh": ["झ"], "th": ["थ", "ठ"], "dh": ["ध", "ढ"], "ph": ["फ"],
    "bh": ["भ"], "sh": ["श", "ष", "स"],
    "k": ["क"], "g": ["ग"], "c": ["च", "क"], "j": ["ज"], "t": ["त", "ट"], "d": ["द", "ड"], "n": ["न", "ण"],
    "p": ["प"], "f": ["फ"], "b": ["ब", "व"], "m": ["म"], "y": ["य"], "r": ["र"], "l": ["ल"], "w": ["व"],
    "v": ["व", "भ"], "s": ["स", "श", "ष"], "h": ["ह"], "x": ["छ", "क्स"], "q": ["क"], "z": ["ज"],
}
# vowels: roman -> (signs after a consonant, letters on their own)
VOW = {
    "aa": (["ा"], ["आ"]), "ai": (["ै", "ाइ"], ["ऐ", "आइ"]), "au": (["ौ", "ाउ"], ["औ", "आउ"]),
    "ee": (["ी"], ["ई"]), "ii": (["ी"], ["ई"]), "oo": (["ू", "ु"], ["ऊ", "उ"]), "uu": (["ू"], ["ऊ"]),
    "ou": (["ौ"], ["औ"]), "ri": (["ृ"], ["ऋ"]),
    "a": (["", "ा"], ["अ", "आ"]), "i": (["ि", "ी"], ["इ", "ई"]), "u": (["ु", "ू"], ["उ", "ऊ"]),
    "e": (["े"], ["ए"]), "o": (["ो"], ["ओ"]),
}
_CKEYS = sorted(CONS, key=len, reverse=True)
_VKEYS = sorted(VOW, key=len, reverse=True)
NASAL = ["ं", "ँ"]
SHORT = {"k": "के", "j": "जे", "n": "न", "x": "छ"}     # one-letter chat words
# English words and place names that Nepali writes its own way
LOAN = {
    "doctor": "डाक्टर", "office": "अफिस", "phone": "फोन", "mobile": "मोबाइल", "school": "स्कुल",
    "college": "कलेज", "bus": "बस", "hospital": "अस्पताल", "computer": "कम्प्युटर", "internet": "इन्टरनेट",
    "facebook": "फेसबुक", "video": "भिडियो", "photo": "फोटो", "sir": "सर", "miss": "मिस", "madam": "म्याडम",
    "hello": "हेलो", "hi": "हाइ", "sorry": "सरी", "ok": "ओके", "okay": "ओके", "please": "प्लिज", "thanks": "थ्यांक्स",
    "class": "कक्षा", "exam": "परीक्षा", "result": "नतिजा", "message": "म्यासेज", "call": "कल", "time": "टाइम",
    "money": "पैसा", "car": "कार", "bike": "बाइक", "road": "रोड", "hotel": "होटल", "restaurant": "रेस्टुरेन्ट",
    "pass": "पास", "fail": "फेल",
    "game": "गेम", "match": "म्याच", "team": "टिम", "cricket": "क्रिकेट", "football": "फुटबल", "news": "समाचार",
    "government": "सरकार", "company": "कम्पनी", "job": "जागिर", "salary": "तलब", "bank": "बैंक", "online": "अनलाइन",
    "laptop": "ल्यापटप", "app": "एप", "website": "वेबसाइट", "email": "इमेल", "tv": "टिभी", "film": "फिल्म",
    "movie": "फिल्म", "song": "गीत", "teacher": "शिक्षक", "student": "विद्यार्थी", "university": "विश्वविद्यालय",
    "kathmandu": "काठमाडौं", "ktm": "काठमाडौं", "pokhara": "पोखरा", "lalitpur": "ललितपुर", "bhaktapur": "भक्तपुर",
    "chitwan": "चितवन", "biratnagar": "विराटनगर", "butwal": "बुटवल", "dharan": "धरान", "birgunj": "वीरगञ्ज",
    "janakpur": "जनकपुर", "nepalgunj": "नेपालगञ्ज", "dhangadhi": "धनगढी", "everest": "सगरमाथा", "nepal": "नेपाल",
}
# words that follow another word and join it: ghar ma -> घरमा, bidyarthi haru le -> विद्यार्थीहरूले
POST = {"ma": "मा", "le": "ले", "lai": "लाई", "ko": "को", "ka": "का", "ki": "की", "bata": "बाट", "dekhi": "देखि",
        "sanga": "सँग", "sang": "सँग", "samma": "सम्म", "haru": "हरू", "harulai": "हरूलाई", "harule": "हरूले",
        "haruko": "हरूको", "maa": "मा", "tira": "तिर", "bhitra": "भित्र", "lagi": "लागि"}
# a postposition is not joined to these words (conjunctions, particles, verbs)
NOT_HOST = {"aba", "ani", "ra", "ta", "pani", "ki", "ho", "hoina", "tara", "ni", "re", "po", "la", "hai", "ke",
            "k", "hajur", "kina", "kasari", "jaba", "yadi", "bhane", "aaja", "aja", "bholi", "hijo", "ahile", "aile",
            "pheri", "feri", "sadhai", "chha", "cha", "xa", "chhu", "chu", "xu", "chhan", "chan", "xan", "thiyo",
            "ma", "nai", "matra"}
# after these words "ma" means "I", not "in"
NOT_HOST_MA = NOT_HOST | {"timi", "tapai", "hami", "u", "uni", "yo", "tyo", "malai", "mero"}
BEAM = 400


def _expand(word: str):
    """Yield (devanagari, penalty) for every plausible reading of one lowercase roman word."""
    # state: 0 start, 1 after a consonant without its vowel yet, 2 after a vowel. Breadth-first over positions.
    frontier = {0: {("", 0): 0.0}}
    done: dict[str, float] = {}
    for pos in range(len(word) + 1):
        layer = frontier.pop(pos, {})
        if not layer:
            continue
        if len(layer) > BEAM:
            layer = dict(sorted(layer.items(), key=lambda kv: kv[1])[:BEAM])
        for (out, state), pen in layer.items():
            if pos == len(word):
                if state == 1:
                    _add(done, out, pen)                          # final consonant keeps its vowel: घर
                    _add(done, out + HALANT, pen + 0.6)           # or is a half letter: छन्
                else:
                    _add(done, out, pen)
                continue
            rest = word[pos:]
            if state == 2 and rest.startswith("ye"):              # khaye -> खाए, diye -> दिए
                _vowel(frontier, pos + 2, out, "ए", pen + 0.2)
            for key in _VKEYS:
                if rest.startswith(key):
                    signs, letters = VOW[key]
                    opts = signs if state == 1 else letters
                    for j, v in enumerate(opts):
                        _vowel(frontier, pos + len(key), out, v, pen + 0.4 * j)
            if state == 2 and rest[0] in "nm" and (len(rest) == 1 or rest[1] not in "aeiouy"):
                for j, v in enumerate(NASAL):                      # संसार, हुँदै
                    nxt = out + v
                    if lex.has_prefix(nxt):
                        _push(frontier, pos + 1, (nxt, 2), pen + 0.3 + 0.3 * j)
            for key in _CKEYS:
                if rest.startswith(key):
                    for j, c in enumerate(CONS[key]):
                        variants = [(out + c, 0.0)]
                        if state == 1:                             # two consonants in a row
                            variants = [(out + HALANT + c, 0.0), (out + c, 0.5)]   # गर्नु / घरमा
                        for nxt, extra in variants:
                            if not lex.has_prefix(nxt):
                                continue
                            _push(frontier, pos + len(key), (nxt, 1), pen + 0.5 * j + extra)
    return done


def _vowel(frontier, pos, out, v, pen):
    """Write a vowel, and also the same vowel with a nasal mark that people often leave out (jadai -> जाँदै)."""
    for extra, cost in (("", 0.0), ("ँ", 0.9), ("ं", 1.0)):
        nxt = out + v + extra
        if nxt and lex.has_prefix(nxt):
            _push(frontier, pos, (nxt, 2), pen + cost)


def _push(frontier, pos, key, pen):
    layer = frontier.setdefault(pos, {})
    if key not in layer or pen < layer[key]:
        layer[key] = pen


def _add(done, out, pen):
    if out not in done or pen < done[out]:
        done[out] = pen


def _fallback(word: str) -> str:
    """Spell a word with the most likely letters, without the word list (names, new words)."""
    out = ""
    state = 0
    pos = 0
    while pos < len(word):
        rest = word[pos:]
        vk = next((k for k in _VKEYS if rest.startswith(k)), None)
        if vk:
            signs, letters = VOW[vk]
            out += signs[0] if state == 1 else letters[0]
            state = 2
            pos += len(vk)
            continue
        ck = next((k for k in _CKEYS if rest.startswith(k)), None)
        if ck:
            out += (HALANT if state == 1 else "") + CONS[ck][0]
            state = 1
            pos += len(ck)
            continue
        out += rest[0]
        state = 0
        pos += 1
    return out


# English words that people keep in English inside Nepali chat
ENGLISH_KEEP = set("""busy tired free happy sad sure fine late ready boring cute bro sis yes no nice cool
sorry thanks thank you okay ok wow lol omg please love miss same done good bad best great""".split())
_ENGLISHY = re.compile(r"(?:ed|tion|ck|ght|ph|ll)$|c(?!h)|q|[^aeiou]y$|w[^aeiouh]|^th[aeiou]")


@lru_cache(maxsize=65536)
def _best(w: str):
    best, best_score = None, math.inf
    for c, pen in _expand(w).items():
        r = lex.rank(c)
        if r is None:
            continue
        score = math.log(r + 2) + pen
        if score < best_score:
            best, best_score = c, score
    return best, best_score


def roman_word(word: str) -> str:
    """Devanagari for one romanized word."""
    w = word.lower()
    if not w:
        return word
    if w in SHORT:
        return SHORT[w]
    if w in LOAN:
        return LOAN[w]
    best, score = _best(w)
    # a postposition typed onto the word: sabailai -> सबै + लाई, gharma -> घर + मा
    for suf in sorted(POST, key=len, reverse=True):
        if w.endswith(suf) and len(w) - len(suf) >= 2:
            head, hs = _best(w[: -len(suf)])
            if head is not None and hs + 0.7 < score:
                best, score = head + POST[suf], hs + 0.7
            break
    if best is not None:
        return best
    if w in ENGLISH_KEEP or _ENGLISHY.search(w):
        return word
    return _fallback(w)


_TOKEN = re.compile(r"\{[^{}]*\}|[A-Za-z]+(?:'[A-Za-z]+)?|\d+(?:[.,]\d+)*|\s+|.", re.S)


def roman_to_unicode(text: str, *, keep: tuple[str, ...] = (), join: bool = True) -> str:
    """Convert romanized Nepali to Devanagari, word by word.

    - Text inside braces stays as it is: "mero naam {Anmol} ho" -> "मेरो नाम Anmol हो". Words in ``keep``
      (for example English words you want to leave) are not converted either.
    - With ``join=True`` postpositions join the word before them, as Nepali is written: "ghar ma" -> "घरमा".
      "ma" at the start of a sentence, or after words such as "aba" or "ani", stays "म" ("I").
    - Common English words and place names get their usual Nepali spelling: "doctor" -> "डाक्टर".

    >>> roman_to_unicode("ma ghar jadai chu")
    'म घर जाँदै छु'
    """
    keep_l = {k.lower() for k in keep}
    out: list[str] = []
    prev = None                        # previous roman word (lowercase), None at the start of a sentence
    for tok in _TOKEN.findall(text):
        if tok.startswith("{") and tok.endswith("}"):
            out.append(tok[1:-1])
            prev = "{}"
        elif tok[0].isascii() and tok[0].isalpha():
            w = tok.replace("'", "").lower()
            if w in keep_l:
                out.append(tok)
            elif (join and w in POST and prev is not None and prev != "{}"
                  and prev not in (NOT_HOST_MA if w in ("ma", "maa") else NOT_HOST)):
                if out and out[-1].isspace():
                    out.pop()
                out.append(POST[w])
            elif w in LOAN:
                out.append(LOAN[w])
            else:
                out.append(roman_word(w))
            prev = w
        elif tok == "." and prev is not None:
            out.append("।")
            prev = None
        else:
            if tok.strip() and tok not in ",'\"":
                prev = None if tok in "!?।" else prev
            out.append(tok)
    return "".join(out)
