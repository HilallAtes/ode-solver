"""SymPy ile integral alma.

``sympy.integrate`` tek başına yetmediğinde sırayla başka yollar denenir:
adım adım integral, değişken değiştirme ve ifadeyi başka biçimde yazma.
"""

import sympy as sp
from sympy.integrals.manualintegrate import manualintegrate

from ..timeout import run_with_timeout
from .verify import is_antiderivative

QUICK_ATTEMPT_LIMIT = 3  # saniye
SINGLE_ATTEMPT_LIMIT = 15
MAX_SUBSTITUTIONS = 12


def integrate_symbolically(expression, variable):
    """İntegrali döndürür, hiçbir yol işe yaramazsa ``None``."""
    if expression == 0:
        return sp.Integer(0)
    # İç içe kesirler SymPy'yi çok yavaşlatıyor, önce tek kesre indir.
    if expression.is_rational_function(variable):
        expression = run_with_timeout(lambda: sp.cancel(expression), 3) or expression

    # Kısmi integrasyon sorularını adım adım yöntem çok daha hızlı alıyor; bu
    # yüzden sympy.integrate'e uzun süre vermeden önce ona sıra gelir.
    result = (
        _integrate(expression, variable, QUICK_ATTEMPT_LIMIT)
        or _integrate_manually(expression, variable)
        or _integrate_by_substitution(expression, variable)
        or _integrate(expression, variable, SINGLE_ATTEMPT_LIMIT)
    )
    if result is not None:
        if result.has(sp.I) and not expression.has(sp.I):
            return _to_real_form(result, expression, variable)
        return result

    return _integrate_rewritten(expression, variable)


def _completed(result):
    """Sonuçta alınamamış integral kaldıysa ``None`` yapar."""
    return None if result is None or result.has(sp.Integral) else result


def _integrate(expression, variable, seconds):
    # conds="none": parametreye göre parçalı cevap yerine genel durumu ver.
    return _completed(
        run_with_timeout(lambda: sp.integrate(expression, variable, conds="none"), seconds)
    )


def _integrate_manually(expression, variable):
    return _completed(
        run_with_timeout(lambda: manualintegrate(expression, variable), SINGLE_ATTEMPT_LIMIT)
    )


def _integrate_by_substitution(expression, variable):
    """İçteki her fonksiyon için ``u = o ifade`` dönüşümünü dener.

    Örnek: sqrt(tan(x)) için u = sqrt(tan(x)), yani x = atan(u**2).
    """
    u = sp.Dummy("u", positive=True)
    candidates = [
        part
        for part in sp.preorder_traversal(expression)
        if part.has(variable) and part != variable and not part.is_Add and not part.is_Mul
    ]

    for candidate in candidates[:MAX_SUBSTITUTIONS]:
        solutions = run_with_timeout(lambda: sp.solve(sp.Eq(candidate, u), variable), 5)
        if not solutions:
            continue
        inverse = solutions[0]
        integrand = run_with_timeout(
            lambda: sp.simplify(expression.subs(variable, inverse) * sp.diff(inverse, u)), 10
        )
        if integrand is None or integrand.has(variable):
            continue
        result = _integrate(integrand, u, SINGLE_ATTEMPT_LIMIT)
        if result is None:
            continue
        result = result.subs(u, candidate)
        if is_antiderivative(result, expression, variable):
            return result
    return None


def _integrate_rewritten(expression, variable):
    """İfadeyi açarak, kesirlere ayırarak ya da dönüştürerek yeniden dener."""
    rewrites = (
        lambda: sp.expand(expression),
        lambda: sp.apart(expression, variable),
        lambda: expression.rewrite(sp.cos),
        lambda: sp.trigsimp(expression),
        lambda: expression.rewrite(sp.exp),
    )
    for rewrite in rewrites:
        rewritten = run_with_timeout(rewrite, 5)
        if rewritten is None or rewritten == expression:
            continue
        result = _integrate(rewritten, variable, 5)
        if result is not None and is_antiderivative(result, expression, variable):
            return result
    return None


def _to_real_form(result, expression, variable):
    """Karmaşık logaritmalı sonucu arctan'lı gerçek biçime çevirmeyi dener.

    Hiçbiri doğrulanamazsa SymPy'nin doğru olan ilk sonucunu geri verir.
    """
    real_symbols = {
        symbol: sp.Dummy(symbol.name, real=True)
        for symbol in result.free_symbols | expression.free_symbols
    }
    original_symbols = {dummy: symbol for symbol, dummy in real_symbols.items()}
    real_result = result.xreplace(real_symbols)

    attempts = (
        # Basit kesirlere ayrılmış hali adım adım çok daha hızlı alınıyor.
        lambda: manualintegrate(sp.apart(expression, variable), variable),
        lambda: manualintegrate(expression, variable),
        lambda: result.rewrite(sp.atan),
        lambda: sp.simplify(result),
        lambda: sp.simplify(result.rewrite(sp.atan)),
        lambda: sp.simplify(real_result.rewrite(sp.atan)),
        lambda: sp.re(sp.expand_complex(real_result)),
        lambda: sp.simplify(sp.re(sp.expand_complex(real_result))),
    )
    for attempt in attempts:
        candidate = _completed(run_with_timeout(attempt, 6))
        if candidate is None or candidate.has(sp.I, sp.re, sp.im):
            continue
        candidate = candidate.xreplace(original_symbols)
        if is_antiderivative(candidate, expression, variable):
            return candidate
    return result
