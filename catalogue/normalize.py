"""The key a product is indexed under, and the text a person sees.

Arabic gives the same word several spellings: the alef arrives with a hamza
above, below, with a madda, or bare; the taa marbuta is written as a haa by half
the country; the alef maqsura is written as a yaa. A search box that only matches
the exact spelling is a search box that loses the customer. Everything here turns
a display string into one stable key, and nothing here changes what is shown.
"""

import unicodedata

# The letters that have more than one way of being typed.
_LETTERS = {
    "أ": "ا",  # alef with hamza above
    "إ": "ا",  # alef with hamza below
    "آ": "ا",  # alef with madda
    "ٱ": "ا",  # alef wasla
    "ة": "ه",  # taa marbuta, written as haa
    "ى": "ي",  # alef maqsura, written as yaa
    "ؤ": "و",  # waw with hamza
    "ئ": "ي",  # yaa with hamza
    "ء": "",   # a lone hamza is dropped
}

# Diacritics (fatha, damma, kasra, shadda, sukun...), the dagger alef, and the
# tatweel people stretch words with when they type.
_DROP = set(range(0x064B, 0x0653)) | {0x0670, 0x0640}

_DIGITS = {chr(0x0660 + i): str(i) for i in range(10)}   # ٠١٢...
_DIGITS.update({chr(0x06F0 + i): str(i) for i in range(10)})  # ۰۱۲...


def normalise(text: str) -> str:
    """The key: lower case, Arabic letters unified, marks and tatweel dropped."""
    if not isinstance(text, str):
        raise TypeError("normalise takes text")
    folded = unicodedata.normalize("NFC", text)
    out = []
    for character in folded:
        if ord(character) in _DROP:
            continue
        character = _LETTERS.get(character, character)
        character = _DIGITS.get(character, character)
        out.append(character)
    # collapse runs of spaces so "two  words" and "two words" share a key
    return " ".join("".join(out).lower().split())


def fold_digits(text: str) -> str:
    """Arabic-Indic and Persian digits to ASCII, for anything that has to be a number."""
    return "".join(_DIGITS.get(character, character) for character in str(text))


def display_key(text: str) -> str:
    """What is shown: the text as it was written, with runs of space collapsed."""
    return " ".join(str(text).split())
