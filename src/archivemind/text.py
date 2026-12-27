"""Urdu and English text handling."""

import re
import unicodedata
from datetime import date

# Arabic code points that look like Urdu letters but do not match them in search.
LETTERS = str.maketrans({"ي": "ی", "ى": "ی", "ك": "ک", "ه": "ہ", "ة": "ۃ", "ـ": None})
DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
INVISIBLE = re.compile("[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]")
MONTHS = {
    name: number
    for number, names in enumerate(
        [
            ("january", "جنوری"),
            ("february", "فروری"),
            ("march", "مارچ"),
            ("april", "اپریل"),
            ("may", "مئی"),
            ("june", "جون"),
            ("july", "جولائی"),
            ("august", "اگست"),
            ("september", "ستمبر"),
            ("october", "اکتوبر"),
            ("november", "نومبر"),
            ("december", "دسمبر"),
        ],
        1,
    )
    for name in names
}
DATE = re.compile(r"\b(\d{1,2})\s+([^\W\d_]+),?\s+(\d{4})\b")


def normalise(text: str) -> str:
    """One spelling per letter, plain digits, no vowel marks or invisible characters."""
    text = INVISIBLE.sub("", unicodedata.normalize("NFKC", text)).translate(LETTERS)
    text = unicodedata.normalize("NFC", text).translate(DIGITS)
    text = "".join(c for c in text if not ("\u064b" <= c <= "\u0652" or c == "\u0670"))
    lines = (re.sub(r"[^\S\n]+", " ", line).strip() for line in text.splitlines())
    return "\n".join(line for line in lines if line)


def language(text: str) -> str:
    arabic = len(re.findall(r"[\u0600-\u06ff]", text))
    latin = len(re.findall(r"[A-Za-z]", text))
    if not arabic + latin:
        return "unknown"
    share = arabic / (arabic + latin)
    return "urdu" if share > 0.7 else "english" if share < 0.3 else "mixed"


def find_date(text: str) -> str | None:
    for day, month, year in DATE.findall(text):
        if number := MONTHS.get(month.lower()):
            try:
                return date(int(year), number, int(day)).isoformat()
            except ValueError:
                continue
    return None


def quality(text: str) -> float:
    """Share of tokens that look like words. Low values suggest poor OCR."""
    tokens = text.split()
    good = [t for t in tokens if re.fullmatch(r"\W*(?:[^\W\d_]+(?:['’-][^\W\d_]+)*|\d+)\W*", t)]
    return round(len(good) / len(tokens), 3) if tokens else 0.0
