"""Artma-azalma ve sıcaklık problemleri sekmesi."""

import tkinter as tk
from tkinter import ttk

from ..applications import parse_number, solve_problem
from ..errors import OdeSolverError
from ..plotting import draw_exponential_model
from .plot_panel import PlotPanel, make_output, show_text

FIELDS = [
    ("initial", "Başlangıç değeri", "20.000"),
    ("ambient", "Ortam sıcaklığı", "sadece sıcaklık probleminde"),
    ("rate", "k oranı", "%5 ya da -0.04; bilinmiyorsa boş"),
    ("known_time", "Ölçüm: t", "k bilinmiyorsa"),
    ("known_value", "Ölçüm: değer", "k bilinmiyorsa"),
    ("ask_time", "Soru: t = ... iken değer?", "3"),
    ("ask_value", "Soru: değer = ... olunca t?", "40.000"),
]


class ProblemTab(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        controls = ttk.Frame(self, padding=10)
        controls.pack(side=tk.LEFT, fill=tk.Y)
        ttk.Label(
            controls, text="dN/dt = kN   ve   dT/dt = k(T - ortam)", font=("Arial", 12, "bold")
        ).pack(anchor="w", pady=(0, 8))

        form = ttk.Frame(controls)
        form.pack(anchor="w")
        self.entries = {}
        for row, (name, label, hint) in enumerate(FIELDS):
            ttk.Label(form, text=label).grid(row=row, column=0, sticky="w", pady=2)
            entry = ttk.Entry(form, width=12)
            entry.grid(row=row, column=1, padx=6)
            entry.bind("<Return>", lambda event: self.solve())
            ttk.Label(form, text=hint, foreground="gray").grid(row=row, column=2, sticky="w")
            self.entries[name] = entry

        buttons = ttk.Frame(controls)
        buttons.pack(anchor="w", pady=10)
        ttk.Button(buttons, text="Çöz", command=self.solve).pack(side=tk.LEFT)
        ttk.Button(buttons, text="Temizle", command=self.clear).pack(side=tk.LEFT, padx=5)
        self.output = make_output(controls, height=16)
        self.plot = PlotPanel(self)
        self.plot.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

    def solve(self):
        values = {name: entry.get() for name, entry in self.entries.items()}
        try:
            model, lines = solve_problem(**values)
            end = self._end_time(model, values)
        except OdeSolverError as error:
            show_text(self.output, str(error))
            self.plot.clear()
            return
        show_text(self.output, "\n".join(lines))
        self.plot.draw(draw_exponential_model, model, end)

    def clear(self):
        for entry in self.entries.values():
            entry.delete(0, tk.END)
        show_text(self.output, "")
        self.plot.clear()

    @staticmethod
    def _end_time(model, values):
        """Grafik, soruda geçen bütün anları içine alsın."""
        times = [
            parse_number(values[name])
            for name in ("known_time", "ask_time")
            if values[name].strip()
        ]
        if values["ask_value"].strip():
            times.append(model.time_when(parse_number(values["ask_value"])))
        return 1.2 * max([float(time) for time in times], default=10) or 10
