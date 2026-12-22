import pytest
import sympy as sp

from ode_solver import ParseError, parse_equation
from ode_solver.numeric import vanishes_numerically
from ode_solver.symbols import x, y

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
