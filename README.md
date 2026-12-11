# shuddha (शुद्ध)

**Clean Nepali text in one call. Offline. No API key, no model download, no dependencies.**

[![CI](https://github.com/AnmolAdhikari/shuddha/actions/workflows/ci.yml/badge.svg)](https://github.com/AnmolAdhikari/shuddha/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/shuddha.svg)](https://pypi.org/project/shuddha/)
[![Python](https://img.shields.io/pypi/pyversions/shuddha.svg)](https://pypi.org/project/shuddha/)
[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/AnmolAdhikari/shuddha/blob/main/examples/quickstart.ipynb)

```bash
pip install shuddha
```

```python
import shuddha

shuddha.fix("g]kfn")                        # 'नेपाल'           Preeti font text
shuddha.fix("ma ghar jadai chu")            # 'म घर जाँदै छु'    romanized Nepali
shuddha.fix("काठमाडाैं")                     # 'काठमाडौं'         broken Unicode that looks fine
shuddha.fix(df["address"])                  # a whole pandas column, each cell fixed the right way
```

## The story

A researcher collects 5,000 survey answers from across Nepal. One office still types in the **Preeti** font, so
its rows arrive as `lzIff dGqfno`. Students answered on their phones in **romanized Nepali**: `mero ghar kathmandu
ma cha`. The rest is proper Unicode, or so it seems.

She counts the answers from Kathmandu:

```python
df[df.city == "काठमाडौं"]      # 612 rows
```

The real number is higher. Some cells say `काठमाडाैं`. On screen it is the same word, but its last vowel was typed
as two pieces (ा + ै) instead of one (ौ), so Python sees a different string. No error, no warning, just missing
rows.

This is not rare. In the 120,000 most common words of a published Nepali news corpus, **1,082 words (0.9%) carry
this kind of invisible damage**: `अर्काे` for अर्को, `केन्दि्रत` for केन्द्रित, `गु्रप` for ग्रुप, `वषर्ा` for वर्षा.
Most come from old Preeti habits and converters that get the order of vowel signs wrong.

`shuddha` turns all of it into one clean, searchable form, cell by cell, and tells you what it changed.

```python
shuddha.fix(df["address"], explain=True)
```

```text
                     original                 fixed     kind                                                  changes
0                       g]kfn                 नेपाल   preeti                    Preeti font text converted to Unicode
1                       नेपाल                 नेपाल  unicode
2  mero ghar kathmandu ma cha  मेरो घर काठमाडौंमा छ    roman                   romanized Nepali written in Devanagari
3                         NaN                   NaN    empty
4                   काठमाडाैं              काठमाडौं  unicode  Unicode repaired (vowel signs, spaces, danda or digits)
5                lzIff dGqfno      शिक्षा मन्त्रालय   preeti                    Preeti font text converted to Unicode
6                       Hello                 Hello  english
```

## How good is it? Measured, not claimed

### Romanized Nepali → Devanagari

Romanized Nepali is ambiguous: `t` can be त or ट, `i` can be ि or ी, `jadai` is really जाँदै (the nasal is never
typed), `chan` needs a halant (छन्) and `ghar ma` is written घरमा. Rule-based converters pick one reading per
letter. `shuddha` generates every plausible spelling and keeps the one that is a real, frequent Nepali word.

| | character error | sentences exactly right |
|---|---:|---:|
| **shuddha** | **3.7%** | **68%** |
| nepali_unicoder | 25.2% | 2% |
| nepali-unicode-converter | 26.3% | 2% |

*60 everyday sentences ([`benchmarks/roman_heldout.tsv`](benchmarks/roman_heldout.tsv)) written **after** the
converter was frozen. Spaces are ignored and every output gets the same Unicode clean-up, so only spelling
counts. On the 99 sentences used while building it ([`roman_gold.tsv`](benchmarks/roman_gold.tsv)) the numbers
are 2.0% / 85% against 28% / 5%. Both sets were written by the author; please add your own sentences and send
a pull request.*

| input | nepali_unicoder | **shuddha** |
|---|---|---|
| `tapai lai kasto cha` | तपै लै कस्तो च | **तपाईंलाई कस्तो छ** |
| `malai bhok lagyo` | मलै भोक् लज्ञो | **मलाई भोक लाग्यो** |
| `mero gaun ma bijuli chaina` | मेरो गौन् म बिजुलि चैन | **मेरो गाउँमा बिजुली छैन** |
| `uni haru kahile aaunchhan` | उनि हरु कहिले आउन्छन् | **उनीहरू कहिले आउँछन्** |

What it still gets wrong: words that need context, such as `pani` (पनि "also" or पानी "water") and `chhau` (छौ
"you are" or छौं "we are"); English words it does not know; and spellings far from the usual ones.

### Preeti → Unicode

| | |
|---|---:|
| 120,000 real words written in Preeti and read back by shuddha | **99.998%** identical |
| the same Preeti read by npttf2utf, the most used converter on PyPI | 99.960% |

Where they differ, npttf2utf turns `g]qljqmd` (नेत्रविक्रम) into नेक्रवित्रम and `6'qmf6'qmf` (टुक्राटुक्रा) into
mटुक्राटुत्रा. Run [`benchmarks/bench_preeti.py`](benchmarks/bench_preeti.py) to check.

### Repairing Unicode without breaking it

Every rule only fires on character sequences that are never valid Nepali (a halant after a vowel sign, two vowel
signs on one letter, a reph after its vowel...). On the 36,747 headwords of a Nepali dictionary it changed **4**,
and all 4 were broken entries in the dictionary itself (`अाफ्नै` → आफ्नै).

## Everything in it

| | |
|---|---|
| `fix(x)` | Detects what each value is and fixes it: Preeti, romanized, broken Unicode. Works on a string, list, pandas Series or DataFrame. English is left alone. |
| `detect(x)` | `"unicode"`, `"preeti"`, `"roman"`, `"english"`, `"mixed"`, `"number"` or `"empty"` |
| `audit(col)` | How many cells of each kind, and how many `fix` would change, with examples |
| `normalize(text, digits=...)` | Repairs vowel signs, zero-width characters, spaces, `|` used as `।`; optionally makes all digits Western or Devanagari |
| `preeti_to_unicode`, `unicode_to_preeti` | Both directions, with the conjunct glyphs (क्ष, त्र, ज्ञ, द्ध, ट्ट ...) |
| `roman_to_unicode(text, keep=..., join=True)` | `{braces}` keep a word as it is; `keep=["office"]` keeps chosen words; `join=False` keeps `घर मा` apart |
| `to_roman(text)` | `"अनमोल अधिकारी"` → `"anmol adhikari"`, for search keys, file names and URLs |
| `num_to_words(125000)` | `"एक लाख पच्चीस हजार"` (all 99 irregular number words, checked against a dictionary) |
| `words_to_num("२ करोड ५० लाख")` | `25000000` (digits and spelling variants accepted) |
| `format_number(1234567)` | `"12,34,567"` (lakh and crore grouping; `devanagari=True` gives १२,३४,५६७) |
| `sentences(text)`, `words(text)` | Split at । ? ! and into words that keep their vowel signs |
| `df["col"].shuddha.fix()` | The same as a pandas accessor, with `.detect()` and `.audit()` |

Command line:

```bash
shuddha "g]kfn"                        # नेपाल
shuddha -f old_report.txt -o fixed.txt  # a whole file, line by line
shuddha --detect "mero ghar"            # roman
shuddha --words 125000                  # एक लाख पच्चीस हजार
shuddha --roman "नमस्ते"                 # namaste
```

For Bikram Sambat dates use [nepali-datetime](https://pypi.org/project/nepali-datetime/); it does that job well.

## नेपालीमा

`shuddha` ले नेपाली पाठलाई एउटै आदेशमा सफा, खोज्न मिल्ने युनिकोडमा बदल्छ: प्रीतिमा टाइप गरिएको पाठ, रोमनमा लेखिएको
नेपाली (`ma ghar jadai chu` → म घर जाँदै छु), र स्क्रिनमा ठीक देखिने तर भित्र बिग्रिएका अक्षर (`काठमाडाैं` → काठमाडौं)।
इन्टरनेट, API key वा मोडेल चाहिँदैन। `pip install shuddha`

## Part of a series

`shuddha` is part 9 of **Statistics That Lie**, small tools that catch the ways data misleads:
[dataglance](https://github.com/AnmolAdhikari/dataglance) ·
[nacheck](https://github.com/AnmolAdhikari/nacheck) ·
[pandas-mergeguard](https://github.com/AnmolAdhikari/pandas-mergeguard) ·
[simpsonscan](https://github.com/AnmolAdhikari/simpsonscan) ·
[chartaudit](https://github.com/AnmolAdhikari/chartaudit) ·
[gapnet](https://github.com/AnmolAdhikari/gapnet) ·
[cheatcheck](https://github.com/AnmolAdhikari/cheatcheck) ·
[lookcheck](https://github.com/AnmolAdhikari/lookcheck).

MIT licence. The word list comes from [Nepali_nlp](https://github.com/sushil79g/Nepali_nlp) by Sushil Ghimire
(MIT); see [NOTICE.md](NOTICE.md).
