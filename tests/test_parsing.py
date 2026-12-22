import pytest
import sympy as sp

from ode_solver import ParseError, parse_equation, parse_known_solution
from ode_solver.numeric import vanishes_numerically
from ode_solver.symbols import k, x, y

from .data.inputs import CASES, ERROR

SYMBOLS = {"x": x, "y": y}
VALID = [case[:3] for case in CASES if case[2] is not ERROR]
INVALID = [case[:2] for case in CASES if case[2] is ERROR]


def expected_slope(expected):
    if isinstance(expected, tuple):
        M, N = (sp.sympify(part, locals=SYMBOLS) for part in expected)
        return -M / N
    return sp.sympify(expected, locals=SYMBOLS)


@pytest.mark.parametrize("first, second, expected", VALID)
def test_reads_equation(first, second, expected):
    difference = parse_equation(first, second).slope - expected_slope(expected)
    assert sp.simplify(difference) == 0 or vanishes_numerically(
        difference, {x: (0.3, 1.4), y: (0.3, 1.4)}
    )


@pytest.mark.parametrize("first, second", INVALID)
def test_rejects_ambiguous_or_invalid_input(first, second):
    with pytest.raises(ParseError):
        parse_equation(first, second)


def test_notes_missing_equals_sign():
    assert parse_equation("y' + 3y/x").notes


@pytest.mark.parametrize(
    "text, slope, names",
    [
        ("dy/dt = 2t(y^2+9)", 2 * x * (y**2 + 9), ("t", "y")),
        ("dx/dt = x^2 - 2x + 2", y**2 - 2 * y + 2, ("t", "x")),
        ("(t^2-x)dt - t dx = 0", x - y / x, ("t", "x")),
        ("dT/dt = -k(T-100)", -k * (y - 100), ("t", "T")),
        ("N' = 0.05 N", y / 20, ("t", "N")),
        ("dy/dt = cost sint", sp.cos(x) * sp.sin(x), ("t", "y")),
    ],
)
def test_reads_other_variable_names(text, slope, names):
    ode = parse_equation(text)
    assert sp.simplify(ode.slope - slope) == 0
    assert (ode.names.independent, ode.names.dependent) == names


@pytest.mark.parametrize(
    "text",
    [
        "y'' + 3y' + 2y = sinx",
        "y\" + 3y' + 2y = sinx",
        "d^2y/dx^2 + 3dy/dx + 2y = sinx",
        "d²y/dx² + 3 dy/dx + 2y = sinx",
        "(d^2y)/(dx^2) + 3(dy)/(dx) + 2y = sinx",
        "(D^2 + 3D + 2)y = sinx",
        "(D+1)(D+2)y = sinx",
        "D^2y + 3Dy + 2y = sinx",
        "y''(x) + 3y'(x) + 2y(x) = sinx",
    ],
)
def test_reads_second_order_notations(text):
    ode = parse_equation(text)
    assert ode.coefficients == (2, 3, 1)
    assert ode.rhs == sp.sin(x)


@pytest.mark.parametrize("text", ["y^(4) - 9y'' = 0", "y(4) - 9y'' = 0", "y'''' - 9y'' = 0"])
def test_reads_numbered_derivatives(text):
    assert parse_equation(text).coefficients == (0, 0, -9, 0, 1)


def test_numbered_power_stays_a_power_in_first_order_equations():
    assert parse_equation("y' = y^(2)").slope == y**2


def test_spaced_division_is_read_as_a_coefficient_and_reported():
    ode = parse_equation("y' + 3/x y = x^3")
    assert sp.simplify(ode.slope - (x**3 - 3 * y / x)) == 0
    assert any("3/x" in note for note in ode.notes)


@pytest.mark.parametrize(
    "text",
    [
        "y''+y=0, y(0)=1, y'(0)=-1/2",
        "y''+y=0; y(0) = 1 ve y'(0) = -1/2",
        "y''+y=0 y(0)=1 y'(0)=-0,5",
        "x''+x=0, x(0)=1, x'(0)=-1/2",
    ],
)
def test_reads_initial_conditions(text):
    conditions = parse_equation(text).conditions
    assert [(c.order, c.point, c.value) for c in conditions] == [
        (0, 0, 1),
        (1, 0, -sp.Rational(1, 2)),
    ]


def test_reads_condition_from_separate_text_with_user_names():
    (condition,) = parse_equation("dN/dt = 0.05N", condition_text="N(0) = 20000").conditions
    assert condition.value == 20000


@pytest.mark.parametrize(
    "text",
    [
        "y'' + y = 0, y(0)=1",
        "y' = x, y(0)=1, y(1)=2",
        "y' = x, y(0)=a",
        "y'' = y^2",
        "y'' + y y' = 0",
        "y^(4) - y' = 0",
        "dN/dt = xN",
    ],
)
def test_rejects_unsupported_higher_order_or_conditions(text):
    with pytest.raises(ParseError):
        parse_equation(text)


def test_reads_known_solution():
    assert parse_known_solution("y1 = e^x") == sp.exp(x)
    assert parse_known_solution(" ") is None
    with pytest.raises(ParseError):
        parse_known_solution("x y")
