"""Başlangıç koşullarını sağlayan özel çözümü bulur."""

import sympy as sp

from ..equation import FirstOrderODE
from ..errors import SolverError
from ..symbols import C, integration_constants, x, y
from .explicit import satisfies


def solve_initial_value(ode, general, explicit, steps):
    """Koşulları sağlayan çözümü döndürür, koşul yoksa ``None``."""
    if not ode.conditions:
        return None
    if isinstance(ode, FirstOrderODE) and not general.has(*integration_constants(1)):
        return _first_order(ode, general, explicit, steps)
    return _linear(ode, general, steps)


def _first_order(ode, general, explicit, steps):
    condition = ode.conditions[0]
    point = {x: condition.point, y: condition.value}

    # y' = x y^2, y(0) = 0 gibi durumlarda genel çözüm C'nin hiçbir değeriyle
    # y = 0'ı vermez, ama sabit fonksiyon denklemi sağlar.
    if sp.simplify(ode.slope.subs(y, condition.value)) == 0:
        steps.append(f"y = {condition.value} sabit fonksiyonu denklemi ve koşulu sağlıyor.")
        return sp.Eq(y, condition.value)

    forms = [general] if general.lhs == y else explicit
    for form in forms:
        for value in sp.solve(form.rhs.subs(x, condition.point) - condition.value, C):
            result = form.rhs.subs(C, value)
            if _is_real_number(value) and _is_solution(result, ode.slope, condition):
                steps.append(f"Koşuldan C = {value}")
                return sp.Eq(y, _tidy(result))

    # Açık çözüm yoksa C, genel çözümde yerine koyarak bulunur.
    equation = sp.Eq(_absolute_logs(general.lhs), _absolute_logs(general.rhs))
    residual = (equation.lhs - equation.rhs).subs(point)
    values = [] if not _is_finite(residual) else sp.solve(residual, C)
    values = [sp.simplify(value) for value in values if _is_real_number(value)]
    if not values:
        raise SolverError(
            f"y({condition.point}) = {condition.value} koşulu bu çözümde kullanılamıyor; "
            "çözüm bu noktada tanımsız."
        )
    steps.append(f"Koşuldan C = {values[0]}")
    return equation.subs(C, values[0])


def _is_solution(function, slope, condition):
    """Karekök alırken gelen yanlış dalları eler: hem koşula hem denkleme bakar."""
    start = float(condition.point)
    return _equal(function.subs(x, condition.point), condition.value) and any(
        satisfies(function, slope, x_range) for x_range in
        ((start + 0.01, start + 0.2), (start - 0.2, start - 0.01))
    )


def _linear(ode, general, steps):
    constants = integration_constants(ode.order)
    function = _start_integrals_at(general.rhs, ode.conditions[0].point)
    equations = [
        sp.diff(function, x, condition.order).subs(x, condition.point).doit() - condition.value
        for condition in ode.conditions
    ]
    if not all(_is_finite(equation) for equation in equations):
        raise SolverError("Başlangıç koşulu çözümün tanımsız olduğu bir noktada verilmiş.")
    values = sp.solve(equations, constants, dict=True)
    if not values or len(values[0]) < len(constants):
        raise SolverError("Bu koşulları sağlayan tek bir çözüm yok.")
    steps.append(
        "Koşullardan " + ",  ".join(f"{c} = {sp.simplify(values[0][c])}" for c in constants)
    )
    return sp.Eq(y, sp.expand(function.subs(values[0])))


def _start_integrals_at(expression, point):
    """Alınamamış ∫ f dx yerine koşul noktasından başlayan belirli integral yazar."""
    s = sp.Symbol("s", real=True)
    return expression.replace(
        lambda part: isinstance(part, sp.Integral),
        lambda part: sp.Integral(part.function.subs(x, s), (s, point, x)),
    )


def _tidy(expression):
    tidied = sp.simplify(expression)
    # SymPy (x^2 - 1)/2 yerine x*sinh(ln x) yazabiliyor.
    if tidied.has(sp.sinh, sp.cosh, sp.tanh) and tidied.has(sp.log):
        return sp.expand(tidied.rewrite(sp.exp))
    return tidied


def _absolute_logs(expression):
    return expression.replace(sp.log, lambda argument: sp.log(sp.Abs(argument)))


def _is_finite(value):
    return not value.has(sp.zoo, sp.oo, -sp.oo, sp.nan)


def _is_real_number(value):
    return _is_finite(value) and not value.has(sp.I)


def _equal(left, right):
    if not _is_finite(left):
        return False
    difference = left - right
    return abs(sp.N(difference.subs({symbol: 1 for symbol in difference.free_symbols}))) < 1e-9
