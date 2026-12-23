"""Denklemin tamamını okur.

Kabul edilen yazımlar::

    (x^2+y^2)/(2xy)             y' = ... demek
    y' + 3/x y = x^3            y' denklemin herhangi bir yerinde olabilir
    dy/dx = -y*cosx, y(0) = 1   başlangıç koşulu
    dN/dt = 0.05N               başka harfler
    (x^2+y^2)dx - 2xy dy = 0
    y'' - y' - 2y = 4x^2        d^2y/dx^2 ve y^(4) de olur
    (D^2 + 3D + 2)y = sin2x     D operatörü
"""

import re

import sympy as sp

from ..equation import FirstOrderODE, LinearODE, Names
from ..errors import ParseError
from ..symbols import k, y
from .conditions import parse_conditions, split_conditions
from .expression import parse_expression
from .normalize import normalize, replace_characters
from .variables import rename_independent, rename_variables
from .vocabulary import (
    DX,
    DY,
    HIGHER_DERIVATIVES,
    MAX_ORDER,
    OPERATOR,
    Y_PRIME,
)

DIFFERENTIAL = r"d\s*[xy](?![a-z])"
# Küçük harfe çevirmeden etkilenmeyen, D operatörünün geçici işareti
OPERATOR_MARK = "δ"
OPERATOR_USAGE = re.compile(r"D\s*(\^|[2-9]|[-+)(])|\(\s*D\b")


def parse_equation(text, second_text="", condition_text=""):
    """Metni okuyup :class:`FirstOrderODE` ya da :class:`LinearODE` döndürür.

    ``second_text`` doluysa ``text`` M, ``second_text`` N olarak okunur.
    ``condition_text``, denklemden ayrı yazılmış başlangıç koşullarıdır.
    """
    first = replace_characters(text)
    second = replace_characters(second_text)
    if not first and not second:
        raise ParseError("Denklem kutusu boş.")
    if first and second:
        return _parse_coefficients(normalize(first), normalize(second), condition_text)

    equation, names = rename_variables(_mark_operator(first or second))
    equation, conditions = split_conditions(normalize(equation))
    conditions += _parse_separate_conditions(condition_text, names)

    notes = []
    if names.renamed:
        notes.append(
            f"Not: hesaplarda {names.independent} yerine x, {names.dependent} yerine y yazıldı."
        )
    equation = _resolve_spaced_division(equation, notes)
    left, right = _split_sides(_mark_derivatives(equation))
    options = {"conditions": conditions, "names": names}

    if _is_higher_order(left + (right or "")):
        ode = _parse_linear(left, right, notes, options)
    else:
        ode = _parse_first_order(left, right, notes, options)
    if len(conditions) not in (0, ode.order):
        raise ParseError(
            f"{ode.order}. mertebe denklem için {ode.order} koşul gerekir, "
            f"{len(conditions)} tane yazılmış."
        )
    if any(condition.order >= ode.order for condition in conditions):
        raise ParseError("Koşuldaki türev, denklemin mertebesinden küçük olmalı.")
    return ode


def parse_known_solution(text, names=None):
    """Mertebe indirgemede verilen ``y1`` çözümünü okur; boşsa ``None``.

    ``names`` denklemin harfleridir: denklem t ile yazıldıysa y1 de t ile yazılır.
    """
    text = re.sub(r"^\s*[A-Za-z]\s*_?\s*1?\s*=", "", normalize(text))
    if names is not None:
        text = rename_independent(text, names)
    if not text.strip():
        return None
    solution = parse_expression(text)
    if solution == 0 or solution.has(y):
        raise ParseError("Bilinen çözüm y₁ sadece x'li bir ifade olmalı. Örnek: e^x")
    return solution


# --- Hazırlık ---------------------------------------------------------------


def _mark_operator(text):
    """``(D^2 - 1)y`` içindeki D'yi, dx ve dy'den ayrılsın diye işaretler."""
    if not OPERATOR_USAGE.search(text) or re.search(r"/\s*\(?\s*D", text):
        return text
    text = re.sub(r"D\s*([2-9])", r"D^\1", text)
    return text.replace("D", OPERATOR_MARK)


