"""The Nepali word list: everyday words first, then 120,000 words from a news corpus in order of frequency.

Word list: Nepali_nlp by Sushil Ghimire (MIT licence), cleaned. Everyday words: written for shuddha.
"""
from __future__ import annotations

import bisect
import gzip
from functools import lru_cache
from importlib import resources

from ._normalize import fix_signs


@lru_cache(maxsize=1)
def _load():
    pkg = resources.files("shuddha") / "data"
    common = [w.strip() for w in (pkg / "common.txt").read_text(encoding="utf-8").splitlines()
              if w.strip() and not w.startswith("#")]
    with gzip.open(pkg / "words.txt.gz", "rt", encoding="utf-8") as f:
        corpus = f.read().split()
    rank: dict[str, int] = {}
    for w in common:
        rank.setdefault(w, len(rank))
    offset = len(rank)
    for i, w in enumerate(corpus):
        w = fix_signs(w)
        rank.setdefault(w, offset + i)
    words = sorted(rank)
    return rank, words


def rank(word: str) -> int | None:
    """Frequency rank of a word (0 = most common), or None if it is not in the list."""
    return _load()[0].get(word)


def has_prefix(prefix: str) -> bool:
    """True if some word in the list starts with ``prefix``."""
    words = _load()[1]
    i = bisect.bisect_left(words, prefix)
    return i < len(words) and words[i].startswith(prefix)


def is_word(word: str) -> bool:
    return word in _load()[0]


def size() -> int:
    return len(_load()[0])
