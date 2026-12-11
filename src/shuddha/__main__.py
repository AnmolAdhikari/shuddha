"""Command line: shuddha "g]kfn" | shuddha -f file.txt [-o out.txt] | shuddha --detect "text" """
from __future__ import annotations

import argparse
import sys

from . import detect, fix, num_to_words, to_roman


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="shuddha", description="Clean Nepali text: Preeti, romanized or broken Unicode.")
    ap.add_argument("text", nargs="*", help="text to fix (reads standard input when empty)")
    ap.add_argument("-f", "--file", help="fix a text file, line by line")
    ap.add_argument("-o", "--out", help="write the result here instead of printing it")
    ap.add_argument("--detect", action="store_true", help="only say what the text is")
    ap.add_argument("--no-roman", action="store_true", help="leave romanized Nepali as it is")
    ap.add_argument("--digits", choices=["western", "devanagari"], help="make all digits one kind")
    ap.add_argument("--roman", action="store_true", help="write Devanagari in Latin letters instead")
    ap.add_argument("--words", type=int, metavar="N", help="say a number in Nepali words")
    a = ap.parse_args(argv)
    if a.words is not None:
        print(num_to_words(a.words))
        return 0
    if a.file:
        with open(a.file, encoding="utf-8") as f:
            lines = f.read().splitlines()
    elif a.text:
        lines = [" ".join(a.text)]
    else:
        lines = sys.stdin.read().splitlines()
    if a.detect:
        res = [detect(x) for x in lines]
    elif a.roman:
        res = [to_roman(x) for x in lines]
    else:
        res = [fix(x, roman=not a.no_roman, digits=a.digits) for x in lines]
    text = "\n".join(res)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text + "\n")
    else:
        sys.stdout.write(text + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
