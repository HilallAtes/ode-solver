"""``y(0) = 1, y'(0) = 2`` gibi başlangıç koşullarını okur."""

import re

from ..equation import Condition
from ..errors import ParseError
from .expression import parse_expression

CONDITION = re.compile(r"y\s*('*)\s*\(\s*(?:x\s*=\s*)?([^()=,;]*(?:\([^()]*\))?)\s*\)\s*=")
SEPARATORS = " \t\n,;.&"


def split_conditions(text):
    """Metni ``(denklem, koşullar)`` olarak ayırır."""
    matches = [match for match in CONDITION.finditer(text) if text[: match.start()].strip()]
    if not matches:
        return text, ()
    equation = _strip_separators(text[: matches[0].start()])
    return equation, parse_conditions(text[matches[0].start() :])


def parse_conditions(text):
    """Yalnızca koşullardan oluşan metni okur."""
    text = _strip_separators(text)
    if not text:
        return ()
    matches = list(CONDITION.finditer(text))
    if not matches or matches[0].start() != 0:
        raise ParseError("Başlangıç koşulu anlaşılamadı. Örnek: y(0) = 1, y'(0) = 2")

    ends = [match.start() for match in matches[1:]] + [len(text)]
    conditions = tuple(
        Condition(
            order=len(match.group(1)),
            point=_parse_number(match.group(2)),
            value=_parse_number(_strip_separators(text[match.end() : end])),
        )
        for match, end in zip(matches, ends, strict=True)
    )
    orders = [condition.order for condition in conditions]
    if len(set(orders)) != len(orders):
        raise ParseError("Aynı koşul iki kez yazılmış.")
    return conditions


def _strip_separators(text):
    text = text.strip(SEPARATORS)
    # "y(0)=1 ve y'(0)=2" ya da "..., with y(0)=1"
    return re.sub(r"\s(ve|and|with|iken|için)$", "", text).strip(SEPARATORS)


def _parse_number(text):
    value = parse_expression(text) if text.strip() else None
    if value is None or value.free_symbols:
        raise ParseError(f"Başlangıç koşulunda sayı olmalı: '{text.strip()}'")
    return value
