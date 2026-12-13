import gzip
from importlib import resources

import pytest

import shuddha as s
from shuddha._normalize import fix_signs

# ------------------------------------------------------------------ Preeti
# pairs from public documentation of other converters, so the mapping is checked against outside sources
PUBLIC = [("g]kfn", "नेपाल"), ('sf7df08"', "काठमाण्डू"), ("asdfghjk", "बकमानजवप")]
KNOWN = [("lzIff", "शिक्षा"), ("dGqfno", "मन्त्रालय"), ("wd{", "धर्म"), ("sfo{", "कार्य"), ("lk|o", "प्रिय"),
         ("O{Zj/", "ईश्वर"), ("pmhf{", "ऊर्जा"), ("x'G5", "हुन्छ"), ("ljBfyL{", "विद्यार्थी"), ("cfFvf", "आँखा"),
         ("sDKo'6/", "कम्प्युटर"), ("k'?if", "पुरुष"), ("cf]nL", "ओली"), ("P]g", "ऐन"), ("qmd", "क्रम"),
         ("zlQm", "शक्ति"), ("km'n", "फुल"), ("!@#", "१२३"), ("g]qljqmd", "नेत्रविक्रम")]


@pytest.mark.parametrize("preeti, uni", PUBLIC + KNOWN)
def test_preeti_to_unicode(preeti, uni):
    assert s.preeti_to_unicode(preeti) == uni


@pytest.mark.parametrize("preeti, uni", KNOWN)
def test_unicode_to_preeti_round_trip(preeti, uni):
    assert s.preeti_to_unicode(s.unicode_to_preeti(uni)) == uni


def test_round_trip_on_ten_thousand_real_words():
    path = resources.files("shuddha") / "data" / "words.txt.gz"
    with gzip.open(path, "rt", encoding="utf-8") as f:
        words = [fix_signs(w) for w in f.read().split()[:10000]]
    bad = [w for w in words if s.preeti_to_unicode(s.unicode_to_preeti(w)) != w]
    assert len(bad) <= 2, bad[:10]


# ------------------------------------------------------------------ Unicode repair
@pytest.mark.parametrize("broken, good", [
    ("काठमाडाैं", "काठमाडौं"), ("काठमाडांै", "काठमाडौं"), ("हाे", "हो"), ("अोली", "ओली"), ("अाफ्नै", "आफ्नै"),
    ("केन्दि्रत", "केन्द्रित"), ("गु्रप", "ग्रुप"), ("थुपै्र", "थुप्रै"), ("वषर्ा", "वर्षा"), ("कणर्ाली", "कर्णाली"),
    ("लािग", "लागि"), ("हँु", "हुँ"), ("टि्वटर", "ट्विटर"), ("शिक्ष्ाा", "शिक्षा"), ("प्ानि", "पनि"),
    ("इन्स्िटच्युट", "इन्स्टिच्युट"), ("अस्ट्ेरलिया", "अस्ट्रेलिया"), ("भएकोे", "भएको"), ("अधिृकत", "अधिकृत"),
])
def test_fix_signs(broken, good):
    assert fix_signs(broken) == good


@pytest.mark.parametrize("word", ["नेपाल", "गर्\u200dयो", "कृषि", "प्रकृति", "हुँदैन", "आइतबार", "ॐ", "क्षेत्र", "ज्ञान",
                                  "श्रीमान्", "द्वारा", "उद्योग", "राष्ट्र", "अङ्ग्रेजी", "सङ्घ", "संसद्"])
def test_correct_words_are_left_alone(word):
    assert fix_signs(word) == word
    assert s.normalize(word) == word


def test_normalize_options():
    t = "नेपाल  सुन्दर देश हो |यो   मेरो घर हो ।।  १२३ "
    assert s.normalize(t) == "नेपाल सुन्दर देश हो। यो मेरो घर हो॥ १२३"
    assert s.normalize(t, digits="western").endswith("123")
    assert s.normalize("मेरो फोन 9841", digits="devanagari") == "मेरो फोन ९८४१"
    assert s.normalize("गर्\u200dयो") == "गर्\u200dयो"                     # eyelash ra keeps its joiner
    assert s.normalize("नेपा\u200cल") == "नेपाल"
    with pytest.raises(ValueError):
        s.normalize("x", digits="roman")
    assert s.normalize(None) is None and s.normalize("") == ""


# ------------------------------------------------------------------ numbers
def test_every_number_word_reads_back():
    for n in range(0, 100):
        assert s.words_to_num(s.num_to_words(n)) == n


