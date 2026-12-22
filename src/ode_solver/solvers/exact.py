"""Tam (exact) denklemler: M dx + N dy = 0 ve ∂M/∂y = ∂N/∂x."""

import sympy as sp

from ..errors import MethodNotApplicableError
from ..integration import integrate
from ..symbols import C, x, y


def solve_exact(ode, steps):
    steps.append(f"M = {ode.M},   N = {ode.N}")
    My, Nx = sp.diff(ode.M, y), sp.diff(ode.N, x)
    if sp.simplify(My - Nx) != 0:
        raise MethodNotApplicableError(f"Exact değil: My = {My},   Nx = {Nx}")
    return find_potential(ode.M, ode.N, steps)


def find_potential(M, N, steps):
    """``u_x = M`` ve ``u_y = N`` olan fonksiyonu bulup ``u = C`` döndürür."""
    potential = _general_case(integrate(M, x, steps))

    # u = ∫ M dx + h(y)  ->  h'(y) = N - ∂/∂y ∫ M dx
    h_prime = sp.simplify(N - sp.diff(potential, y))
    if h_prime.has(x):
        # x içeriyor gibi görünüp aslında sabit olabilir (arctan'ın farklı yazımları).
        if sp.simplify(sp.diff(h_prime, x)) != 0:
            raise MethodNotApplicableError(f"h'(y) içinde x kaldı: {h_prime}")
        h_prime = sp.simplify(sp.nsimplify(h_prime.subs(x, 1)))

    h = integrate(h_prime, y, steps)
    steps.append(f"h(y) = {h}")
    return sp.Eq(sp.simplify(potential + h), C)


def _general_case(expression):
    """Parçalı bir sonuçtan (y ≠ 0 ise ..., değilse ...) genel durumu alır."""
    expression = sp.piecewise_fold(expression)
    return expression.args[0].expr if isinstance(expression, sp.Piecewise) else expression
