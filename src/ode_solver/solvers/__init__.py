"""Çözüm yöntemleri ve hepsinin ortak giriş noktası :func:`solve`."""

from dataclasses import dataclass, field
from enum import Enum

import sympy as sp

from ..equation import FirstOrderODE
from ..errors import SolverError
from .exact import solve_exact
from .explicit import solve_for_y
from .homogeneous import solve_homogeneous
from .integrating_factor import solve_with_integrating_factor
from .linear import solve_linear
from .separable import solve_separable

__all__ = ["Method", "Solution", "solve"]


class Method(Enum):
    """Kullanıcının seçebileceği yöntemler; değerler ekranda görünen adlardır."""

    SEPARABLE = "Ayrılabilir"
    HOMOGENEOUS = "Homojen"
    LINEAR = "Lineer"
    EXACT = "Exact"
    INTEGRATING_FACTOR = "İntegrasyon çarpanı"


@dataclass(frozen=True)
class Solution:
    """Bir denklemin çözümü.

    ``implicit`` genel çözüm, ``explicit`` ise varsa ``y = ...`` halleridir.
    """

    ode: FirstOrderODE
    implicit: sp.Eq
    explicit: list = field(default_factory=list)
    steps: list = field(default_factory=list)


_SOLVERS = {
    Method.SEPARABLE: solve_separable,
    Method.HOMOGENEOUS: solve_homogeneous,
    Method.LINEAR: solve_linear,
    Method.EXACT: solve_exact,
    Method.INTEGRATING_FACTOR: solve_with_integrating_factor,
}


def solve(ode, method):
    """Denklemi seçilen yöntemle çözer.

    Çözülemezse :class:`~ode_solver.errors.SolverError` verir; o ana kadarki
    adımlar hatanın ``steps`` alanındadır.
    """
    steps = list(ode.notes)
    try:
        implicit = _SOLVERS[method](ode, steps)
    except SolverError as error:
        error.steps = steps
        raise
    return Solution(ode, implicit, solve_for_y(implicit, ode.slope), steps)
