"""Ana pencere: denklem ve problem sekmeleri."""

import tkinter as tk
from tkinter import ttk

from .equation_tab import EquationTab
from .problem_tab import ProblemTab


class App(ttk.Notebook):
    def __init__(self, parent):
        super().__init__(parent)
        self.equations = EquationTab(self)
        self.problems = ProblemTab(self)
        self.add(self.equations, text="Denklem çöz")
        self.add(self.problems, text="Artma-azalma / sıcaklık")


def run():
    root = tk.Tk()
    root.title("Diferansiyel Denklem Çözücü")
    root.geometry("1200x860")
    App(root).pack(fill=tk.BOTH, expand=True)
    root.mainloop()
