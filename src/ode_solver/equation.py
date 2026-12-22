"""Diferansiyel denklemlerin ortak gösterimi."""

from dataclasses import dataclass
from functools import cached_property

import sympy as sp

from .symbols import x, y


@dataclass(frozen=True)
class Names:
    """Kullanıcının değişken adları. Hesaplar her zaman x ve y ile yapılır."""

    independent: str = "x"
    dependent: str = "y"

    @property
    def renamed(self):
        return (self.independent, self.dependent) != ("x", "y")

    def restore(self, expression):
        """x ve y ile yazılmış sonucu kullanıcının harflerine çevirir."""
        return expression.subs(
            {x: sp.Symbol(self.independent), y: sp.Symbol(self.dependent)}, simultaneous=True
        )


@dataclass(frozen=True)
class Condition:
    """Başlangıç koşulu. ``y'(0) = 2`` için order=1, point=0, value=2."""

    order: int
    point: sp.Expr
    value: sp.Expr


@dataclass(frozen=True)
class FirstOrderODE:
    """``M dx + N dy = 0`` biçimindeki denklem.

    ``notes``, girdi okunurken yapılan varsayımları tutar.
    """

    M: sp.Expr
    N: sp.Expr
    notes: tuple = ()
    conditions: tuple = ()
    names: Names = Names()

    @property
    def order(self):
        return 1

    @cached_property
    def slope(self):
        """Denklemin ``y' = f(x, y)`` halindeki sağ tarafı."""
        return sp.simplify(-self.M / self.N)


@dataclass(frozen=True)
class LinearODE:
    """``a_n y^(n) + ... + a_1 y' + a_0 y = rhs`` denklemi.

    ``coefficients`` a_0'dan a_n'e doğru sıralıdır.
    """

    coefficients: tuple
    rhs: sp.Expr
    notes: tuple = ()
    conditions: tuple = ()
    names: Names = Names()

    @property
    def order(self):
        return len(self.coefficients) - 1

    def apply(self, function):
        """Denklemin sol tarafını verilen fonksiyon için hesaplar."""
        return sum(
            coefficient * sp.diff(function, x, order)
            for order, coefficient in enumerate(self.coefficients)
        )
