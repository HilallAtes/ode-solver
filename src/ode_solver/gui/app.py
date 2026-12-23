"""Ana pencere."""

import tkinter as tk

from .equation_panel import EquationPanel


def run():
    root = tk.Tk()
    root.title("Diferansiyel Denklem Çözücü")
    root.geometry("1200x840")
    EquationPanel(root).pack(fill=tk.BOTH, expand=True)
    root.mainloop()