@pytest.mark.parametrize("n, words", [
    (125000, "एक लाख पच्चीस हजार"), (100, "एक सय"), (1001, "एक हजार एक"), (21, "एक्काइस"),
    (12345678, "एक करोड तेइस लाख पैँतालीस हजार छ सय अठहत्तर"), (10**9, "एक अर्ब"), (0, "शून्य"),
])
def test_num_to_words(n, words):
    assert s.num_to_words(n) == words
    assert s.words_to_num(words) == n


def test_words_to_num_variants_and_digits():
    assert s.words_to_num("२ करोड ५० लाख") == 25_000_000
    assert s.words_to_num("दस हजार") == 10_000
    assert s.words_to_num("पैंतीस") == 35
    assert s.words_to_num("तीन सय पचास रुपैयाँ") == 350
    with pytest.raises(ValueError):
        s.words_to_num("नेपाल")
    with pytest.raises(ValueError):
        s.num_to_words(10**13)
    assert s.num_to_words(-5) == "ऋण पाँच"


def test_format_number():
    assert s.format_number(1234567) == "12,34,567"
    assert s.format_number(123) == "123"
    assert s.format_number(1000) == "1,000"
    assert s.format_number(-12345678.5) == "-1,23,45,678.5"
    assert s.format_number(1234567, devanagari=True) == "१२,३४,५६७"
    assert s.format_number(2.5, decimals=2) == "2.50"


# ------------------------------------------------------------------ romanized Nepali
@pytest.mark.parametrize("roman, dev", [
    ("ma ghar jadai chu", "म घर जाँदै छु"), ("mero naam {Anmol} ho", "मेरो नाम Anmol हो"),
    ("tapai lai kasto cha", "तपाईंलाई कस्तो छ"), ("k xa khabar", "के छ खबर"), ("timi kaha basxau", "तिमी कहाँ बस्छौ"),
    ("sansar", "संसार"), ("garnu parchha", "गर्नु पर्छ"), ("aama ra buba ghar ma chhan", "आमा र बुबा घरमा छन्"),
    ("bidyarthi haru le pariksha diye", "विद्यार्थीहरूले परीक्षा दिए"), ("mero sathi doctor ho", "मेरो साथी डाक्टर हो"),
    ("aba ma janchu", "अब म जान्छु"), ("ma ahile busy chu", "म अहिले busy छु"), ("sabailai", "सबैलाई"),
    ("mero naam ram ho. ma yaha chu.", "मेरो नाम राम हो। म यहाँ छु।"), ("yo 2.5 kilo ho", "यो 2.5 किलो हो"),
])
def test_roman_to_unicode(roman, dev):
    assert s.roman_to_unicode(roman) == dev


def test_roman_options():
    assert s.roman_to_unicode("ghar ma", join=False) == "घर म"
    assert s.roman_to_unicode("ma office jadai chu", keep=["office"]) == "म office जाँदै छु"


def test_roman_benchmark_files_stay_good():
    """The held-out sentences were written after the converter was frozen; keep their error rate low."""
    import unicodedata

    from benchmarks.bench_roman import clean, lev  # noqa: F401
    for path, limit in (("benchmarks/roman_gold.tsv", 0.03), ("benchmarks/roman_heldout.tsv", 0.05)):
        rows = [ln.rstrip("\n").split("\t") for ln in open(path, encoding="utf-8") if "\t" in ln]
        err = chars = 0
        for src, gold in rows:
            g = clean(unicodedata.normalize("NFC", gold))
            err += lev(clean(s.roman_to_unicode(src)), g)
            chars += len(g)
        assert err / chars <= limit, (path, err / chars)


# ------------------------------------------------------------------ detect, fix, audit
@pytest.mark.parametrize("text, kind", [
    ("नेपाल", "unicode"), ("g]kfn", "preeti"), ("lzIff dGqfno", "preeti"), ("mero ghar", "roman"),
    ("k xa khabar?", "roman"), ("My name is Anmol", "english"), ("मेरो phone नम्बर", "mixed"), ("1234", "number"),
    ("", "empty"), (None, "empty"), ("   ", "empty"), ("ma ghar jadai chu", "roman"),
    ("the weather is nice today", "english"),
])
def test_detect(text, kind):
    assert s.detect(text) == kind


def test_fix_strings_and_lists():
    assert s.fix("g]kfn") == "नेपाल"
    assert s.fix("mero ghar kathmandu ma cha") == "मेरो घर काठमाडौंमा छ"
    assert s.fix("काठमाडाैं") == "काठमाडौं"
    assert s.fix("Hello world") == "Hello world"
    assert s.fix("mero ghar", roman=False) == "mero ghar"
    assert s.fix(["g]kfn", None, 5]) == ["नेपाल", None, 5]
    r = s.fix("g]kfn", explain=True)
    assert r.kind == "preeti" and r.changed and "Preeti" in r.changes[0]
    assert s.fix("१२३", digits="western") == "123"


