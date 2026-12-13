"""Romanized Nepali -> Devanagari: shuddha against the converters on PyPI, on 100 everyday sentences.

Score: character error rate (edit distance / length) with spaces removed, so joining "घर मा" into "घरमा"
neither helps nor hurts anyone, and the share of sentences converted exactly. Every output gets the same
Unicode clean-up first, so only real spelling differences count.
"""
import sys
import unicodedata

sys.path.insert(0, "src")
import shuddha  # noqa: E402
from shuddha._normalize import fix_signs  # noqa: E402


def lev(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def clean(s):
    return fix_signs(unicodedata.normalize("NFC", s)).replace(" ", "").replace("\u200d", "")


def systems():
    yield "shuddha", lambda t: shuddha.roman_to_unicode(t)
    try:
        from nepali_unicoder.convert import Converter
        c = Converter()
        yield "nepali_unicoder", c.convert
    except Exception as e:  # noqa: BLE001
        print("nepali_unicoder unavailable:", e)
    try:
        from nepali_unicode_converter.convert import Converter as C2
        c2 = C2()
        yield "nepali-unicode-converter", c2.convert
    except Exception as e:  # noqa: BLE001
        print("nepali-unicode-converter unavailable:", e)


def main():
    path = next((a for a in sys.argv[1:] if a.endswith(".tsv")), "benchmarks/roman_gold.tsv")
    rows = [line.rstrip("\n").split("\t") for line in open(path, encoding="utf-8") if "\t" in line]
    print(path)
    print(f"{len(rows)} sentences, {sum(len(clean(g)) for _, g in rows)} characters\n")
    results = {}
    for name, f in systems():
        errs = chars = exact = 0
        bad = []
        for src, gold in rows:
            out = f(src)
            g, o = clean(gold), clean(out)
            d = lev(o, g)
            errs += d
            chars += len(g)
            exact += d == 0
            if d:
                bad.append((src, out, gold))
        results[name] = (errs / chars, exact / len(rows), bad)
        print(f"{name:26} character error {errs / chars:6.1%}   sentences exactly right {exact / len(rows):6.1%}")
    if "-v" in sys.argv:
        for name, (_, _, bad) in results.items():
            print(f"\n--- {name}: {len(bad)} sentences with errors")
            for b in bad[:60]:
                print("  ", b)


if __name__ == "__main__":
    main()
