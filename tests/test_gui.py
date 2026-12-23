import tkinter as tk

import pytest

from ode_solver import Method
from ode_solver.gui.equation_panel import EquationPanel


@pytest.fixture
def app():
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("ekran yok")
    root.withdraw()
    yield EquationPanel(root)
    root.destroy()


def press(app, *labels):
    buttons = {button["text"]: button for button in app.keypad.winfo_children()}
    for label in labels:
        buttons[label].invoke()


def solve(app, method, first, second="", condition=""):
    app.method_name.set(method.value)
    app.update_entries()
    app.first_entry.insert(0, first)
    app.second_entry.insert(0, second)
    app.condition_entry.insert(0, condition)
    app.solve()
    return app.output.get("1.0", tk.END)


def test_function_key_leaves_cursor_inside_parentheses(app):
    press(app, "x", "*", "e^", "x")
    assert app.first_entry.get() == "x*e^(x)"


def test_editing_keys(app):
    press(app, "sin", "x", "→", "/", "y")
    assert app.first_entry.get() == "sin(x)/y"
    press(app, "⌫")
    assert app.first_entry.get() == "sin(x)/"
    press(app, "C")
    assert app.first_entry.get() == ""


def test_shows_and_plots_solution(app):
    output = solve(app, Method.SEPARABLE, "xdx-y^2dy")
    assert "GENEL ÇÖZÜM:" in output
    assert "AÇIK HALİ:" in output
    assert "=" in app.plot.axes.get_title()


def test_reads_m_and_n_from_separate_entries(app):
    assert "GENEL ÇÖZÜM:" in solve(app, Method.INTEGRATING_FACTOR, "x-2y", "y")


def test_suggests_another_method(app):
    assert "İntegrasyon çarpanı" in solve(app, Method.EXACT, "y", "-x")


def test_shows_input_examples_after_unreadable_input(app):
    assert "Şu şekillerde yazabilirsin" in solve(app, Method.LINEAR, "cos(")


def test_initial_condition_entry(app):
    output = solve(app, Method.CONSTANT_COEFFICIENT, "y'' + y = 0", condition="y(0)=1, y'(0)=2")
    assert "KOŞULU SAĞLAYAN ÇÖZÜM:" in output
    assert "cos" in app.plot.axes.get_title()


def test_second_entry_is_cleared_when_its_meaning_changes(app):
    solve(app, Method.EXACT, "2xy", "1+x^2")
    app.method_name.set(Method.REDUCTION_OF_ORDER.value)
    app.update_entries()
    assert app.second_entry.get() == ""
