"""Mertebe indirgeme: bir çözümü bilinen ikinci mertebe lineer denklemler."""

import sympy as sp

from ..errors import MethodNotApplicableError
from ..integration import integrate
from ..symbols import integration_constants, x, y
from .constant_coefficient import as_linear

# y1 verilmezse denenecek basit fonksiyonlar
COMMON_SOLUTIONS = (
    x, sp.exp(x), sp.exp(-x), x**2, 1 / x, sp.exp(2 * x), sp.exp(-2 * x), x**3, 1 / x**2,
    sp.Integer(1), sp.sin(x), sp.cos(x), sp.sqrt(x),
)


def solve_by_reduction_of_order(ode, steps, known=None):
    """``y = y1·u`` dönüşümüyle denklemi u' için birinci mertebeye indirir."""
    ode = as_linear(ode)
    if ode.order != 2:
        raise MethodNotApplicableError("Mertebe indirgeme ikinci mertebe denklemler içindir.")

    if known is None:
        known = _find_known_solution(ode)
        steps.append(f"y₁ verilmemiş, denenerek bulundu: y₁ = {known}")
    elif not _solves(ode, known):
        raise MethodNotApplicableError(
            f"y₁ = {known} sağ tarafı sıfır olan denklemi sağlamıyor, y₁'i kontrol et."
        )

    a0, a1, a2 = ode.coefficients
    first, second = integration_constants(2)
    steps.append(f"y = y₁·u = {known}·u koyunca u'lu terimler sadeleşir.")

    # y1·u'' + (2·y1' + (a1/a2)·y1)·u' = rhs/a2,  w = u'
    p = sp.simplify(2 * sp.diff(known, x) / known + a1 / a2)
    q = sp.simplify(ode.rhs / (a2 * known))
    steps.append(f"w = u' için lineer denklem: w' + ({p}) w = {q}")

    mu = sp.simplify(sp.exp(integrate(p, x, steps)))
    steps.append(f"μ = {mu}")
    forced = sp.simplify(integrate(sp.simplify(q * mu), x, steps) / mu)
    free = sp.simplify(1 / mu)
    steps.append(f"w = u' = {forced + first * free}")

    other = sp.expand(sp.simplify(known * integrate(free, x, steps)))
    particular = sp.expand(sp.simplify(known * integrate(forced, x, steps)))
    steps.append(f"u'nun integrali alınıp y₁ ile çarpılınca ikinci çözüm: {other}")
    return sp.Eq(y, first * _tidy_basis(other) + second * known + particular)


def _solves(ode, function):
    return sp.simplify(ode.apply(function)) == 0


def _find_known_solution(ode):
    for candidate in COMMON_SOLUTIONS:
        if _solves(ode, candidate):
            return candidate
    raise MethodNotApplicableError(
        "Bilinen bir çözüm gerekli: y₁ kutusuna yaz. Örnek: x ya da e^x"
    )


def _tidy_basis(function):
    """C1 keyfi olduğu için baştaki sayıyı atar: -x·e^x/2 -> x·e^x"""
    return sp.factor_terms(function).as_coeff_Mul()[1]
