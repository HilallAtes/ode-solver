"""Tek bir matematiksel ifadeyi SymPy ifadesine çevirir."""

import re

import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    rationalize,
    standard_transformations,
)

from ..errors import ParseError
from .checks import (
    check_division,
    check_parentheses,
    check_powers_and_arguments,
    check_symbols,
)
from .vocabulary import FUNCTION_PATTERN, NAMESPACE

TRANSFORMATIONS = standard_transformations + (
    implicit_multiplication_application,
    convert_xor,
    rationalize,
)


def _expand_function_power(match):
    """``sin^2x`` yazımını ``(sin(x))^2`` yapar."""
    name, power, argument = match.groups()
    if not argument.startswith("("):
        argument = f"({argument})"
    return f" ({name}{argument})^{power}"


def _add_function_parentheses(text):
    """``sinxcosx`` yazımını ``sin(x) cos(x)`` yapar."""
    return re.sub(
        rf"({FUNCTION_PATTERN})\s*(\d*[xy])(?=$|[^a-zA-Z0-9_(]|{FUNCTION_PATTERN})",
        r"\1(\2)",
        text,
    )


def parse_expression(text):
    """``x^2 sinx`` gibi bir metni SymPy ifadesine çevirir.

    Metin belirsizse ya da okunamıyorsa :class:`ParseError` verir.
    """
    # Çarpma noktası: x.e^x (0.5 gibi sayılara dokunmadan)
    text = re.sub(r"(?<!\d)\.(?!\d)", "*", text)
    check_parentheses(text)
    if "," in text:
        raise ParseError("Virgül anlaşılmadı. Ondalık için 0.5 yaz; başlangıç koşulu yazma.")

    # tan^-1(x) -> arctan(x)
    text = re.sub(r"(sin|cos|tan)\s*\^\s*\(?\s*-\s*1\s*\)?", r"arc\1", text)
    check_division(text)

    text = text.replace("pi", " pi ")
    text = re.sub(f"({FUNCTION_PATTERN})", r" \1", text)
    text = re.sub(
        rf"({FUNCTION_PATTERN})\s*\^\s*(\d+)\s*(\([^()]*\)|\d*[xy])",
        _expand_function_power,
        text,
    )
    check_powers_and_arguments(text)
    text = _add_function_parentheses(text)

    try:
        expression = parse_expr(text, transformations=TRANSFORMATIONS, local_dict=NAMESPACE)
    except Exception as error:
        # SymPy yazım hatasına göre çok farklı istisnalar fırlatıyor.
        raise ParseError(
            "Yazım hatası: işaretleri kontrol et (sonda + kalmış ya da "
            "iki işaret yan yana olabilir)."
        ) from error
    if not isinstance(expression, sp.Expr):
        raise ParseError("İfade anlaşılamadı.")

    check_symbols(expression)
    return expression
