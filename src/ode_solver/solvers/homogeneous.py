"""Homojen denklemler: f(λx, λy) = f(x, y)."""

import sympy as sp

from ..errors import MethodNotApplicableError
from ..symbols import x, y
from .separable import separate_and_integrate

u = sp.Symbol("u")
# Pozitif olmazsa sqrt(λ**2) = λ sadeleşmesi yapılmıyor.
scale = sp.Symbol("lambda", positive=True)


def solve_homogeneous(ode, steps):
    """``y = ux`` dönüşümüyle denklemi ayrılabilir hale getirip çözer."""
    slope = ode.slope
    steps.append(f"y' = {slope}")

    if not is_homogeneous(slope):
        raise MethodNotApplicableError("Homojen değil: f(λx, λy) = f(x, y) sağlanmıyor.")

    reduced = sp.simplify(slope.subs(y, u * x))
    steps.append(f"y = ux koyunca: u + x u' = {reduced}")

    # u + x u' = F(u)  ->  u' = (F(u) - u) / x
    solution = separate_and_integrate(sp.cancel((reduced - u) / x), x, u, steps)
    return solution.subs(u, y / x)


def is_homogeneous(slope):
    scaled = slope.subs({x: scale * x, y: scale * y}, simultaneous=True)
    return sp.simplify(scaled - slope) == 0
