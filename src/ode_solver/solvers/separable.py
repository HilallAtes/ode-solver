"""Ayrılabilir denklemler: y' = f(x) g(y)."""

import sympy as sp

from ..errors import MethodNotApplicableError
from ..integration import integrate
from ..symbols import C, x, y


def solve_separable(ode, steps):
    steps.append(f"y' = {ode.slope}")
    return separate_and_integrate(ode.slope, x, y, steps)


def separate_and_integrate(slope, independent, dependent, steps):
    """``∫ dy/g(y) = ∫ f(x) dx + C`` eşitliğini kurar."""
    parts = sp.separatevars(slope, symbols=[independent, dependent], dict=True)
    if parts is None:
        raise MethodNotApplicableError(
            f"Ayrılabilir değil: {independent}'li ve {dependent}'li çarpanlara ayrılamıyor."
        )

    # trigsimp: sin(y)/cos(y) yerine tan(y)
    left = sp.trigsimp(integrate(sp.cancel(1 / parts[dependent]), dependent, steps))
    right = integrate(parts["coeff"] * parts[independent], independent, steps)
    return sp.Eq(left, right + C)