def _parse_separate_conditions(text, names):
    text = replace_characters(text)
    if not text:
        return ()
    for name, target in ((names.independent, "x"), (names.dependent, "y")):
        text = re.sub(rf"(?<![A-Za-z]){name}(?![A-Za-z])", target, text)
    return parse_conditions(normalize(text))


def _resolve_spaced_division(text, notes):
    """``3/x y`` yazımını defterdeki gibi ``(3/x) y`` okur ve bunu bildirir."""
    pattern = r"([\w.^]+|\))\s*/\s*(x(?:\s*\^\s*\d+)?)[ \t]+(?=y)"
    match = re.search(pattern, text)
    if match:
        written = match.group().strip()
        notes.append(f"Not: '{written} y' ifadesi ({written})·y olarak okundu.")
    return re.sub(pattern, r"\1/\2*", text)


def _split_sides(text):
    if text.count("=") > 1:
        raise ParseError(
            "Birden fazla '=' var. Başlangıç koşulunu y(0) = 1 biçiminde yaz."
        )
    if "=" not in text:
        return text, None
    left, right = text.split("=")
    if not left.strip() or not right.strip():
        raise ParseError("'=' işaretinin bir tarafı boş.")
    return left, right


# --- Türev gösterimleri -----------------------------------------------------


def _mark_derivatives(text):
    """Bütün türev yazımlarını Yp, Y2, Y3, ... yer tutucularına çevirir."""
    # (dy)/(dx) -> dy/dx
    text = re.sub(r"\(\s*(d[^()/]*)\)\s*/\s*\(\s*(d[^()/]*)\)", r" \1/\2 ", text)
    text = re.sub(
        r"d\s*\^?\s*([2-9])\s*y\s*/\s*d\s*x\s*\^?\s*\1", lambda m: f" Y{m.group(1)} ", text
    )
    text = re.sub(r"d\s*y\s*/\s*d\s*x", " Yp ", text)
    text = re.sub(r"d\s*x\s*/\s*d\s*y", " (1/Yp) ", text)
    text = re.sub(r"y\s*('+)", _mark_primes, text)
    text = re.sub(r"y\s*\^\s*\(?\s*iv\b\s*\)?", " Y4 ", text)
    text = text.replace(OPERATOR_MARK, " DOP ")
    return _mark_numbered_derivatives(text)


def _mark_primes(match):
    order = len(match.group(1))
    if order > MAX_ORDER:
        raise ParseError(f"En fazla {MAX_ORDER}. mertebe desteklenir.")
    return " Yp " if order == 1 else f" Y{order} "


def _mark_numbered_derivatives(text):
    """``y^(4)`` ve ``y(4)`` yazımlarını dördüncü türev yapar.

    Denklemde başka yüksek türev yoksa bu yazım kuvvet de olabilir.
    """
    pattern = r"y\s*\^?\s*\(\s*([3-9])\s*\)"
    match = re.search(pattern, text)
    if not match:
        return re.sub(r"y\s*\^\s*\(\s*2\s*\)", " Y2 ", text) if _is_higher_order(text) else text
    if "Yp" in text and not _is_higher_order(text) and len(re.findall(pattern, text)) == 1:
        order = match.group(1)
        raise ParseError(
            f"'{match.group().strip()}' türev mi kuvvet mi? Türev için y{chr(39) * int(order)}, "
            f"kuvvet için y^{order} yaz."
        )
    return re.sub(r"y\s*\^?\s*\(\s*([2-9])\s*\)", lambda m: f" Y{m.group(1)} ", text)


def _is_higher_order(text):
    return re.search(r"Y[2-9]|DOP", text) is not None


# --- Yüksek mertebe ---------------------------------------------------------


