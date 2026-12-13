"""Flags extracted names and numbers that are not in the transcript as written.

A flag does not mean the value is wrong. It tells the user to check it, for
example when a number spoken as words was turned into digits.
"""
import re
import unicodedata

CHECKED_TYPES = ("name", "number", "amount", "date")
# Marks that suppress a final vowel. Names often lose them when a suffix is
# added, e.g. Tamil "குமார்" appears inside "குமாருக்கு".
VIRAMAS = "्்్್"


def normalise(text: str) -> str:
    text = unicodedata.normalize("NFC", text).casefold()
    # Native digits become 0-9; zero-width joiners are ignored.
    text = "".join(
        str(unicodedata.decimal(c)) if c.isdecimal() else c
        for c in text
        if c not in "‌‍"
    )
    text = re.sub(r"(?<=\d),(?=\d)", "", text)  # 5,000 -> 5000
    return " ".join(text.split())


def _numbers(text: str) -> set[str]:
    """Digit groups, plus groups that were spoken in parts (98765 43210)."""
    joined = re.sub(r"(?<=\d)[ -](?=\d)", "", text)
    return set(re.findall(r"\d+", text)) | set(re.findall(r"\d+", joined))


# A number written in parts, such as 112/3, 12/4B or 14-A.
COMPOUND = r"\d+(?:\s?[/-]\s?(?:\d+[a-z]?\b|[a-z]\b))+"


def restore_compound(value: str, field_type: str, transcript: str) -> str:
    """Give back the full number if the model kept only its first part.

    Acts only when there is no doubt: the transcript has exactly one such
    number starting this way, and never says the short number on its own.
    """
    if field_type != "number" or not value.isdecimal():
        return value
    matches = list(re.finditer(COMPOUND, transcript, re.IGNORECASE))
    full = {
        re.sub(r"\s", "", m.group())
        for m in matches
        if re.match(rf"{value}\s?[/-]", m.group())
    }
    rest = re.sub(COMPOUND, " ", transcript, flags=re.IGNORECASE)
    if len(full) != 1 or value in re.findall(r"\d+", rest):
        return value
    return full.pop()


def _lost_part(value: str, transcript: str) -> bool:
    """True if the value keeps only part of a number like 112/3 or 14-A."""
    compounds = re.findall(COMPOUND, transcript)
    squeezed = re.sub(r"\s", "", value)
    for compound in (re.sub(r"\s", "", c) for c in compounds):
        parts = re.findall(r"\d+", compound)
        if compound not in squeezed and any(p in re.findall(r"\d+", value) for p in parts):
            return True
    return False


def _is_word_char(char: str) -> bool:
    # Letters, vowel signs and digits. Python's \w leaves out Indic vowel signs.
    return unicodedata.category(char)[0] in "LMN"


def found_as_words(value: str, transcript: str) -> bool:
    """True if the value appears as whole words, ignoring punctuation."""
    def words(text: str) -> str:
        kept = "".join(c if _is_word_char(c) or c in "/-" else " " for c in normalise(text))
        return f" {' '.join(kept.split())} "

    return words(value) in words(transcript)


def needs_check(value: str, field_type: str, transcript: str) -> bool:
    if field_type not in CHECKED_TYPES:
        return False
    value, transcript = normalise(value), normalise(transcript)
    digits = re.findall(r"\d+", value)
    if field_type != "name" and digits:
        if _lost_part(value, transcript):
            return True
        spoken = _numbers(transcript)
        whole = "".join(digits)
        return not (whole in spoken or all(part in spoken for part in digits))
    return value.rstrip(VIRAMAS) not in transcript
