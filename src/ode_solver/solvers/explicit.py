"""Genel çözümden ``y = ...`` biçimini elde eder.

C keyfi bir sabit olduğu için 3C yerine C, e^C yerine C yazılabilir. Bu tür
sadeleştirmeler sonucu bozabileceğinden her açık çözüm denklemde denenir.
"""

import sympy as sp

from ..numeric import vanishes_numerically
from ..symbols import C, x, y
from ..timeout import run_with_timeout

MAX_SOLUTIONS = 2
# 3. derece kök formülü gibi okunamayacak kadar uzun sonuçlar gösterilmez.
MAX_LENGTH = 110


def solve_for_y(implicit, slope):
    """Doğrulanmış açık çözümlerin listesini döndürür.

    Sade bir açık biçim yoksa liste boştur.
    """
    roots = run_with_timeout(lambda: sp.solve(implicit, y), 5) or []
    # Sanal kökleri ve derste geçmeyen biçimleri gösterme; genel çözüm yeterli.
    roots = [
        root for root in roots
        if not root.has(sp.I, sp.LambertW, sp.Piecewise) and len(str(root)) <= MAX_LENGTH
    ]

    solutions = []
    for root in roots[:MAX_SOLUTIONS]:
        for form in (tidy(root), root):
            if satisfies(form, slope):
                solutions.append(sp.Eq(y, form))
                break
    return solutions


def satisfies(solution, slope, x_range=(0.3, 1.5)):
    """``y = solution`` verilen aralıkta ``y' = slope`` denklemini sağlıyor mu?"""
    residual = sp.diff(solution, x) - slope.subs(y, solution)
    ranges = {symbol: (0.5, 2.0) for symbol in residual.free_symbols}
    ranges.update({x: x_range, C: (1.5, 3.0)})
    return vanishes_numerically(residual, ranges, samples=6, required=3)


def tidy(expression):
    """Sabiti sadeleştirip ifadeyi elle yazılmış hale yaklaştırır."""
    # C birden fazla yerdeyse her birini ayrı değiştirmek denklemi bozar.
    if _count(expression, C) == 1:
        expression = expression.replace(sp.exp, _constant_out_of_exp)
        expression = expression.replace(lambda e: e.is_Mul, _number_into_root)
        expression = expression.replace(lambda e: e.is_Mul and C in e.args, _absorb_numbers)

    expression = expression.replace(sp.log, _split_log_of_fraction)
    expression = expression.subs(sp.exp(C), C)

    negated = expression.subs(C, -C)
    return negated if _count(negated, -C) < _count(expression, -C) else expression


def _count(expression, part):
    return sum(1 for node in sp.preorder_traversal(expression) if node == part)


def _constant_out_of_exp(argument):
    """e^(C + a) -> C e^a"""
    if argument.is_Add and C in argument.args:
        return C * sp.exp(argument - C)
    return sp.exp(argument)


def _number_into_root(product):
    """sqrt(9C + 6x^3)/3 -> sqrt(C + 2x^3/3)"""
    number, rest = product.as_coeff_Mul()
    if number in (0, 1) or not rest.is_Pow:
        return product
    base, power = rest.args
    if not power.is_Rational or power.is_integer or not base.has(C):
        return product
    return sp.sign(number) * sp.Pow(sp.expand(abs(number) ** (1 / power) * base), power)


def _absorb_numbers(product):
    """3C -> C"""
    return sp.Mul(*(factor for factor in product.args if not factor.is_number))


def _split_log_of_fraction(argument):
    """ln(-1/(C - cos x)) -> -ln(cos x - C)"""
    numerator, denominator = sp.fraction(sp.together(argument))
    if not numerator.is_number or numerator == 0 or not denominator.has(C):
        return sp.log(argument)
    if not numerator.is_real:
        return sp.log(argument)
    sign = 1 if numerator > 0 else -1
    return sp.log(abs(numerator)) - sp.log(sp.expand(sign * denominator))
