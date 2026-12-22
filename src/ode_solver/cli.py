"""Terminal arayüzü."""

import sympy as sp

from .errors import ParseError, SolverError
from .parsing import parse_equation
from .solvers import Method, solve


def run(plot_path=None):
    """Kullanıcıdan yöntem ve denklem alıp çözümü yazdırır.

    Başarılıysa 0, değilse 1 döndürür.
    """
    method = _ask_method()
    if method is None:
        print("Geçersiz seçim.")
        return 1

    try:
        ode = parse_equation(input("Denklem (örnek: y' = -y*cosx): "))
        solution = solve(ode, method)
    except ParseError as error:
        print(f"Girdi anlaşılamadı: {error}")
        return 1
    except SolverError as error:
        print("\n".join(error.steps))
        print(error)
        return 1

    _print_solution(solution)
    if plot_path:
        _save_plot(solution, plot_path)
    return 0


def _ask_method():
    methods = list(Method)
    for number, method in enumerate(methods, start=1):
        print(f"{number} - {method.value}")
    choice = input("Seçim: ").strip()
    if choice.isdecimal() and 1 <= int(choice) <= len(methods):
        return methods[int(choice) - 1]
    return None


def _print_solution(solution):
    print("\n".join(solution.steps))
    print("\nGENEL ÇÖZÜM:")
    print(sp.pretty(solution.implicit))
    if solution.explicit:
        print("\nAÇIK HALİ:")
        for equation in solution.explicit:
            print(sp.pretty(equation))


def _save_plot(solution, path):
    # Grafik istenmediğinde matplotlib yüklenmesin.
    from matplotlib.figure import Figure

    from .plotting import draw_solution

    figure = Figure(figsize=(8, 6))
    draw_solution(figure.add_subplot(), solution)
    figure.savefig(path, dpi=120)
    print(f"\nGrafik kaydedildi: {path}")
