"""Bulunan her çözümü denklemde yerine koyarak kontrol eder."""

import pytest
import sympy as sp
from matplotlib.figure import Figure

from ode_solver import (
    IntegrationError,
    Method,
    MethodNotApplicableError,
    SolverError,
    parse_equation,
    parse_known_solution,
    solve,
    suitable_methods,
)
from ode_solver.numeric import vanishes_numerically
from ode_solver.plotting import draw_solution
from ode_solver.report import format_solution
from ode_solver.solvers.constant_coefficient import as_linear
from ode_solver.symbols import C, integration_constants, k, x, y

from .data.questions import (
    CONSTANT_COEFFICIENT,
    INITIAL_VALUE,
    QUESTIONS,
    REDUCTION_OF_ORDER,
)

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
    constant = sp.solve(solution.general, C)[0]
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


def assert_solves_linear(solution, tolerance=1e-7):
    ode = as_linear(solution.ode)
    function = solution.general.rhs
    residual = ode.apply(function) - ode.rhs
    ranges = {symbol: (0.3, 1.2) for symbol in residual.free_symbols}
    assert sp.simplify(residual) == 0 or vanishes_numerically(residual, ranges, tolerance)

    # Genel çözümde mertebe kadar bağımsız sabit olmalı.
    basis = [sp.diff(function, constant) for constant in integration_constants(ode.order)]
    wronskian = sp.Matrix(ode.order, ode.order, lambda i, j: sp.diff(basis[j], x, i))
    assert abs(sp.N(wronskian.subs({x: 0.7, k: 1}).det())) > 1e-9


@pytest.mark.parametrize("text", CONSTANT_COEFFICIENT)
def test_constant_coefficient_solution(text):
    # y''' + y' + y = 0 gibi kökleri yaklaşık yazılanlar için tolerans geniş.
    assert_solves_linear(solve(parse_equation(text), Method.CONSTANT_COEFFICIENT), 1e-4)


@pytest.mark.parametrize("text, known", REDUCTION_OF_ORDER)
def test_reduction_of_order_solution(text, known):
    ode = parse_equation(text)
    known = parse_known_solution(known, ode.names)
    solution = solve(ode, Method.REDUCTION_OF_ORDER, known)
    assert_solves_linear(solution)
    assert "GENEL ÇÖZÜM:" in format_solution(solution)
    draw_solution(Figure().add_subplot(), solution)


def test_wrong_known_solution_is_rejected():
    with pytest.raises(MethodNotApplicableError, match="y₁"):
        solve(parse_equation("y'' - y = 0"), Method.REDUCTION_OF_ORDER, x)


@pytest.mark.parametrize("text", ["y'' + y = tanx", "x^2 y'' + y = 0"])
def test_undetermined_coefficients_limits_are_reported(text):
    with pytest.raises(MethodNotApplicableError):
        solve(parse_equation(text), Method.CONSTANT_COEFFICIENT)


@pytest.mark.parametrize("method, text, expected", INITIAL_VALUE)
def test_initial_value_solution(method, text, expected):
    particular = solve(parse_equation(text), method).particular
    difference = particular.rhs - sp.sympify(expected, locals={"x": x, "k": k})
    assert particular.lhs == y
    assert sp.simplify(difference) == 0 or vanishes_numerically(
        difference, {symbol: (0.1, 0.4) for symbol in difference.free_symbols}
    )


def test_initial_value_without_explicit_form():
    ode = parse_equation("xcosx dx + (1+6y^5)dy = 0, y(pi)=0")
    particular = solve(ode, Method.SEPARABLE).particular
    expected = x * sp.sin(x) + sp.cos(x) + y + y**6 + 1
    assert sp.simplify(particular.lhs - particular.rhs - expected) == 0


def test_condition_at_undefined_point_is_reported():
    with pytest.raises(SolverError):
        solve(parse_equation("y' = y/x, y(0) = 1"), Method.SEPARABLE)


def test_first_order_method_rejects_second_order_equation():
    with pytest.raises(MethodNotApplicableError, match="2. mertebe"):
        solve(parse_equation("y'' = y"), Method.SEPARABLE)


@pytest.mark.parametrize(
    "text, expected",
    [
        ("y' = x + y", {Method.LINEAR, Method.INTEGRATING_FACTOR}),
        ("(x^2+y^2)/(2xy)", {Method.HOMOGENEOUS, Method.INTEGRATING_FACTOR}),
        ("y dx + x dy = 0",
         {Method.SEPARABLE, Method.LINEAR, Method.HOMOGENEOUS, Method.EXACT}),
        ("x y'' + y = 0", {Method.REDUCTION_OF_ORDER}),
        ("y' = (x+y)^2 + 1/x", set()),
    ],
)
def test_suggests_suitable_methods(text, expected):
    assert set(suitable_methods(parse_equation(text))) == expected


def test_known_particular_solution_with_initial_conditions():
    ode = parse_equation("y'' + (x+1)y' + y = 2x+1, y(0)=1, y'(0)=2")
    particular = solve(ode, Method.REDUCTION_OF_ORDER, x).particular.rhs
    residual = ode.apply(particular) - ode.rhs
    assert abs(sp.N(residual.subs(x, 0.8).doit())) < 1e-9
    assert particular.subs(x, 0).doit() == 1
    assert sp.diff(particular, x).subs(x, 0).doit() == 2
