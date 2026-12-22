"""Bulunan her çözümü denklemde yerine koyarak kontrol eder."""

import pytest
import sympy as sp

from ode_solver import (
    IntegrationError,
    Method,
    MethodNotApplicableError,
    parse_equation,
    solve,
)
from ode_solver.numeric import vanishes_numerically
from ode_solver.symbols import C, x, y

from .data.questions import QUESTIONS

CASES = [
    pytest.param(method, text, id=f"{method.name.lower()}: {text}")
    for method, texts in QUESTIONS.items()
    for text in texts
]


def is_zero(expression, *ranges):
    return sp.simplify(expression) == 0 or any(
        vanishes_numerically(expression, bounds, tolerance=1e-6, samples=20, required=3)
        for bounds in ranges
    )


@pytest.mark.parametrize("method, text", CASES)
def test_solution_satisfies_equation(method, text):
    solution = solve(parse_equation(text), method)
    slope = solution.ode.slope

    # Genel çözüm C = G(x, y) yazılınca G'nin toplam türevi sıfır olmalı.
    constant = sp.solve(solution.implicit, C)[0]
    total_derivative = sp.diff(constant, x) + sp.diff(constant, y) * slope
    assert is_zero(
        total_derivative, {x: (0.3, 1.4), y: (0.3, 2)}, {x: (0.3, 1.4), y: (-2, -0.3)}
    )

    for equation in solution.explicit:
        residual = sp.diff(equation.rhs, x) - slope.subs(y, equation.rhs)
        assert vanishes_numerically(
            residual, {x: (0.3, 1.5), C: (1.5, 3)}, tolerance=1e-6, samples=20, required=3
        )


@pytest.mark.parametrize(
    "method, text",
    [
        (Method.SEPARABLE, "(y-x)/x"),
        (Method.HOMOGENEOUS, "(x^2+y^2)/(2y)"),
        (Method.LINEAR, "y^2 + x"),
        (Method.EXACT, "y dx - x dy = 0"),
    ],
)
def test_rejects_equation_of_another_type(method, text):
    with pytest.raises(MethodNotApplicableError):
        solve(parse_equation(text), method)


def test_unsolved_integral_is_not_returned_as_an_answer(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    with pytest.raises(IntegrationError):
        solve(parse_equation("(x^x + y)dx + x dy = 0"), Method.EXACT)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("e^y sinx", -sp.log(C + sp.cos(x))),
        ("x/y^2", (C + sp.Rational(3, 2) * x**2) ** sp.Rational(1, 3)),
        ("-y*cosx", C * sp.exp(-sp.sin(x))),
        ("y/x", C * x),
    ],
)
def test_explicit_form_is_tidy(text, expected):
    solution = solve(parse_equation(text), Method.SEPARABLE)
    assert solution.explicit == [sp.Eq(y, expected)]


def test_explicit_form_hides_lambert_w():
    solution = solve(parse_equation("ydy+2(xy+x)dx"), Method.SEPARABLE)
    assert solution.explicit == []


def test_repeated_constant_is_not_simplified_separately():
    # Her C ayrı sadeleştirilirse kökler denklemi sağlamıyor.
    solution = solve(parse_equation("2xy dx + (y^2 - x^2)dy = 0"), Method.INTEGRATING_FACTOR)
    root = sp.sqrt(C**2 - 4 * x**2) / 2
    assert {equation.rhs for equation in solution.explicit} == {C / 2 - root, C / 2 + root}
