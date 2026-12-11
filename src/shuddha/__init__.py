"""shuddha (शुद्ध): clean Nepali text, offline, in one call.

    import shuddha
    shuddha.fix("g]kfn")                       # Preeti font text   -> 'नेपाल'
    shuddha.fix("mero ghar kathmandu ma cha")  # romanized Nepali   -> 'मेरो घर काठमाडौंमा छ'
    shuddha.fix("काठमाडाैं")                    # broken vowel signs -> 'काठमाडौं'
    shuddha.fix(df["name"])                    # a whole pandas column
    shuddha.num_to_words(125000)               # 'एक लाख पच्चीस हजार'

No API key, no internet, no model download: everything runs from rules and a built-in word list.
"""
from ._detect import Fixed, audit, detect, fix
from ._lexicon import is_word
from ._normalize import fix_signs, normalize, to_devanagari_digits, to_western_digits
from ._numbers import format_number, num_to_words, words_to_num
from ._preeti import preeti_to_unicode, unicode_to_preeti
from ._roman import roman_to_unicode
from ._text import sentences, to_roman, words

__version__ = "0.1.0"
__all__ = ["fix", "detect", "audit", "Fixed", "normalize", "fix_signs", "preeti_to_unicode", "unicode_to_preeti",
           "roman_to_unicode", "to_roman", "num_to_words", "words_to_num", "format_number", "to_western_digits",
           "to_devanagari_digits", "sentences", "words", "is_word", "__version__"]

try:                                       # df["col"].shuddha.fix() when pandas is installed
    from . import _accessor  # noqa: F401
except ImportError:                        # pragma: no cover
    pass
