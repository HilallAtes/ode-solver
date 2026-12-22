import pytest
import sympy as sp

from ode_solver.applications import parse_number, solve_problem
from ode_solver.errors import OdeSolverError


@pytest.mark.parametrize(
    "text, expected",
    [
        ("20.000 TL", 20000),
        ("20000", 20000),
        ("1.250.000", 1250000),
        ("%5", sp.Rational(1, 20)),
        ("5 %", sp.Rational(1, 20)),
        ("0,05", sp.Rational(1, 20)),
        ("0.045", sp.Rational(9, 200)),
        ("-0.2", -sp.Rational(1, 5)),
        ("50 °C", 50),
        ("5 dk", 5),
        ("ln(2)/5", sp.log(2) / 5),
    ],
)
def test_reads_numbers_as_people_write_them(text, expected):
    assert sp.simplify(parse_number(text) - expected) == 0


def test_interest_problem_from_the_notes():
    model, _ = solve_problem("20.000", rate="%5")
    assert float(model.value_at(3)) == pytest.approx(23236.68, abs=0.01)
    assert float(model.time_when(40000)) == pytest.approx(13.863, abs=0.001)


def test_temperature_problem_from_the_notes():
    model, _ = solve_problem("50", ambient="100", known_time="5", known_value="60")
    assert float(model.value_at(20)) == pytest.approx(79.52, abs=0.001)
    assert float(model.time_when(75)) == pytest.approx(15.531, abs=0.001)


@pytest.mark.parametrize(
    "arguments",
    [
        {"initial": ""},
        {"initial": "100"},
        {"initial": "x", "rate": "1"},
        {"initial": "100", "rate": "0.05", "ask_value": "50"},
        {"initial": "50", "ambient": "100", "rate": "-1", "ask_value": "110"},
        {"initial": "100", "ambient": "100", "known_time": "5", "known_value": "90"},
        {"initial": "100", "known_time": "0", "known_value": "90"},
    ],
)
def test_impossible_or_missing_values_are_explained(arguments):
    with pytest.raises(OdeSolverError):
        solve_problem(**arguments)
