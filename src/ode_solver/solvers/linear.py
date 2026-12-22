"""Birinci mertebe lineer denklemler: y' + P(x) y = Q(x)."""

import sympy as sp

from ..errors import MethodNotApplicableError
from ..integration import integrate
from ..symbols import C, x, y


def solve_linear(ode, steps):
    """``y = (∫ Q μ dx + C) / μ`` formülünü uygular, ``μ = e^(∫ P dx)``."""
    slope = ode.slope
    steps.append(f"y' = {slope}")

    P = sp.simplify(-sp.diff(slope, y))
    Q = sp.simplify(slope.subs(y, 0))
    if sp.diff(slope, y, 2) != 0 or P.has(y):
        raise MethodNotApplicableError("Lineer değil: y birinci dereceden olmalı.")
    steps.append(f"P(x) = {P},   Q(x) = {Q}")

    mu = sp.simplify(sp.exp(integrate(P, x, steps)))
    steps.append(f"μ = {mu}")

    numerator = integrate(sp.simplify(Q * mu), x, steps) + C
    return sp.Eq(y, sp.simplify(numerator / mu))
