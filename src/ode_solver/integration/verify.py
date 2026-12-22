"""Bulunan integralin türevini alarak doğru olduğunu kontrol eder."""

import sympy as sp

from ..numeric import vanishes_numerically
from ..timeout import run_with_timeout


def is_antiderivative(candidate, expression, variable):
    """``candidate`` ifadesinin türevi ``expression`` ise ``True`` döner."""
    difference = sp.diff(candidate, variable) - expression
    if run_with_timeout(lambda: sp.simplify(difference), 4) == 0:
        return True
    return vanishes_numerically(
        difference, {symbol: (0.3, 1.2) for symbol in difference.free_symbols}
    )
