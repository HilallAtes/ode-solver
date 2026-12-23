import pytest

from ode_solver import cli


@pytest.fixture
def answer(monkeypatch):
    def set_answers(*answers):
        remaining = iter(answers)
        monkeypatch.setattr("builtins.input", lambda prompt="": next(remaining))

    return set_answers


def test_prints_solution_and_saves_plot(answer, capsys, tmp_path):
    answer("1", "-y*cosx")
    plot = tmp_path / "grafik.png"
    assert cli.run(plot_path=plot) == 0
    assert "GENEL ÇÖZÜM:" in capsys.readouterr().out
    assert plot.stat().st_size > 0


@pytest.mark.parametrize(
    "answers", [("0",), ("8",), ("99",), ("x",), ("1", "cos("), ("4", "y dx - x dy = 0")]
)
def test_reports_failure(answer, answers):
    answer(*answers)
    assert cli.run() == 1


def test_reduction_of_order_asks_for_known_solution(answer, capsys):
    answer("7", "xy'' + (1-2x)y' + (x-1)y = e^x", "e^x")
    assert cli.run() == 0
    assert "GENEL ÇÖZÜM:" in capsys.readouterr().out


def test_failure_names_suitable_methods(answer, capsys):
    answer("2", "y' = x + y")
    assert cli.run() == 1
    assert "Lineer" in capsys.readouterr().out
