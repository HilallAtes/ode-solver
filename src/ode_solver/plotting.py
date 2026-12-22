"""Eğim alanını ve çözüm eğrilerini çizer."""

import numpy as np
import sympy as sp

from .symbols import C, x, y

# x pozitif tanımlı olduğu için çizim 0'ın biraz sağından başlar.
X_RANGE = (0.1, 5)
Y_RANGE = (-5, 5)
CURVE_COUNT = 15


def draw_solution(ax, solution):
    """Çözümü verilen matplotlib eksenine çizer."""
    _draw_slope_field(ax, solution.ode.slope)
    _draw_curves(ax, solution.implicit)

    ax.set_title(f"{solution.implicit.lhs} = {solution.implicit.rhs}", fontsize=9)
    ax.set_xlabel("x")
    ax.set_ylabel("y")
    ax.set_xlim(0, X_RANGE[1])
    ax.set_ylim(*Y_RANGE)
    ax.grid(alpha=0.3)


def _evaluate(expression, xs, ys):
    """İfadeyi ızgarada hesaplar; tanımsız ve karmaşık noktalar NaN olur."""
    function = sp.lambdify((x, y), expression, "numpy")
    with np.errstate(all="ignore"):
        values = function(xs, ys) * np.ones_like(xs)
        if np.iscomplexobj(values):
            values = np.where(np.abs(values.imag) < 1e-9, values.real, np.nan)
        return np.where(np.isfinite(values), values, np.nan)


def _draw_slope_field(ax, slope):
    xs, ys = np.meshgrid(np.linspace(*X_RANGE, 20), np.linspace(*Y_RANGE, 20))
    slopes = _evaluate(slope, xs, ys)
    length = np.sqrt(1 + slopes**2)
    ax.quiver(xs, ys, 1 / length, slopes / length, color="gray", alpha=0.6, angles="xy")


def _draw_curves(ax, implicit):
    """Genel çözümü ``C = G(x, y)`` yazıp G'nin seviye eğrilerini çizer."""
    constant = sp.solve(implicit, C)[0]
    # SymPy ln|y| yerine ln(y) yazıyor; mutlak değer olmadan y < 0 boş kalır.
    constant = constant.replace(sp.log, lambda argument: sp.log(sp.Abs(argument)))

    xs, ys = np.meshgrid(np.linspace(*X_RANGE, 400), np.linspace(*Y_RANGE, 400))
    values = _evaluate(constant, xs, ys)
    ax.contour(xs, ys, values, levels=_curve_levels(constant, values), cmap="viridis")


def _curve_levels(constant, values):
    """Eğriler düzgün dağılsın diye x = 2.5 üzerindeki noktalardan C seçer."""
    ys = np.linspace(-4.5, 4.5, CURVE_COUNT)
    levels = _evaluate(constant, np.full_like(ys, 2.5), ys)
    levels = np.unique(levels[np.isfinite(levels)])
    if len(levels) >= 3:
        return levels
    return np.linspace(*np.nanpercentile(values, [5, 95]), CURVE_COUNT)
