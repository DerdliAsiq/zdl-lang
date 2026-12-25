"""Metin kütüphaneleri."""

from ..runtime import to_string
from . import Native


class Match(Native):
    """Bir eşleşme: metni, yeri ve grupları."""

    def __init__(self, found):
        self.text = found.group()
        self.start, self.end = found.span()
        self.groups = list(found.groups())
        self.names = found.groupdict()

    def __str__(self):
        return self.text


def regex():  # Python: re
    import re

    def pattern(text, ignore_case, multiline, dot_all):
        return re.compile(text, (re.I if ignore_case else 0) | (re.M if multiline else 0)
                          | (re.S if dot_all else 0))

    def one(found):
        return found and Match(found)

    def find(pattern_text, text, ignore_case=False, multiline=False, dot_all=False):
        return one(pattern(pattern_text, ignore_case, multiline, dot_all).search(text))

    def match(pattern_text, text, ignore_case=False, multiline=False, dot_all=False):
        return one(pattern(pattern_text, ignore_case, multiline, dot_all).match(text))

    def full(pattern_text, text, ignore_case=False, multiline=False, dot_all=False):
        return one(pattern(pattern_text, ignore_case, multiline, dot_all).fullmatch(text))

    def test(pattern_text, text, ignore_case=False, multiline=False, dot_all=False):
        return bool(pattern(pattern_text, ignore_case, multiline, dot_all).search(text))

    def find_all(pattern_text, text, ignore_case=False, multiline=False, dot_all=False):
        found = pattern(pattern_text, ignore_case, multiline, dot_all).finditer(text)
        return [Match(m) for m in found]

    def replace(pattern_text, new, text, count=0, ignore_case=False, multiline=False,
                dot_all=False):
        change = (lambda m: to_string(new(Match(m)))) if callable(new) else new
        return pattern(pattern_text, ignore_case, multiline, dot_all).sub(change, text, count)

    def split(pattern_text, text, count=0, ignore_case=False, multiline=False, dot_all=False):
        return pattern(pattern_text, ignore_case, multiline, dot_all).split(text, count)

    return {"find": find, "match": match, "full": full, "test": test, "find_all": find_all,
            "replace": replace, "split": split, "escape": lambda text: re.escape(text),
            "Match": Match}


def letters():  # Python: string
    import string
    return {"lower": string.ascii_lowercase, "upper": string.ascii_uppercase,
            "all": string.ascii_letters, "digits": string.digits,
            "hex_digits": string.hexdigits, "octal_digits": string.octdigits,
            "punctuation": string.punctuation, "whitespace": string.whitespace,
            "printable": string.printable}


def paragraph():  # Python: textwrap
    import textwrap
    return {
        "wrap": lambda text, width=70: textwrap.wrap(text, width),
        "fill": lambda text, width=70: textwrap.fill(text, width),
        "shorten": lambda text, width, ending=" ...": textwrap.shorten(
            text, width, placeholder=ending),
        "indent": lambda text, prefix="    ": textwrap.indent(text, prefix),
        "dedent": lambda text: textwrap.dedent(text),
    }


def compare():  # Python: difflib
    import difflib

    def unified(old, new, old_name="old", new_name="new"):
        return "\n".join(difflib.unified_diff(old.splitlines(), new.splitlines(),
                                              old_name, new_name, lineterm=""))

    return {
        "ratio": lambda a, b: difflib.SequenceMatcher(None, a, b).ratio(),
        "closest": lambda word, words, count=3, cutoff=0.6: difflib.get_close_matches(
            word, words, count, cutoff),
        # `?` satırları yalnızca konum işaretidir
        "lines": lambda old, new: [line for line in difflib.ndiff(
            old.splitlines(), new.splitlines()) if not line.startswith("?")],
        "unified": unified,
    }


def unicode():  # Python: unicodedata
    import unicodedata

    def strip_accents(text):
        parts = unicodedata.normalize("NFD", text)
        return unicodedata.normalize("NFC", "".join(
            c for c in parts if not unicodedata.combining(c)))

    return {
        "name": lambda char: unicodedata.name(char),
        "char": lambda name: _lookup(unicodedata, name),
        "category": lambda char: unicodedata.category(char),
        "normalize": lambda text, form="NFC": unicodedata.normalize(form, text),
        "strip_accents": strip_accents,
    }


def _lookup(unicodedata, name):
    try:
        return unicodedata.lookup(name)
    except KeyError:
        raise ValueError(f"unknown character name '{name}'") from None
