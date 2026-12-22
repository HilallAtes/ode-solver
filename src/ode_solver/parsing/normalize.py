"""Farklı klavye ve yazım alışkanlıklarını tek biçime getirir."""

import re

from ..errors import ParseError

CHARACTER_MAP = {
    "’": "'", "′": "'", "´": "'", "`": "'",
    "−": "-", "–": "-", "—": "-",
    "·": "*", "×": "*",
    "²": "^2", "³": "^3",
    "√": " sqrt ", "π": " pi ",
}


def normalize(text):
    """Özel karakterleri, büyük harfleri ve ``y(x)`` yazımını düzeltir."""
    for old, new in CHARACTER_MAP.items():
        text = text.replace(old, new)
    text = text.strip().lower()

    # Virgüllü ondalık: 0,5 -> 0.5
    text = re.sub(r"(\d),(\d)", r"\1.\2", text)

    if text.count("|") % 2 == 1:
        raise ParseError("Mutlak değer çizgisi '|' eksik. Örnek: ln|x| ya da abs(x)")
    text = re.sub(r"\|([^|]*)\|", r"abs(\1)", text)

    # y'(x) -> y' ve y(x) -> y
    text = re.sub(r"y\s*'\s*\(\s*x\s*\)", "y'", text)
    text = re.sub(r"y\s*\(\s*x\s*\)", "y", text)

    if re.search(r"y\s*'\s*'", text) or '"' in text:
        raise ParseError("Sadece birinci mertebe denklemler çözülüyor (y'' olamaz).")
    return text
