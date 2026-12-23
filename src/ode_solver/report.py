"""Çözümü ekrana yazılacak metne çevirir (pencere ve terminal ortak kullanır)."""

import sympy as sp

from .errors import MethodNotApplicableError
from .solvers import suitable_methods


def format_steps(steps):
    """Adımları Python yazımından elle yazılana yaklaştırır: x**2*y -> x^2·y"""
    return [step.replace("**", "^").replace("*", "·") for step in steps]


def format_solution(solution):
    """Adımları, genel çözümü, açık hallerini ve özel çözümü alt alta yazar."""
    restore = solution.ode.names.restore
    sections = [*format_steps(solution.steps), "", "GENEL ÇÖZÜM:"]
    sections.append(_pretty(restore(solution.general)))
    if solution.explicit:
        sections += ["", "AÇIK HALİ:"]
        sections += [_pretty(restore(equation)) + "\n" for equation in solution.explicit]
    if solution.particular is not None:
        sections += ["", "KOŞULU SAĞLAYAN ÇÖZÜM:", _pretty(restore(solution.particular))]
    return "\n".join(sections)


def _pretty(equation):
    # Uzun sonuçlar bölünmesin, pencerede yana kaydırılabiliyor.
    return sp.pretty(equation, wrap_line=False)


def format_failure(error, ode):
    """Hatayı, o ana kadarki adımları ve uygun yöntemleri yazar."""
    lines = format_steps([*error.steps, str(error)])
    # İntegral alınamadıysa yöntem doğrudur, başka yöntem önerme.
    if isinstance(error, MethodNotApplicableError):
        names = [method.value for method in suitable_methods(ode)]
        lines.append(
            f"İpucu: bu denklem şu yöntemlere uyuyor: {', '.join(names)}" if names
            else "Bu denklem programdaki yöntemlerden hiçbirine uymuyor."
        )
    return "\n".join(lines)
