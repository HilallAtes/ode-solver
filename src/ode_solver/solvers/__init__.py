"""Çözüm yöntemleri ve hepsinin ortak giriş noktası :func:`solve`."""

from dataclasses import dataclass, field

import sympy as sp

from ..equation import FirstOrderODE, LinearODE
from ..errors import MethodNotApplicableError, SolverError
from ..symbols import y
from .classify import suitable_methods
from .constant_coefficient import solve_constant_coefficient
from .exact import solve_exact
from .explicit import solve_for_y
from .homogeneous import solve_homogeneous
from .initial_value import solve_initial_value
from .integrating_factor import solve_with_integrating_factor
from .linear import solve_linear
from .methods import Method
from .reduction_of_order import solve_by_reduction_of_order
from .separable import solve_separable

__all__ = ["Method", "Solution", "solve", "suitable_methods"]


@dataclass(frozen=True)
class Solution:
    """Bir denklemin çözümü.

    ``general`` genel çözüm, ``explicit`` varsa ``y = ...`` halleri,
    ``particular`` ise başlangıç koşulunu sağlayan çözümdür. Hepsi x ve y ile
    yazılıdır; kullanıcının harfleri için ``ode.names.restore`` kullanılır.
    """

    ode: FirstOrderODE | LinearODE
    general: sp.Eq
    explicit: list = field(default_factory=list)
    particular: sp.Eq | None = None
    steps: list = field(default_factory=list)


_FIRST_ORDER_SOLVERS = {
    Method.SEPARABLE: solve_separable,
    Method.HOMOGENEOUS: solve_homogeneous,
    Method.LINEAR: solve_linear,
    Method.EXACT: solve_exact,
    Method.INTEGRATING_FACTOR: solve_with_integrating_factor,
}


def solve(ode, method, known_solution=None):
    """Denklemi seçilen yöntemle çözer.

    ``known_solution`` yalnızca mertebe indirgemede kullanılan ``y1``'dir.
    Çözülemezse :class:`~ode_solver.errors.SolverError` verir; o ana kadarki
    adımlar hatanın ``steps`` alanındadır.
    """
    steps = list(ode.notes)
    try:
        general = _solve_general(ode, method, known_solution, steps)
        explicit = solve_for_y(general, ode.slope) if general.lhs != y else []
        particular = solve_initial_value(ode, general, explicit, steps)
    except SolverError as error:
        error.steps = steps
        raise
    return Solution(ode, general, explicit, particular, steps)


def _solve_general(ode, method, known_solution, steps):
    if method is Method.CONSTANT_COEFFICIENT:
        return solve_constant_coefficient(ode, steps)
    if method is Method.REDUCTION_OF_ORDER:
        return solve_by_reduction_of_order(ode, steps, known_solution)
    if ode.order > 1:
        raise MethodNotApplicableError(
            f"Bu denklem {ode.order}. mertebe; {method.value} yöntemi birinci mertebe içindir."
        )
    return _FIRST_ORDER_SOLVERS[method](ode, steps)
