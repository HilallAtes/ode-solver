"""Farklı klavye ve yazım alışkanlıklarını tek biçime getirir."""

import re

from ..errors import ParseError

CHARACTER_MAP = {
    "’": "'", "′": "'", "´": "'", "`": "'", "″": "''", "”": "''", "“": "''", '"': "''",
    "−": "-", "–": "-", "—": "-",
    "·": "*", "×": "*",
    "²": "^2", "³": "^3", "⁴": "^4",
    "√": " sqrt ", "π": " pi ",
    "[": "(", "]": ")", "{": "(", "}": ")",
}


def replace_characters(text):
    """Telefon ya da belgeden gelen işaretleri klavyedeki karşılığına çevirir."""
    for old, new in CHARACTER_MAP.items():
        text = text.replace(old, new)
    return text.strip()


def normalize(text):
    """Büyük harfleri, virgüllü sayıları ve ``y(x)`` yazımını düzeltir."""
    text = replace_characters(text).lower()

    # Virgüllü ondalık: 0,5 -> 0.5
    text = re.sub(r"(\d),(\d)", r"\1.\2", text)

    if text.count("|") % 2 == 1:
        raise ParseError("Mutlak değer çizgisi '|' eksik. Örnek: ln|x| ya da abs(x)")
    text = re.sub(r"\|([^|]*)\|", r"abs(\1)", text)

    # y''(x) -> y'' ve y(x) -> y
    return re.sub(r"y\s*('*)\s*\(\s*x\s*\)", r"y\1", text)
