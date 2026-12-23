"""Mertebe indirgeme: bir çözümü bilinen ikinci mertebe lineer denklemler."""

from dataclasses import replace

import sympy as sp

from ..errors import IntegrationError, MethodNotApplicableError
from ..integration import SPECIAL_FUNCTIONS, integrate
from ..symbols import integration_constants, x, y
from .constant_coefficient import as_linear, homogeneous_basis

# y1 verilmezse denenecek basit fonksiyonlar
COMMON_SOLUTIONS = (
    x, sp.exp(x), sp.exp(-x), x**2, 1 / x, sp.exp(2 * x), sp.exp(-2 * x), x**3, 1 / x**2,
    sp.Integer(1), sp.sin(x), sp.cos(x), sp.sqrt(x),
    sp.sin(x) / x, sp.cos(x) / x, sp.exp(x) / x, sp.exp(-x) / x, x * sp.exp(x), sp.log(x),
)


def solve_by_reduction_of_order(ode, steps, known=None):
    """``y = y1·u`` dönüşümüyle denklemi u' için birinci mertebeye indirir."""
    ode = as_linear(ode)
    if ode.order != 2:
        raise MethodNotApplicableError("Mertebe indirgeme ikinci mertebe denklemler içindir.")

    homogeneous = replace(ode, rhs=sp.Integer(0))
    if known is None:
        known = _find_known_solution(homogeneous, steps)
    elif not _solves(homogeneous, known):
        if not _solves(ode, known):
            raise MethodNotApplicableError(
                f"y₁ = {known} denklemi sağlamıyor (sağ taraf sıfırken de), y₁'i kontrol et."
            )
        # Verilen fonksiyon homojen kısmın değil, denklemin kendisinin çözümü.
        steps.append(f"y = {known} denklemin kendisini sağlıyor: özel çözüm y_p = {known}")
        steps.append("y = y_p + y_g; y_g için sağ taraf sıfır alınır.")
        general = solve_by_reduction_of_order(homogeneous, steps)
        return sp.Eq(y, general.rhs + known)

    a1, a2 = ode.coefficients[1:]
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

    other = _times_integral(known, free, steps)
    particular = _times_integral(known, forced, steps)
    steps.append(f"u'nun integrali alınıp y₁ ile çarpılınca ikinci çözüm: {other}")
    return sp.Eq(y, first * _tidy_basis(other) + second * known + particular)


def _solves(ode, function):
    return sp.simplify(ode.apply(function) - ode.rhs) == 0


def _times_integral(known, integrand, steps):
    """``known · ∫ integrand dx``; integral alınamıyorsa integral olarak bırakılır."""
    integral_steps = []
    try:
        result = integrate(integrand, x, integral_steps)
    except IntegrationError:
        result = None
    if result is None or result.has(*SPECIAL_FUNCTIONS):
        steps.append(f"∫ ({integrand}) dx bilinen fonksiyonlarla yazılamadı, integralli bırakıldı.")
        return known * sp.Integral(integrand, x)
    steps.extend(integral_steps)
    return sp.expand(sp.simplify(known * result))


def _find_known_solution(ode, steps):
    for candidate in COMMON_SOLUTIONS:
        if _solves(ode, candidate):
            steps.append(f"y₁ denenerek bulundu: y₁ = {candidate}")
            return candidate

    a0, a1, a2 = ode.coefficients
    if not (a0 / a2).has(x) and not (a1 / a2).has(x):
        known = homogeneous_basis(ode, steps)[0]
        steps.append(f"Katsayılar sabit, karakteristik denklemden y₁ = {known}")
        return known

    # a2·y'' + a1·y' + a0·y bazen (a2·y' + b·y)' türevine eşittir; o zaman
    # y1, a2·y' + b·y = 0 denkleminden gelir.
    b = sp.simplify(a1 - sp.diff(a2, x))
    if sp.simplify(sp.diff(b, x) - a0) == 0:
        known = sp.simplify(sp.exp(-integrate(sp.simplify(b / a2), x, steps)))
        leading = "y'" if a2 == 1 else f"({a2})·y'"
        steps.append(f"Sol taraf {leading} + ({b})·y ifadesinin türevi; bunu sıfıra eşitle.")
        steps.append(f"Buradan y₁ = {known}")
        return known
    raise MethodNotApplicableError(
        "Bilinen bir çözüm gerekli: y₁ kutusuna yaz. Örnek: x ya da e^x"
    )


def _tidy_basis(function):
    """C1 keyfi olduğu için baştaki sayıyı atar: -x·e^x/2 -> x·e^x"""
    return sp.factor_terms(function).as_coeff_Mul()[1]
