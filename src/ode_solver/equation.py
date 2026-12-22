"""Birinci mertebe diferansiyel denklemin ortak gösterimi."""

from dataclasses import dataclass
from functools import cached_property

import sympy as sp


@dataclass(frozen=True)
class FirstOrderODE:
    """``M dx + N dy = 0`` biçimindeki denklem.

    ``notes``, girdi okunurken yapılan varsayımları tutar.
    """

    M: sp.Expr
    N: sp.Expr
    notes: tuple = ()

    @cached_property
    def slope(self):
        """Denklemin ``y' = f(x, y)`` halindeki sağ tarafı."""
        return sp.simplify(-self.M / self.N)
