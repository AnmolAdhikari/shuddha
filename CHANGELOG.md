# Changelog

## 0.1.0

First release.

- `fix()`, `detect()` and `audit()` for strings, lists, pandas Series and DataFrames, and a `.shuddha` accessor.
- Preeti to Unicode and back, with conjunct glyphs; 99.998% round trip on 120,000 real words.
- Romanized Nepali to Devanagari, ranked by a built-in word list; postpositions joined (घरमा), nasal marks
  restored (जाँदै), common English loanwords and place names spelled the Nepali way.
- Repair of broken Unicode: split or misplaced vowel signs, reph and short-i in the wrong place, zero-width
  characters, spacing and danda.
- Nepali numbers: `num_to_words`, `words_to_num`, lakh/crore `format_number`, Devanagari and Western digits.
- `to_roman`, `sentences`, `words`, a `shuddha` command-line tool, and benchmarks against the converters on PyPI.
