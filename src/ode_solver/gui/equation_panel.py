"""Ana panel: yöntem seçimi, denklem girişi, adımlar ve grafik."""

import tkinter as tk
from tkinter import ttk

from ..errors import ParseError, SolverError
from ..parsing import parse_equation, parse_known_solution
from ..plotting import draw_solution
from ..report import format_failure, format_solution
from ..solvers import Method, solve
from .keypad import Keypad
from .plot_panel import PlotPanel, make_output, show_text

HEADING = ("Arial", 12, "bold")

INPUT_EXAMPLES = """Şu şekillerde yazabilirsin:
  y' = (x^2+y^2)/(2xy)
  dy/dx = -y*cosx, y(0) = 1
  y' + 3/x y = x^3
  (x^2+y^2)dx - 2xy dy = 0
  dN/dt = 0.05N, N(0) = 200
  y'' - y' - 2y = 4x^2
  (D^2 + 3D + 2)y = sin2x"""

# Yönteme göre: (birinci kutu, ikinci kutu ya da None, ipucu)
ENTRY_LAYOUTS = {
    Method.EXACT: ("M =", "N =", "N'yi boş bırakıp üste tüm denklemi de yazabilirsin."),
    Method.INTEGRATING_FACTOR: (
        "M =", "N =", "N'yi boş bırakıp üste tüm denklemi de yazabilirsin."
    ),
    Method.CONSTANT_COEFFICIENT: (
        "Denklem:", None, "Örnek: y'' - y' - 2y = 4x^2   ya da   (D^2+1)y = 0"
    ),
    Method.REDUCTION_OF_ORDER: (
        "Denklem:", "y₁ =", "Örnek: xy'' + (1-2x)y' + (x-1)y = e^x,  y₁ = e^x"
    ),
}
DEFAULT_LAYOUT = ("Denklem:", None, "Örnek: y' + 3/x y = x^3   ya da   dy/dt = 2t(y^2+9)")


class EquationPanel(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.method_name = tk.StringVar(value=Method.SEPARABLE.value)

        controls = ttk.Frame(self, padding=10)
        controls.pack(side=tk.LEFT, fill=tk.Y)
        self._build_method_selector(controls)
        self._build_entries(controls)
        self._build_buttons(controls)
        ttk.Label(controls, text="Adımlar ve sonuç", font=HEADING).pack(anchor="w")
        self.output = make_output(controls, height=14)
        self.plot = PlotPanel(self)
        self.plot.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        self.update_entries()

    @property
    def method(self):
        return Method(self.method_name.get())

    def _build_method_selector(self, parent):
        ttk.Label(parent, text="Yöntem", font=HEADING).pack(anchor="w")
        frame = ttk.Frame(parent)
        frame.pack(anchor="w")
        for index, method in enumerate(Method):
            ttk.Radiobutton(
                frame, text=method.value, value=method.value,
                variable=self.method_name, command=self.update_entries,
            ).grid(row=index // 2, column=index % 2, sticky="w", padx=(0, 20))

    def _build_entries(self, parent):
        ttk.Label(parent, text="Denklem", font=HEADING).pack(anchor="w", pady=(10, 0))
        frame = ttk.Frame(parent)
        frame.pack(anchor="w")

        self.first_label, self.first_entry = self._add_entry(frame, 0)
        self.second_label, self.second_entry = self._add_entry(frame, 1)
        condition_label, self.condition_entry = self._add_entry(frame, 2)
        condition_label.config(text="Koşul:")
        ttk.Label(frame, text="isteğe bağlı: y(0) = 1", foreground="gray").grid(
            row=3, column=1, sticky="w"
        )
        self.hint = ttk.Label(parent, foreground="gray", justify="left")
        self.hint.pack(anchor="w")

        self.keypad = Keypad(parent, [self.first_entry, self.second_entry, self.condition_entry])
        self.keypad.pack(anchor="w", pady=(6, 0))

    def _add_entry(self, frame, row):
        label = ttk.Label(frame)
        label.grid(row=row, column=0, sticky="w")
        entry = ttk.Entry(frame, width=42)
        entry.grid(row=row, column=1, pady=2)
        entry.bind("<Return>", lambda event: self.solve())
        return label, entry

    def _build_buttons(self, parent):
        frame = ttk.Frame(parent)
        frame.pack(anchor="w", pady=8)
        ttk.Button(frame, text="Çöz", command=self.solve).pack(side=tk.LEFT)
        ttk.Button(frame, text="Temizle", command=self.clear).pack(side=tk.LEFT, padx=5)

    def update_entries(self):
        """Seçilen yönteme göre ikinci kutuyu gösterir ya da gizler."""
        first, second, hint = ENTRY_LAYOUTS.get(self.method, DEFAULT_LAYOUT)
        self.first_label.config(text=first)
        self.hint.config(text=hint)
        # M, N ve y₁ aynı kutuyu kullandığı için eski değer yanlış yere gitmesin.
        if self.second_label["text"] != (second or ""):
            self.second_entry.delete(0, tk.END)
        self.second_label.config(text=second or "")
        if second:
            self.second_label.grid()
            self.second_entry.grid()
        else:
            self.second_label.grid_remove()
            self.second_entry.grid_remove()
            self.keypad.set_target(self.first_entry)

    def solve(self):
        """Denklemi okur, çözer ve sonucu gösterir."""
        show_text(self.output, "Çözülüyor...")
        self.config(cursor="watch")
        self.update()
        ode = None
        try:
            ode, known = self._read_input()
            solution = solve(ode, self.method, known)
        except ParseError as error:
            show_text(self.output, f"Girdi anlaşılamadı: {error}\n\n{INPUT_EXAMPLES}")
            self.plot.clear()
        except SolverError as error:
            show_text(self.output, format_failure(error, ode))
            self.plot.clear("Çizilecek çözüm yok")
        except Exception as error:
            # Beklenmedik bir SymPy hatası pencereyi cevapsız bırakmasın.
            show_text(self.output, f"Beklenmedik bir hata oluştu: {error}")
            self.plot.clear()
        else:
            show_text(self.output, format_solution(solution))
            self.plot.draw(draw_solution, solution)
        finally:
            self.config(cursor="")

    def clear(self):
        for entry in (self.first_entry, self.second_entry, self.condition_entry):
            entry.delete(0, tk.END)
        show_text(self.output, "")
        self.plot.clear()

    def _read_input(self):
        first, second = self.first_entry.get(), self.second_entry.get()
        condition = self.condition_entry.get()
        if self.method is Method.REDUCTION_OF_ORDER:
            ode = parse_equation(first, condition_text=condition)
            return ode, parse_known_solution(second, ode.names)
        return parse_equation(first, second, condition), None
