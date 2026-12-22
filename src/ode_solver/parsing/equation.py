"""Denklemin tamamını okuyup ``M dx + N dy = 0`` biçimine getirir.

Kabul edilen yazımlar::

    (x^2+y^2)/(2xy)             y' = ... demek
    y' = (x^2+y^2)/(2xy)
    dy/dx = -y*cosx
    y' + 3y/x = x^3             y' denklemin herhangi bir yerinde olabilir
    (x^2+y^2)dx - 2xy dy = 0
    M ve N iki ayrı metin olarak
"""

import re

import sympy as sp

from ..equation import FirstOrderODE
from ..errors import ParseError
from .expression import parse_expression
from .normalize import normalize
from .vocabulary import DX, DY, Y_PRIME

DIFFERENTIAL = r"d\s*[xy](?![a-z])"


def parse_equation(text, second_text=""):
    """Metni okuyup :class:`FirstOrderODE` döndürür.

    ``second_text`` doluysa ``text`` M, ``second_text`` N olarak okunur.
    """
    text, second_text = normalize(text), normalize(second_text)
    if text and second_text:
        return _parse_coefficients(text, second_text)

    text = text or second_text
    if not text:
        raise ParseError("Denklem kutusu boş.")

    left, right = _split_sides(text)
    left = _mark_derivatives(left)
    right = _mark_derivatives(right) if right is not None else None

    full_text = left + (right or "")
    has_derivative = "Yp" in full_text
    if re.search(DIFFERENTIAL, full_text):
        if has_derivative:
            raise ParseError("dx ya da dy'yi y' ile birlikte kullanma.")
        return _parse_differential_form(left, right)
    return _parse_derivative_form(left, right, has_derivative)


def _parse_coefficients(m_text, n_text):
    m_text = re.sub(r"^m\s*(\(\s*x\s*,\s*y\s*\))?\s*=", "", m_text)
    n_text = re.sub(r"^n\s*(\(\s*x\s*,\s*y\s*\))?\s*=", "", n_text)
    if "=" in m_text + n_text or "'" in m_text + n_text:
        raise ParseError(
            "İki kutu doluysa üstte sadece M, altta sadece N olmalı. "
            "Tüm denklemi yazacaksan alt kutuyu boş bırak."
        )

    m_text = re.sub(r"\*?\s*d\s*x\s*$", "", m_text)
    n_text = re.sub(r"\*?\s*d\s*y\s*$", "", n_text)
    if re.search(DIFFERENTIAL, m_text + n_text):
        raise ParseError("M kutusunda sadece sonda dx, N kutusunda sadece sonda dy olabilir.")
    return FirstOrderODE(parse_expression(m_text), parse_expression(n_text))


def _split_sides(text):
    if text.count("=") > 1:
        raise ParseError(
            "Birden fazla '=' var. Tek denklem yaz, başlangıç koşulu (y(0)=1) yazma."
        )
    if "=" not in text:
        return text, None
    left, right = text.split("=")
    if not left.strip() or not right.strip():
        raise ParseError("'=' işaretinin bir tarafı boş.")
    return left, right


def _mark_derivatives(text):
    """``y'`` ve ``dy/dx`` yazımlarını Yp yer tutucusuna çevirir."""
    text = re.sub(r"d\s*y\s*/\s*d\s*x", " Yp ", text)
    text = re.sub(r"d\s*x\s*/\s*d\s*y", " (1/Yp) ", text)
    return re.sub(r"y\s*'", " Yp ", text)


def _mark_differentials(text):
    """``dx`` ve ``dy`` yazımlarını DX ve DY yer tutucularına çevirir."""
    text = re.sub(rf"\*\s*(?={DIFFERENTIAL})", " ", text)
    for name in "xy":
        marker = f"D{name.upper()}"
        # Başta ya da + - ( = işaretinden sonra katsayı 1'dir.
        text = re.sub(
            rf"(^|[-+(=])(\s*)d\s*{name}(?![a-z])", rf"\g<1>\g<2>1*{marker} ", text
        )
        text = re.sub(rf"d\s*{name}(?![a-z])", f" *{marker} ", text)
    return text


def _parse_differential_form(left, right):
    expression = parse_expression(_mark_differentials(left))
    if right is not None:
        expression -= parse_expression(_mark_differentials(right))

    M = sp.simplify(sp.diff(expression, DX))
    N = sp.simplify(sp.diff(expression, DY))
    if M.has(DX, DY) or N.has(DX, DY) or M == 0 or N == 0:
        raise ParseError("dx ve dy'li yazım anlaşılamadı. Örnek: (x^2+y^2)dx - 2xy dy = 0")

    # x^2 + y^2 dx gibi parantezi unutulmuş yazımlarda açıkta terim kalır.
    if sp.simplify(expression.subs({DX: 0, DY: 0})) != 0:
        raise ParseError(
            "Bazı terimlerin yanında dx ya da dy yok, parantez unutulmuş olabilir. "
            "Örnek: (x^2+y^2)dx + xy dy = 0"
        )
    return FirstOrderODE(M, N)


def _parse_derivative_form(left, right, has_derivative):
    notes = ()
    if right is None and has_derivative:
        right = "0"
        notes = ("Not: '=' yazılmamış, denklem '... = 0' olarak alındı.",)

    if right is None:
        slope = parse_expression(left)
    else:
        slope = _solve_for_derivative(parse_expression(left) - parse_expression(right))

    # Kesri M ve N'ye bölmek, M = f ve N = -1 almaktan daha iyi: integrasyon
    # çarpanı yöntemi (x^2+y^2)/(2xy) gibi denklemlerde ancak böyle sonuç veriyor.
    numerator, denominator = sp.fraction(sp.together(slope))
    return FirstOrderODE(numerator, -denominator, notes)


def _solve_for_derivative(expression):
    """``a*y' + b = 0`` eşitliğinden ``y'`` değerini bulur."""
    if not expression.has(Y_PRIME):
        raise ParseError("Denklemde y' ya da dy/dx bulunamadı. Örnek: y' = x + y")

    coefficient = sp.diff(expression, Y_PRIME)
    if coefficient.has(Y_PRIME):
        # dx/dy = x gibi yazımlarda y' paydadadır, paya bakmak yeterli.
        expression = sp.numer(sp.together(expression))
        coefficient = sp.diff(expression, Y_PRIME)
    if coefficient.has(Y_PRIME) or coefficient == 0:
        raise ParseError("y' birinci dereceden olmalı (y'^2 gibi olamaz).")

    slope = -expression.subs(Y_PRIME, 0) / coefficient
    return slope if coefficient == 1 else sp.simplify(slope)
