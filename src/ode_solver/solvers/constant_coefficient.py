"""Sabit katsayılı lineer denklemler: karakteristik kökler ve belirsiz katsayılar."""

from collections import defaultdict
from dataclasses import replace

import sympy as sp
from sympy.simplify.fu import TR7, TR8

from ..equation import FirstOrderODE, LinearODE
from ..errors import MethodNotApplicableError
from ..symbols import integration_constants, x, y

D = sp.Symbol("D")
# Bundan uzun yazılan kökler (3. derece kök formülü gibi) sayısal gösterilir.
MAX_ROOT_LENGTH = 25


def solve_constant_coefficient(ode, steps):
    """``y = y_g + y_p`` çözümünü döndürür."""
    ode = as_linear(ode)
    if any(coefficient.has(x) for coefficient in ode.coefficients):
        raise MethodNotApplicableError("Katsayılar sabit değil, x içeriyor.")

    roots = _solve_characteristic_equation(ode, steps)
    basis = _homogeneous_basis(roots)
    constants = integration_constants(ode.order)
    general = sum(c * function for c, function in zip(constants, basis, strict=True))
    if ode.rhs == 0:
        return sp.Eq(y, general)

    steps.append(f"y_g = {general}")
    return sp.Eq(y, general + _particular_solution(ode, roots, steps))


def as_linear(ode):
    """Birinci mertebe lineer denklemi de :class:`LinearODE` biçimine getirir."""
    if not isinstance(ode, FirstOrderODE):
        return ode
    slope = sp.expand(ode.slope)
    p = sp.simplify(-sp.diff(slope, y))
    if p.has(y):
        raise MethodNotApplicableError("Lineer değil: y birinci dereceden olmalı.")
    return LinearODE((p, sp.Integer(1)), slope.subs(y, 0), ode.notes, ode.conditions, ode.names)


# --- Homojen kısım ----------------------------------------------------------


def homogeneous_basis(ode, steps):
    """Sabit katsayılı denklemin homojen çözümlerini liste olarak döndürür."""
    # x^2·y'' + x^2·y = 0 gibi denklemlerde önce baş katsayıya bölünür.
    coefficients = tuple(sp.simplify(c / ode.coefficients[-1]) for c in ode.coefficients)
    return _homogeneous_basis(
        _solve_characteristic_equation(replace(ode, coefficients=coefficients), steps)
    )


def _solve_characteristic_equation(ode, steps):
    polynomial = sum(c * D**n for n, c in enumerate(ode.coefficients))
    steps.append(f"Karakteristik denklem: {polynomial} = 0")
    factored = sp.factor(polynomial)
    if factored != polynomial:
        steps.append(f"Çarpanlarına ayır: {factored} = 0")
    roots = _characteristic_roots(polynomial, steps)
    steps.append("Kökler: " + ",  ".join(_describe_root(*item) for item in roots.items()))
    return roots


def _characteristic_roots(polynomial, steps):
    """``{kök: katlılık}`` döndürür; karmaşık çiftler yan yanadır."""
    roots = {}
    approximated = False
    for factor, multiplicity in sp.factor_list(polynomial, D)[1]:
        exact = sp.roots(factor, D)
        too_long = any(len(str(root)) > MAX_ROOT_LENGTH for root in exact)
        if sum(exact.values()) < sp.degree(factor, D) or too_long:
            if factor.free_symbols != {D}:
                raise MethodNotApplicableError("Karakteristik denklemin kökleri bulunamadı.")
            exact = {root: 1 for root in sp.Poly(factor, D).nroots(n=6)}
            approximated = True
        for root in exact:
            roots[sp.expand(sp.simplify(root))] = multiplicity
    if approximated:
        steps.append("Not: kökler tam sayı ya da basit köklü sayı değil, yaklaşık yazıldı.")
    return dict(sorted(roots.items(), key=lambda item: _sort_key(item[0])))


def _sort_key(root):
    values = {symbol: 1 for symbol in root.free_symbols}
    number = complex(root.subs(values))
    return round(number.real, 9), abs(number.imag), number.imag


def _describe_root(root, multiplicity):
    return f"{root}" + (f" ({multiplicity} katlı)" if multiplicity > 1 else "")


