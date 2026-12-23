"""Belirsiz integral alma: önce SymPy, gerekirse isteğe bağlı Claude yedeği."""

import sympy as sp

from ..errors import IntegrationError
from ..timeout import run_with_timeout
from . import claude
from .explain import describe_method
from .symbolic import integrate_symbolically

__all__ = ["SPECIAL_FUNCTIONS", "integrate"]

TOTAL_TIME_LIMIT = 25  # saniye

# SymPy bunları döndürürse sonuç doğrudur ama elementer fonksiyonlarla yazılamaz.
SPECIAL_FUNCTIONS = (
    sp.Ei, sp.Si, sp.Ci, sp.li, sp.erf, sp.erfi, sp.erfc,
    sp.fresnels, sp.fresnelc, sp.elliptic_e, sp.elliptic_f,
)


def integrate(expression, variable, steps):
    """İntegrali alır ve kullanılan yöntemi ``steps`` listesine yazar.

    Alınamazsa :class:`IntegrationError` verir. İntegral sabiti eklenmez.
    """
    label = f"∫ ({expression}) d{variable}"
    result = run_with_timeout(
        lambda: integrate_symbolically(expression, variable), TOTAL_TIME_LIMIT
    )

    if result is None and claude.is_available():
        steps.append(f"{label}: SymPy alamadı, Claude'a soruluyor.")
        result = claude.integrate(expression, variable, steps)
    if result is None:
        raise IntegrationError(f"Bu integral hesaplanamadı: {label}")

    result = _positive_logs(result, variable)
    if result.has(*SPECIAL_FUNCTIONS):
        steps.append(f"Not: {label} elementer değil, özel fonksiyonla yazıldı: {result}")
    elif not expression.is_polynomial(variable):
        method = describe_method(expression, variable)
        if method:
            steps.append(f"{label}:  {method}")
    return result


def _positive_logs(result, variable):
    """Hep negatif olan ln(cos x - 1) yerine ln(1 - cos x) yazar (ln|u| kuralı)."""

    def flip(argument):
        if argument.free_symbols == {variable}:
            values = [argument.subs(variable, point).evalf() for point in (0.3, 0.9, 2.1, 4, 9)]
            if all(value.is_real and value < 0 for value in values):
                return sp.log(-argument)
        return sp.log(argument)

    return result.replace(sp.log, flip)
