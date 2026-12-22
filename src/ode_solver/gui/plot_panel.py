"""matplotlib grafiğini gösteren panel."""

import tkinter as tk
from tkinter import ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure


class PlotPanel(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, padding=10)
        figure = Figure(figsize=(6, 5))
        self.axes = figure.add_subplot()
        self.canvas = FigureCanvasTkAgg(figure, master=self)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def draw(self, function, *arguments):
        """Grafiği ``function(axes, *arguments)`` ile yeniden çizer."""
        self.axes.clear()
        try:
            function(self.axes, *arguments)
        except Exception:
            # Çizilemeyen bir çözüm, bulunan cevabı göstermeye engel olmasın.
            self.axes.clear()
            self.axes.set_title("Bu çözüm çizilemedi")
        self.canvas.draw()

    def clear(self, title=""):
        self.axes.clear()
        self.axes.set_title(title)
        self.canvas.draw()


def make_output(parent, height):
    """Kaydırma çubuklu sonuç kutusu oluşturur."""
    frame = ttk.Frame(parent)
    frame.pack(fill=tk.BOTH, expand=True)
    output = tk.Text(frame, width=56, height=height, font=("Courier", 10), wrap=tk.NONE)
    vertical = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=output.yview)
    horizontal = ttk.Scrollbar(frame, orient=tk.HORIZONTAL, command=output.xview)
    output.config(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
    vertical.pack(side=tk.RIGHT, fill=tk.Y)
    horizontal.pack(side=tk.BOTTOM, fill=tk.X)
    output.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    return output


def show_text(output, text):
    output.delete("1.0", tk.END)
    output.insert(tk.END, text)