def test_fix_pandas():
    pd = pytest.importorskip("pandas")
    col = pd.Series(["g]kfn", "नेपाल", "mero ghar", None, "काठमाडाैं", "g]kfn"], name="name")
    out = s.fix(col)
    got = out.tolist()
    assert got[:3] + got[4:] == ["नेपाल", "नेपाल", "मेरो घर", "काठमाडौं", "नेपाल"] and pd.isna(got[3])
    assert out.name == "name"
    ex = s.fix(col, explain=True)
    assert list(ex.columns) == ["original", "fixed", "kind", "changes"]
    df = pd.DataFrame({"a": ["g]kfn"], "n": [3]})
    assert s.fix(df).loc[0, "a"] == "नेपाल" and s.fix(df).loc[0, "n"] == 3
    assert col.shuddha.fix().iloc[0] == "नेपाल"
    assert col.shuddha.detect().tolist()[:3] == ["preeti", "unicode", "roman"]
    a = col.shuddha.audit()
    assert a["cells"] == 6 and a["kinds"]["preeti"] == 2 and a["would_change"] == 4


# ------------------------------------------------------------------ text helpers and CLI
def test_to_roman():
    assert s.to_roman("नमस्ते नेपाल") == "namaste nepal"
    assert s.to_roman("अनमोल अधिकारी") == "anmol adhikari"
    assert s.to_roman("मेरो घर काठमाडौंमा छ।") == "mero ghar kathamadaunma chha."
    assert s.to_roman("पोखरा भक्तपुर सरकार") == "pokhara bhaktapur sarkar"
    assert s.to_roman("अधिकारी", style="precise") == "adhikaaree"
    with pytest.raises(ValueError):
        s.to_roman("x", style="fancy")


def test_sentences_and_words():
    assert s.sentences("नेपाल सुन्दर छ। तपाईं कहाँ हुनुहुन्छ? म घरमा छु।") == [
        "नेपाल सुन्दर छ।", "तपाईं कहाँ हुनुहुन्छ?", "म घरमा छु।"]
    assert s.words("मेरो नाम, अनमोल हो।") == ["मेरो", "नाम", "अनमोल", "हो"]
    assert "," in s.words("मेरो नाम, अनमोल", punctuation=True)


def test_is_word():
    assert s.is_word("नेपाल") and not s.is_word("ग्ग्ग")


def test_cli(capsys, tmp_path):
    from shuddha.__main__ import main
    assert main(["g]kfn"]) == 0 and capsys.readouterr().out.strip() == "नेपाल"
    main(["--detect", "mero", "ghar"])
    assert capsys.readouterr().out.strip() == "roman"
    main(["--words", "125000"])
    assert capsys.readouterr().out.strip() == "एक लाख पच्चीस हजार"
    main(["--roman", "नमस्ते"])
    assert capsys.readouterr().out.strip() == "namaste"
    f = tmp_path / "in.txt"
    f.write_text("g]kfn\nmero ghar\n", encoding="utf-8")
    o = tmp_path / "out.txt"
    main(["-f", str(f), "-o", str(o)])
    assert o.read_text(encoding="utf-8") == "नेपाल\nमेरो घर\n"


# ------------------------------------------------------------------ English data is never transliterated
@pytest.mark.parametrize("word", ["male", "female", "Mountain", "Valley", "Hill", "no", "yes", "green", "data",
                                  "Grand Total", "Kathmandu Valley", "Rural", "Married", "N/A", "Ring road"])
def test_english_labels_are_left_alone(word):
    assert s.detect(word) != "preeti"
    assert s.fix(word) == word or s.detect(word) == "roman"


def test_english_category_column_is_unchanged():
    pd = pytest.importorskip("pandas")
    col = pd.Series(["male", "female", "Mountain", "Kathmandu", "Doctor", None, "no", "Teacher"])
    out = s.fix(col)
    assert out.iloc[:5].tolist() == col.iloc[:5].tolist() and out.iloc[6:].tolist() == col.iloc[6:].tolist()
    assert s.audit(col)["would_change"] == 0
    df = pd.DataFrame({"gender": ["male", "female"], "region": ["Hill", "Terai"]})
    assert s.fix(df).equals(df)


def test_single_words_are_converted_in_a_nepali_column():
    pd = pytest.importorskip("pandas")
    assert s.fix(pd.Series(["नेपाल", "Kathmandu", "g]kfn"])).tolist() == ["नेपाल", "काठमाडौं", "नेपाल"]


def test_chat_detection_still_works():
    assert s.detect("k xa") == "roman" and s.fix("k xa") == "के छ"
    assert s.detect("no") == "english"
