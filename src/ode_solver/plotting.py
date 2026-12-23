"""Eğim alanını ve çözüm eğrilerini çizer."""

import numpy as np
import sympy as sp

from .equation import FirstOrderODE
from .symbols import C, integration_constants, k, x, y

# x pozitif tanımlı olduğu için çizim 0'ın biraz sağından başlar.
X_RANGE = (0.1, 5)
Y_RANGE = (-5, 5)
CURVE_COUNT = 15


def draw_solution(ax, solution):
    """Çözümü verilen matplotlib eksenine çizer."""
    ode, particular = solution.ode, solution.particular
    limits = _vertical_limits(particular)
    if isinstance(ode, FirstOrderODE):
        _draw_slope_field(ax, ode.slope, limits)
        _draw_general_curves(ax, solution.general, limits)
    else:
        _draw_family(ax, solution.general.rhs, ode.order)
    if particular is not None:
        _draw_particular(ax, particular, limits)

    shown = ode.names.restore(particular if particular is not None else solution.general)
    ax.set_title(f"{shown.lhs} = {shown.rhs}", fontsize=9)
    ax.set_xlabel(ode.names.independent)
    ax.set_ylabel(ode.names.dependent)
    ax.set_xlim(0, X_RANGE[1])
    ax.set_ylim(*limits)
    ax.grid(alpha=0.3)


def _evaluate(expression, xs, ys=None):
    """İfadeyi ızgarada hesaplar; tanımsız ve karmaşık noktalar NaN olur."""
    expression = expression.subs(k, 1)
    with np.errstate(all="ignore"):
        integrals = {
            integral: sp.Dummy() for integral in expression.atoms(sp.Integral)
        }
        areas = [_cumulative_integral(integral, xs) for integral in integrals]
        function = sp.lambdify((x, y, *integrals.values()), expression.xreplace(integrals), "numpy")
        values = function(xs, ys, *areas) * np.ones_like(xs)
        if np.iscomplexobj(values):
            values = np.where(np.abs(values.imag) < 1e-9, values.real, np.nan)
        return np.where(np.isfinite(values), values, np.nan)


def _cumulative_integral(integral, xs):
    """Alınamamış integrali eğri boyunca yamuk kuralıyla toplar."""
    variable, *bounds = integral.limits[0]
    integrand = sp.lambdify(variable, integral.function.subs(k, 1), "numpy")
    # Belirsiz integralde başlangıç noktası keyfidir, fark sabitlere katılır.
    start = float(bounds[0]) if bounds else xs[0]
    points = np.linspace(start, xs, 400)
    values = integrand(points) * np.ones_like(points)
    return np.sum((values[1:] + values[:-1]) / 2 * np.diff(points, axis=0), axis=0)


def _absolute_logs(expression):
    # SymPy ln|y| yerine ln(y) yazıyor; mutlak değer olmadan y < 0 boş kalır.
    return expression.replace(sp.log, lambda argument: sp.log(sp.Abs(argument)))


def _vertical_limits(particular):
    """N(0) = 20000 gibi büyük değerlerde ekseni özel çözüme göre seçer."""
    if particular is None or particular.lhs != y:
        return Y_RANGE
    values = _evaluate(particular.rhs, np.linspace(*X_RANGE, 200))
    values = values[np.isfinite(values)]
    if not len(values) or abs(values[0]) <= Y_RANGE[1]:
        return Y_RANGE
    # e^x gibi hızlı büyüyen çözümlerde başlangıç kısmı görünür kalsın.
    low, high = np.clip([values.min(), values.max()], -5 * abs(values[0]), 5 * abs(values[0]))
    margin = 0.2 * max(high - low, abs(high) / 2)
    return low - margin, high + margin


def _draw_slope_field(ax, slope, limits):
    xs, ys = np.meshgrid(np.linspace(*X_RANGE, 20), np.linspace(*limits, 20))
    scale = (limits[1] - limits[0]) / (Y_RANGE[1] - Y_RANGE[0])
    slopes = _evaluate(slope, xs, ys)
    length = np.sqrt(1 + (slopes / scale) ** 2)
    ax.quiver(xs, ys, 1 / length, slopes / length, color="gray", alpha=0.6, angles="xy")


def _draw_general_curves(ax, general, limits):
    """Genel çözümü ``C = G(x, y)`` yazıp G'nin seviye eğrilerini çizer."""
    constant = C if general.has(C) else integration_constants(1)[0]
    level_function = _absolute_logs(sp.solve(general, constant)[0])

    xs, ys = np.meshgrid(np.linspace(*X_RANGE, 400), np.linspace(*limits, 400))
    values = _evaluate(level_function, xs, ys)
    levels = _curve_levels(level_function, values, limits)
    ax.contour(xs, ys, values, levels=levels, cmap="viridis", linewidths=1)


def _curve_levels(level_function, values, limits):
    """Eğriler düzgün dağılsın diye x = 2.5 üzerindeki noktalardan C seçer."""
    ys = np.linspace(0.9 * limits[0], 0.9 * limits[1], CURVE_COUNT)
    levels = _evaluate(level_function, np.full_like(ys, 2.5), ys)
    levels = np.unique(levels[np.isfinite(levels)])
    if len(levels) >= 3:
        return levels
    return np.linspace(*np.nanpercentile(values, [5, 95]), CURVE_COUNT)


def _draw_family(ax, function, order):
    """Her sabiti sırayla 1 ve -1 yapıp yüksek mertebe çözümlerden örnek çizer."""
    constants = integration_constants(order)
    xs = np.linspace(*X_RANGE, 400)
    for chosen in constants:
        for value in (1, -1):
            curve = function.subs({c: value if c == chosen else 0 for c in constants})
            ax.plot(xs, _evaluate(curve, xs), linewidth=1, label=f"{chosen} = {value}")
    ax.legend(fontsize=7)


def _draw_particular(ax, particular, limits):
    if particular.lhs == y:
        xs = np.linspace(*X_RANGE, 400)
        ax.plot(xs, _evaluate(particular.rhs, xs), color="crimson", linewidth=2.5)
        return
    xs, ys = np.meshgrid(np.linspace(*X_RANGE, 400), np.linspace(*limits, 400))
    values = _evaluate(_absolute_logs(particular.lhs - particular.rhs), xs, ys)
    ax.contour(xs, ys, values, levels=[0], colors="crimson", linewidths=2.5)
