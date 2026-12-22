"""Hesap makinesi benzeri tuş takımı."""

import tkinter as tk
from dataclasses import dataclass
from tkinter import ttk

BLUE, GRAY, GREEN, ORANGE = "#dbe8ff", "#e8e8e8", "#ddf3dd", "#ffe3d6"


@dataclass(frozen=True)
class Key:
    """Kutuya metin yazan tuş.

    ``back``, yazdıktan sonra imlecin kaç karakter geri alınacağıdır; "sin()"
    için 1 verilince imleç parantezin içinde kalır.
    """

    label: str
    text: str
    back: int = 0


def _plain(*labels):
    return [Key(label, label) for label in labels]


def _functions(*names):
    return [Key(name, f"{name}()", back=1) for name in names]


TEXT_ROWS = [
    (BLUE, _plain("x", "y", "y'", "dx", "dy", "=") + [Key("π", "pi")]),
    (GRAY, _plain("(", ")", "+", "-", "*", "/", "^")),
    (
        GREEN,
        [Key("x²", "^2"), Key("√", "sqrt()", 1), Key("e^", "e^()", 1)]
        + _functions("ln", "sin", "cos", "tan"),
    ),
    (GREEN, _functions("arcsin", "arccos", "arctan", "sec") + _plain("y''", "t", ",")),
]


class Keypad(ttk.LabelFrame):
    """En son odaklanılan giriş kutusuna yazan tuşlar."""

    def __init__(self, parent, entries):
        super().__init__(parent, text="Tuşlar", padding=4)
        self.target = entries[0]
        for entry in entries:
            entry.bind("<FocusIn>", lambda event: self.set_target(event.widget))

        for row, (color, keys) in enumerate(TEXT_ROWS):
            for column, key in enumerate(keys):
                self._add_button(row, column, key.label, color, lambda k=key: self.insert(k))

        editing = [
            ("⌫", self.backspace),
            ("C", self.clear),
            ("←", lambda: self.move_cursor(-1)),
            ("→", lambda: self.move_cursor(1)),
        ]
        for column, (label, command) in enumerate(editing):
            self._add_button(len(TEXT_ROWS), column, label, ORANGE, command)

    def _add_button(self, row, column, label, color, command):
        def press():
            command()
            # Odak kutuya dönsün ki klavyeyle yazmaya devam edilebilsin.
            self.target.focus_set()
            self.target.xview(tk.INSERT)

        button = tk.Button(
            self, text=label, command=press, width=6, font=("Arial", 11),
            bg=color, activebackground=color, relief=tk.RAISED, bd=1, takefocus=0,
        )
        button.grid(row=row, column=column, padx=1, pady=1, sticky="nsew")

    def set_target(self, entry):
        self.target = entry

    def insert(self, key):
        self._delete_selection()
        cursor = self.target.index(tk.INSERT)
        self.target.insert(cursor, key.text)
        self.target.icursor(cursor + len(key.text) - key.back)

    def backspace(self):
        cursor = self.target.index(tk.INSERT)
        if not self._delete_selection() and cursor > 0:
            self.target.delete(cursor - 1)

    def clear(self):
        self.target.delete(0, tk.END)

    def move_cursor(self, offset):
        self.target.icursor(max(self.target.index(tk.INSERT) + offset, 0))

    def _delete_selection(self):
        if not self.target.selection_present():
            return False
        self.target.delete(tk.SEL_FIRST, tk.SEL_LAST)
        return True
