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


@pytest.mark.parametrize("answers", [("9",), ("1", "cos("), ("4", "y dx - x dy = 0")])
def test_reports_failure(answer, answers):
    answer(*answers)
    assert cli.run() == 1
