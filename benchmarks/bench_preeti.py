"""Preeti <-> Unicode on 120,000 real Nepali words, and how often the word list itself has broken Unicode.

1. Every word is written in Preeti by shuddha and read back: the share that comes back identical.
2. The same Preeti strings are read by npttf2utf (GPL, test-only, not part of shuddha) as an independent check.
"""
import gzip
import os
import sys
import unicodedata

sys.path.insert(0, "src")
from shuddha import fix_signs, preeti_to_unicode, unicode_to_preeti  # noqa: E402

words = gzip.open("src/shuddha/data/words.txt.gz", "rt", encoding="utf-8").read().split()
broken = [w for w in words if fix_signs(w) != w]
print(f"{len(words):,} words; {len(broken):,} ({len(broken) / len(words):.2%}) have broken Unicode, e.g.",
      ", ".join(f"{w}->{fix_signs(w)}" for w in broken[:6]))
clean = [fix_signs(w) for w in words]
ok = sum(preeti_to_unicode(unicode_to_preeti(w)) == w for w in clean)
print(f"shuddha round trip Unicode -> Preeti -> Unicode: {ok / len(clean):.3%} identical")
try:
    import npttf2utf
    fm = npttf2utf.FontMapper(os.path.join(os.path.dirname(npttf2utf.__file__), "map.json"))
    agree = mine_right = 0
    examples = []
    for w in clean:
        p = unicode_to_preeti(w)
        theirs = unicodedata.normalize("NFC", fm.map_to_unicode(p, from_font="Preeti"))
        if theirs == w:
            agree += 1
        elif preeti_to_unicode(p) == w:
            mine_right += 1
            if len(examples) < 8 and len(w) > 3:
                examples.append((p, w, theirs))
    print(f"npttf2utf reads the same Preeti correctly: {agree / len(clean):.3%}; "
          f"words shuddha gets right and npttf2utf does not: {mine_right:,}")
    for p, w, t in examples:
        print(f"   {p!r:>18}  shuddha {w}   npttf2utf {t}")
except ImportError:
    print("(install npttf2utf to run the cross-check)")
