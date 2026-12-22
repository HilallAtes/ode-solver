import json
import time
from types import SimpleNamespace

import pytest
import sympy as sp

from ode_solver.integration import claude, integrate
from ode_solver.integration.verify import is_antiderivative
from ode_solver.symbols import x, y
from ode_solver.timeout import run_with_timeout

SQRT_TAN = sp.sqrt(sp.tan(x))


@pytest.mark.parametrize(
    "expression",
    [x * sp.atan(x), x**2 * sp.exp(x) * sp.cos(x), sp.log(x) ** 2, SQRT_TAN],
)
def test_integral_is_verified_by_differentiating(expression):
    assert is_antiderivative(integrate(expression, x, []), expression, x)


def test_wrong_antiderivative_is_rejected():
    assert not is_antiderivative(-sp.sin(x), sp.cos(x), x)


def test_real_integrand_gives_real_result():
    assert integrate(y / (x**2 + 1) + 2 * x, x, []) == x**2 + y * sp.atan(x)


def test_explains_integration_by_parts():
    steps = []
    integrate(x * sp.atan(x), x, steps)
    assert "Kısmi integrasyon: u = atan(x)" in steps[0]


def test_inner_call_does_not_cancel_outer_limit():
    def work():
        run_with_timeout(lambda: time.sleep(0.01), 5)
        time.sleep(3)
        return "bitti"

    start = time.monotonic()
    assert run_with_timeout(work, 0.3) is None
    assert time.monotonic() - start < 2


@pytest.fixture
def fake_claude(monkeypatch):
    """API'ye gitmeden, verilen cevapları sırayla döndüren istemci kurar."""

    def install(*answers):
        responses = [
            SimpleNamespace(
                stop_reason="end_turn",
                content=[
                    SimpleNamespace(
                        type="text", text=json.dumps({"method": "test", "result": answer})
                    )
                ],
            )
            for answer in answers
        ]
        messages = SimpleNamespace(create=lambda **kwargs: responses.pop(0))
        client = SimpleNamespace(beta=SimpleNamespace(messages=messages))
        monkeypatch.setattr(claude, "anthropic", SimpleNamespace(Anthropic=lambda: client))
        return responses

    return install


def test_claude_is_asked_again_after_a_wrong_answer(fake_claude):
    remaining = fake_claude("x", "sin(x)")
    assert claude.integrate(sp.cos(x), x, []) == sp.sin(x)
    assert remaining == []


def test_claude_answer_is_dropped_when_never_correct(fake_claude):
    fake_claude("x", "x**2")
    assert claude.integrate(sp.cos(x), x, []) is None


@pytest.mark.parametrize("text", ["__import__('os').system('ls')", "foo(x)", "x; y"])
def test_unsafe_claude_answer_is_not_evaluated(text):
    assert claude.parse_answer(text, sp.cos(x), x) is None
