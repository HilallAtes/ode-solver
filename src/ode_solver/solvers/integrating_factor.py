"""Exact olmayan denklemi bir μ(v) çarpanıyla exact hale getirip çözer."""

import sympy as sp

from ..errors import IntegrationError, MethodNotApplicableError
from ..integration import integrate
from ..symbols import x, y
from .exact import find_potential, solve_exact

v = sp.Symbol("v")

# Denenen çarpan türleri: μ(x), μ(y), μ(xy), ...
CANDIDATES = (x, y, x * y, x + y, x - y, x**2 + y**2, x**2 - y**2)


def solve_with_integrating_factor(ode, steps):
    M, N = ode.M, ode.N
    difference = sp.diff(M, y) - sp.diff(N, x)
    if sp.simplify(difference) == 0:
        steps.append("Zaten exact, çarpana gerek yok.")
        return solve_exact(ode, steps)

    steps.append(f"M = {M},   N = {N}")
    for candidate in CANDIDATES:
        ratio = _ratio_in_v(difference, M, N, candidate)
        if ratio is None:
            continue
        try:
            exponent = integrate(ratio, v, steps)
        except IntegrationError:
            continue
        mu = sp.simplify(sp.exp(exponent).subs(v, candidate))
        steps.append(f"Çarpan bulundu: μ({candidate}) = {mu}")
        return find_potential(sp.simplify(mu * M), sp.simplify(mu * N), steps)

    raise MethodNotApplicableError(
        "Denenen çarpanlar (" + ", ".join(f"μ({c})" for c in CANDIDATES) + ") işe yaramadı."
    )


def has_integrating_factor(ode):
    difference = sp.diff(ode.M, y) - sp.diff(ode.N, x)
    return any(
        _ratio_in_v(difference, ode.M, ode.N, candidate) is not None for candidate in CANDIDATES
    )


def _ratio_in_v(difference, M, N, candidate):
    """``(My - Nx) / (v_x N - v_y M)`` oranını v cinsinden yazar.

    Oran yalnızca v'ye bağlı değilse bu çarpan türü uygun değildir, ``None`` döner.
    """
    denominator = sp.diff(candidate, x) * N - sp.diff(candidate, y) * M
    if sp.simplify(denominator) == 0:
        return None
    ratio = sp.simplify(difference / denominator)

    if candidate == x:
        return None if ratio.has(y) else ratio.subs(x, v)

    y_in_v = sp.solve(sp.Eq(candidate, v), y)[0]
    ratio = sp.simplify(ratio.subs(y, y_in_v))
    return None if ratio.has(x) else ratio
