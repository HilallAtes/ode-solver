"""Terminal arayüzü."""

from .applications import solve_problem
from .errors import OdeSolverError, SolverError
from .parsing import parse_equation, parse_known_solution
from .report import format_failure, format_solution
from .solvers import Method, solve

PROBLEM_MENU = "Artma-azalma / sıcaklık problemi"


def run(plot_path=None):
    """Kullanıcıdan yöntem ve denklem alıp çözümü yazdırır.

    Başarılıysa 0, değilse 1 döndürür.
    """
    methods = list(Method)
    for number, label in enumerate([*(m.value for m in methods), PROBLEM_MENU], start=1):
        print(f"{number} - {label}")
    choice = input("Seçim: ").strip()
    if not choice.isdecimal() or not 1 <= int(choice) <= len(methods) + 1:
        print("Geçersiz seçim.")
        return 1

    try:
        if int(choice) > len(methods):
            _run_problem()
        else:
            return _run_equation(methods[int(choice) - 1], plot_path)
    except OdeSolverError as error:
        print(f"Girdi anlaşılamadı: {error}")
        return 1
    return 0


def _run_equation(method, plot_path):
    ode = parse_equation(input("Denklem (örnek: y' = -y*cosx, y(0) = 1): "))
    known = None
    if method is Method.REDUCTION_OF_ORDER:
        known = parse_known_solution(input("Bilinen çözüm y₁ (bilmiyorsan boş bırak): "))
    try:
        solution = solve(ode, method, known)
    except SolverError as error:
        print(format_failure(error, ode))
        return 1
    print(format_solution(solution))
    if plot_path:
        _save_plot(solution, plot_path)
    return 0


def _run_problem():
    answers = {
        "initial": input("Başlangıç değeri (örnek: 20.000): "),
        "ambient": input("Ortam sıcaklığı (sıcaklık problemi değilse boş bırak): "),
        "rate": input("k oranı (örnek: %5, bilinmiyorsa boş bırak): "),
    }
    if not answers["rate"].strip():
        answers["known_time"] = input("İkinci ölçümün zamanı: ")
        answers["known_value"] = input("İkinci ölçümün değeri: ")
    answers["ask_time"] = input("Hangi andaki değer soruluyor? (yoksa boş): ")
    answers["ask_value"] = input("Hangi değere ulaşma süresi soruluyor? (yoksa boş): ")
    print("\n".join(solve_problem(**answers)[1]))


def _save_plot(solution, path):
    # Grafik istenmediğinde matplotlib yüklenmesin.
    from matplotlib.figure import Figure

    from .plotting import draw_solution

    figure = Figure(figsize=(8, 6))
    draw_solution(figure.add_subplot(), solution)
    figure.savefig(path, dpi=120)
    print(f"\nGrafik kaydedildi: {path}")