def _parse_linear(left, right, notes, options):
    if re.search(DIFFERENTIAL, left + (right or "")):
        raise ParseError("dx ya da dy'yi y'' ile birlikte kullanma.")
    if right is None:
        right = "0"
        notes.append("Not: '=' yazılmamış, denklem '... = 0' olarak alındı.")

    expression = parse_expression(left) - parse_expression(right)
    if expression.has(OPERATOR):
        expression = _apply_operator(sp.expand(expression), notes)

    unknowns = [y, Y_PRIME, *HIGHER_DERIVATIVES.values()]
    coefficients = [sp.simplify(sp.diff(expression, unknown)) for unknown in unknowns]
    if any(coefficient.has(*unknowns) for coefficient in coefficients):
        raise ParseError(
            "Yüksek mertebede sadece lineer denklemler çözülür (y^2, y*y' gibi terim olamaz)."
        )
    while coefficients and coefficients[-1] == 0:
        coefficients.pop()
    if len(coefficients) < 2:
        raise ParseError("Denklemde türev kalmadı.")

    rhs = -expression.subs({unknown: 0 for unknown in unknowns})
    _note_constant(expression, notes)
    if len(coefficients) == 2:
        slope = (rhs - coefficients[0] * y) / coefficients[1]
        return _from_slope(slope, notes, options)
    return LinearODE(tuple(coefficients), sp.expand(rhs), tuple(notes), **options)


def _apply_operator(expression, notes):
    """D'nin kuvvetlerini türeve çevirir: ``D^2 y`` -> y''."""
    if expression.has(Y_PRIME, *HIGHER_DERIVATIVES.values()):
        raise ParseError("D operatörünü y' ya da y'' ile birlikte kullanma.")
    if not expression.has(y):
        # Defterdeki gibi yalnız karakteristik denklem yazılmış: D^2 - D - 2 = 0
        notes.append("Not: karakteristik denklem yazılmış, (...)y = 0 olarak alındı.")
        expression *= y

    operator = sp.Poly(sp.diff(expression, y), OPERATOR)
    if operator.degree() > MAX_ORDER:
        raise ParseError(f"En fazla {MAX_ORDER}. mertebe desteklenir.")
    rest = expression.subs(y, 0)
    if rest.has(OPERATOR):
        raise ParseError("D operatörünün yanında y olmalı. Örnek: (D^2 + 3D + 2)y = sin2x")
    symbols = {0: y, 1: Y_PRIME, **HIGHER_DERIVATIVES}
    return rest + sum(
        coefficient * symbols[degree] for (degree,), coefficient in operator.terms()
    )


# --- Birinci mertebe --------------------------------------------------------


def _parse_first_order(left, right, notes, options):
    full_text = left + (right or "")
    has_derivative = "Yp" in full_text
    if re.search(DIFFERENTIAL, full_text):
        if has_derivative:
            raise ParseError("dx ya da dy'yi y' ile birlikte kullanma.")
        M, N = _parse_differential_form(left, right)
        _note_constant(M + N, notes)
        return FirstOrderODE(M, N, tuple(notes), **options)

    if right is None and has_derivative:
        right = "0"
        notes.append("Not: '=' yazılmamış, denklem '... = 0' olarak alındı.")
    if right is None:
        slope = parse_expression(left)
    else:
        slope = _solve_for_derivative(parse_expression(left) - parse_expression(right))
    _note_constant(slope, notes)
    return _from_slope(slope, notes, options)


def _from_slope(slope, notes, options):
    # Kesri M ve N'ye bölmek, M = f ve N = -1 almaktan daha iyi: integrasyon
    # çarpanı yöntemi (x^2+y^2)/(2xy) gibi denklemlerde ancak böyle sonuç veriyor.
    numerator, denominator = sp.fraction(sp.together(slope))
    return FirstOrderODE(numerator, -denominator, tuple(notes), **options)


def _note_constant(expression, notes):
    if expression.has(k):
        notes.append("Not: k pozitif bir sabit kabul edildi.")


def _parse_coefficients(m_text, n_text, condition_text):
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
    return FirstOrderODE(
        parse_expression(m_text),
        parse_expression(n_text),
        conditions=_parse_separate_conditions(condition_text, Names()),
    )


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
    return M, N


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
