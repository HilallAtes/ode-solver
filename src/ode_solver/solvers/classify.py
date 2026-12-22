"""Denklemin hangi yöntemlere uyduğunu, çözmeden belirler."""

import sympy as sp

from ..symbols import x, y
from ..timeout import run_with_timeout
from .constant_coefficient import as_linear
from .homogeneous import is_homogeneous
from .integrating_factor import has_integrating_factor
from .methods import Method


def suitable_methods(ode):
    """Uygun yöntemlerin listesini, denenmesi önerilen sırayla döndürür."""
    checks = _HIGHER_ORDER_CHECKS if ode.order > 1 else _FIRST_ORDER_CHECKS
    return [
        method for method, check in checks.items()
        if run_with_timeout(lambda check=check: check(ode), 4)
    ]


def _is_exact(ode):
    return sp.simplify(sp.diff(ode.M, y) - sp.diff(ode.N, x)) == 0


def _has_constant_coefficients(ode):
    return not any(coefficient.has(x) for coefficient in as_linear(ode).coefficients)


_FIRST_ORDER_CHECKS = {
    Method.SEPARABLE: lambda ode: (
        sp.separatevars(ode.slope, symbols=[x, y], dict=True) is not None
    ),
    Method.LINEAR: lambda ode: not sp.simplify(sp.diff(ode.slope, y)).has(y),
    Method.HOMOGENEOUS: lambda ode: is_homogeneous(ode.slope),
    Method.EXACT: _is_exact,
    Method.INTEGRATING_FACTOR: lambda ode: not _is_exact(ode) and has_integrating_factor(ode),
}
_HIGHER_ORDER_CHECKS = {
    Method.CONSTANT_COEFFICIENT: _has_constant_coefficients,
    Method.REDUCTION_OF_ORDER: lambda ode: ode.order == 2,
}
