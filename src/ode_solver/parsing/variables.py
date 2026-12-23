"""``dN/dt`` gibi başka harflerle yazılan denklemleri x ve y'ye çevirir."""

import re

from ..equation import Names
from ..errors import ParseError
from .vocabulary import FUNCTION_PATTERN

DERIVATIVE = re.compile(
    r"[dD]\s*\^?\s*[2-9]?\s*([A-Za-z])\s*\)?\s*/\s*\(?\s*[dD]\s*([A-Za-z])(?![A-Za-z])"
)
DIFFERENTIAL = re.compile(r"[dD]\s*([A-Za-z])(?![A-Za-z(])")
PRIME = re.compile(r"([A-Za-z])\s*'")
# Fonksiyon adlarının içindeki harflere dokunmamak için önce onlar aranır.
TOKEN = re.compile(rf"(?i:{FUNCTION_PATTERN}|pi)|[A-Za-z]")


def rename_variables(text):
    """``(metin, Names)`` döndürür; metin artık x ve y ile yazılmıştır."""
    independent, dependent = _detect(text)
    if {independent.lower(), dependent.lower()} <= {"x", "y"} and dependent.lower() == "y":
        return text, Names()

    # T ve t gibi yalnız büyüklüğüyle ayrılan harfler karıştırılmamalı.
    same_letter = independent.lower() == dependent.lower()
    mapping = {independent: "x", dependent: "y"}
    if not same_letter:
        mapping = {
            variant: target
            for name, target in mapping.items()
            for variant in (name.lower(), name.upper())
        }

    def translate(match):
        token = match.group()
        if len(token) > 1:
            return token
        if token in mapping:
            return mapping[token]
        if token.lower() in ("x", "y"):
            raise ParseError(
                f"Denklem {dependent} ve {independent} ile yazılmış ama içinde {token} de var."
            )
        return token

    return TOKEN.sub(translate, text), Names(independent, dependent)


def rename_independent(text, names):
    """Yalnız bağımsız değişkeni x'e çevirir: ``t·e^t`` -> ``x·e^x``."""
    return TOKEN.sub(
        lambda match: "x" if match.group() == names.independent else match.group(), text
    )


def _detect(text):
    """Bağımsız ve bağımlı değişkenin adını yazımdan çıkarır."""
    match = DERIVATIVE.search(text)
    if match:
        dependent, independent = match.groups()
        # dx/dy = ... yazımında da y, x'in fonksiyonu olarak ele alınır.
        if (dependent.lower(), independent.lower()) == ("x", "y"):
            return "x", "y"
        return independent, dependent

    letters = {token for token in TOKEN.findall(text) if len(token) == 1}
    match = PRIME.search(text)
    if match:
        dependent = match.group(1)
        uses_t = "t" in letters - {dependent} and not letters & {"x", "X"} - {dependent}
        independent = "t" if uses_t or dependent.lower() not in ("y", "u") else "x"
        return independent, dependent

    differentials = [name for name in DIFFERENTIAL.findall(text) if name.lower() != "y"]
    if "t" in differentials:
        others = [name for name in DIFFERENTIAL.findall(text) if name != "t"]
        return "t", others[0] if others else "y"

    if "t" in letters and not letters & {"x", "X"}:
        return "t", "y"
    return "x", "y"