def _homogeneous_basis(roots):
    basis = []
    for root, multiplicity in roots.items():
        real, imaginary = root.as_real_imag()
        if _is_negative(imaginary):
            continue  # a - bi, eşleniği a + bi ile birlikte yazılıyor
        for power in range(multiplicity):
            factor = x**power * sp.exp(real * x)
            if imaginary == 0:
                basis.append(factor)
            else:
                basis += [factor * sp.cos(imaginary * x), factor * sp.sin(imaginary * x)]
    return basis


def _is_negative(value):
    return bool(sp.N(value.subs({symbol: 1 for symbol in value.free_symbols})) < 0)


# --- Belirsiz katsayılar ----------------------------------------------------


def _particular_solution(ode, roots, steps):
    """Sağ taraftaki her e^(ax)·trig(bx) grubu için deneme çözümü kurar."""
    particular = 0
    names = iter("ABEFGHJKLMNPQRSTUVWZ")
    for (a, b), (rhs, degree) in _group_terms(ode.rhs).items():
        multiplicity = roots.get(sp.expand(a + sp.I * b), 0)
        if multiplicity:
            steps.append(
                f"{rhs} terimi y_g içinde de var, deneme çözümü "
                f"{x**multiplicity} ile çarpılır."
            )
        waves = [sp.Integer(1)] if b == 0 else [sp.cos(b * x), sp.sin(b * x)]
        shape = [
            x ** (power + multiplicity) * sp.exp(a * x) * wave
            for wave in waves
            for power in range(degree, -1, -1)
        ]
        unknowns = [sp.Symbol(next(names, f"A{index}")) for index in range(len(shape))]
        trial = sum(c * function for c, function in zip(unknowns, shape, strict=True))
        steps.append(f"{rhs} için y_p = {trial}")

        values = _match_coefficients(ode, trial, rhs, unknowns, a, b)
        steps.append("Denklemde yerine koyunca: " + ",  ".join(
            f"{unknown} = {values[unknown]}" for unknown in unknowns
        ))
        particular += trial.subs(values)
    steps.append(f"y_p = {particular}")
    return particular


def _group_terms(rhs):
    """Sağ tarafı ``{(a, b): (terim, polinom derecesi)}`` olarak gruplar."""
    # sin^2 x, sin x cos x -> tek katlı sinüs ve kosinüs; sinh, cosh -> e^x
    rhs = sp.expand(TR8(TR7(sp.expand(rhs.rewrite((sp.sinh, sp.cosh, sp.tanh), sp.exp)))))
    rhs = sp.expand(sp.powsimp(rhs))
    groups = defaultdict(lambda: [sp.Integer(0), 0])
    for term in sp.Add.make_args(rhs):
        a, b, degree = _classify(term)
        groups[a, b][0] += term
        groups[a, b][1] = max(groups[a, b][1], degree)
    return groups


def _classify(term):
    a, b, degree = sp.Integer(0), sp.Integer(0), 0
    for factor in sp.Mul.make_args(term):
        if not factor.has(x):
            continue
        if factor.is_polynomial(x):
            degree += sp.degree(factor, x)
            continue
        argument = factor.args[0] if isinstance(factor, (sp.exp, sp.sin, sp.cos)) else None
        if argument is None or not argument.is_polynomial(x) or sp.degree(argument, x) != 1:
            break
        rate = sp.diff(argument, x)
        if isinstance(factor, sp.exp):
            a += rate
        elif b == 0:
            b = -rate if _is_negative(rate) else rate
        else:
            break
    else:
        return a, b, degree
    raise MethodNotApplicableError(
        f"Belirsiz katsayılar yöntemi '{term}' için kullanılamaz; sağ taraf polinom, "
        "e^(ax), sin(bx), cos(bx) ya da bunların çarpımı olmalı."
    )


def _match_coefficients(ode, trial, rhs, unknowns, a, b):
    """Deneme çözümünü denklemde yerine koyup aynı terimlerin katsayılarını eşitler."""
    residual = sp.expand((ode.apply(trial) - rhs) * sp.exp(-a * x))
    residual = sp.expand(sp.powsimp(residual))
    cosine, sine = sp.symbols("cosine sine")
    residual = residual.subs({sp.cos(b * x): cosine, sp.sin(b * x): sine}) if b != 0 else residual
    equations = sp.Poly(residual, x, cosine, sine).coeffs()
    return sp.solve(equations, unknowns, dict=True)[0]
