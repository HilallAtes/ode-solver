"""Sembolik sadeleştirme yetmediğinde kullanılan sayısal kontrol."""

import cmath
import random


def vanishes_numerically(expression, ranges, tolerance=1e-7, samples=12, required=5):
    """İfade rastgele noktalarda sıfır mı diye bakar.

    ``ranges``, her sembol için ``(alt, üst)`` aralığıdır. Tanımsız noktalar
    atlanır; en az ``required`` geçerli nokta bulunamazsa ``False`` döner.
    """
    # Sabit tohum: aynı denklem her çalıştırmada aynı sonucu versin.
    generator = random.Random(0)
    valid = 0
    for _ in range(samples):
        point = {symbol: generator.uniform(*bounds) for symbol, bounds in ranges.items()}
        try:
            value = complex(expression.subs(point).evalf())
        except (TypeError, ValueError, ArithmeticError):
            continue
        if not cmath.isfinite(value):
            continue
        if abs(value) > tolerance:
            return False
        valid += 1
    return valid >= required
