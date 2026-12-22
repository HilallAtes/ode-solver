"""Ana pencere: yöntem seçimi, denklem girişi, adımlar ve grafik."""

import tkinter as tk
from tkinter import ttk

import sympy as sp
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from ..errors import IntegrationError, ParseError, SolverError
from ..parsing import parse_equation
from ..plotting import draw_solution
from ..solvers import Method, solve
from .keypad import Keypad

HEADING = ("Arial", 12, "bold")
# M ve N'nin ayrı kutulara yazılabildiği yöntemler
TWO_ENTRY_METHODS = {Method.EXACT, Method.INTEGRATING_FACTOR}

INPUT_EXAMPLES = """Şu şekillerde yazabilirsin:
  (x^2+y^2)/(2xy)
  y' = (x^2+y^2)/(2xy)
  dy/dx = -y*cosx
  y' + 3y/x = x^3
  (x^2+y^2)dx - 2xy dy = 0

Hangi yöntemi seçersen seç hepsi geçerli."""

ONE_ENTRY_HINT = "Örnek: -y*cosx   veya   y' + 3y/x = x^3\nveya   (x^2+y^2)dx - 2xy dy = 0"
TWO_ENTRY_HINT = (
    "M ve N'yi ayrı yaz, ya da N'yi boş bırakıp\n"
    "üst kutuya tüm denklemi yaz: (x-2y)dx + y dy = 0"
)

SUGGESTIONS = {
    Method.SEPARABLE: "İpucu: Homojen ya da Lineer yöntemini dene.",
    Method.EXACT: "İpucu: İntegrasyon çarpanı yöntemini dene.",
}


class App(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.method_name = tk.StringVar(value=Method.SEPARABLE.value)

        controls = ttk.Frame(self, padding=10)
        controls.pack(side=tk.LEFT, fill=tk.Y)
        self._build_method_selector(controls)
        self._build_entries(controls)
        self._build_buttons(controls)
        self._build_output(controls)
        self._build_plot()
        self.update_entries()

    @property
    def method(self):
        return Method(self.method_name.get())

    def _build_method_selector(self, parent):
        ttk.Label(parent, text="Yöntem", font=HEADING).pack(anchor="w")
        for method in Method:
            ttk.Radiobutton(
                parent, text=method.value, value=method.value,
                variable=self.method_name, command=self.update_entries,
            ).pack(anchor="w")

    def _build_entries(self, parent):
        ttk.Label(parent, text="Denklem", font=HEADING).pack(anchor="w", pady=(15, 0))
        frame = ttk.Frame(parent)
        frame.pack(anchor="w")

        self.first_label = ttk.Label(frame)
        self.first_label.grid(row=0, column=0, sticky="w")
        self.first_entry = ttk.Entry(frame, width=35)
        self.first_entry.grid(row=0, column=1, pady=2)

        self.second_label = ttk.Label(frame, text="N =")
        self.second_label.grid(row=1, column=0, sticky="w")
        self.second_entry = ttk.Entry(frame, width=35)
        self.second_entry.grid(row=1, column=1, pady=2)

        self.hint = ttk.Label(parent, foreground="gray", justify="left")
        self.hint.pack(anchor="w")

        self.keypad = Keypad(parent, [self.first_entry, self.second_entry])
        self.keypad.pack(anchor="w", pady=(8, 0))

    def _build_buttons(self, parent):
        frame = ttk.Frame(parent)
        frame.pack(anchor="w", pady=10)
        ttk.Button(frame, text="Çöz", command=self.solve).pack(side=tk.LEFT)
        ttk.Button(frame, text="Temizle", command=self.clear).pack(side=tk.LEFT, padx=5)
        for entry in (self.first_entry, self.second_entry):
            entry.bind("<Return>", lambda event: self.solve())

    def _build_output(self, parent):
        ttk.Label(parent, text="Adımlar ve sonuç", font=HEADING).pack(anchor="w")
        self.output = tk.Text(parent, width=50, height=14, font=("Courier", 10))
        self.output.pack(fill=tk.BOTH, expand=True)

    def _build_plot(self):
        frame = ttk.Frame(self, padding=10)
        frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        figure = Figure(figsize=(6, 5))
        self.axes = figure.add_subplot()
        self.canvas = FigureCanvasTkAgg(figure, master=frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def update_entries(self):
        """Seçilen yönteme göre N kutusunu gösterir ya da gizler."""
        if self.method in TWO_ENTRY_METHODS:
            self.first_label.config(text="M =")
            self.second_label.grid()
            self.second_entry.grid()
            self.hint.config(text=TWO_ENTRY_HINT)
        else:
            self.first_label.config(text="Denklem:")
            self.second_entry.delete(0, tk.END)
            self.second_label.grid_remove()
            self.second_entry.grid_remove()
            self.keypad.set_target(self.first_entry)
            self.hint.config(text=ONE_ENTRY_HINT)

    def solve(self):
        """Denklemi okur, çözer ve sonucu gösterir."""
        self._show("Çözülüyor...")
        self.config(cursor="watch")
        self.update()
        try:
            ode = parse_equation(self.first_entry.get(), self.second_entry.get())
            solution = solve(ode, self.method)
        except ParseError as error:
            self._show(f"Girdi anlaşılamadı: {error}\n\n{INPUT_EXAMPLES}")
            self._clear_plot()
        except SolverError as error:
            self._show_failure(error)
            self._clear_plot("Çizilecek çözüm yok")
        except Exception as error:
            # Beklenmedik bir SymPy hatası pencereyi cevapsız bırakmasın.
            self._show(f"Beklenmedik bir hata oluştu: {error}")
            self._clear_plot()
        else:
            self._show_solution(solution)
            self._plot(solution)
        finally:
            self.config(cursor="")

    def clear(self):
        self.first_entry.delete(0, tk.END)
        self.second_entry.delete(0, tk.END)
        self._show("")
        self._clear_plot()

    def _show(self, text):
        self.output.delete("1.0", tk.END)
        self.output.insert(tk.END, text)

    def _show_failure(self, error):
        lines = [*error.steps, str(error)]
        # İntegral alınamadıysa yöntem doğrudur, başka yöntem önerme.
        if not isinstance(error, IntegrationError) and self.method in SUGGESTIONS:
            lines.append(SUGGESTIONS[self.method])
        self._show("\n".join(lines))

    def _show_solution(self, solution):
        sections = [*solution.steps, "", "GENEL ÇÖZÜM:", sp.pretty(solution.implicit)]
        if solution.explicit:
            sections += ["", "AÇIK HALİ:"]
            sections += [sp.pretty(equation) + "\n" for equation in solution.explicit]
        self._show("\n".join(sections))

    def _plot(self, solution):
        self.axes.clear()
        try:
            draw_solution(self.axes, solution)
        except Exception:
            # Çizilemeyen bir çözüm, bulunan cevabı göstermeye engel olmasın.
            self.axes.clear()
            self.axes.set_title("Bu çözüm çizilemedi")
        self.canvas.draw()

    def _clear_plot(self, title=""):
        self.axes.clear()
        self.axes.set_title(title)
        self.canvas.draw()


def run():
    root = tk.Tk()
    root.title("Diferansiyel Denklem Çözücü")
    root.geometry("1100x780")
    App(root).pack(fill=tk.BOTH, expand=True)
    root.mainloop()
