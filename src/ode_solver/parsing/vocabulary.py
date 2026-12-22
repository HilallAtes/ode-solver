"""Girdi okuyucunun tanıdığı isimler ve semboller."""

import sympy as sp

from ..symbols import x, y

# Sadece okuma sırasında kullanılan yer tutucular: y', dx ve dy.
Y_PRIME = sp.Symbol("Yp")
DX = sp.Symbol("DX")
DY = sp.Symbol("DY")

FUNCTIONS = {
    "arcsin": sp.asin,
    "arccos": sp.acos,
    "arctan": sp.atan,
    "arccot": sp.acot,
    "sinh": sp.sinh,
    "cosh": sp.cosh,
    "tanh": sp.tanh,
    "sin": sp.sin,
    "cos": sp.cos,
    "tan": sp.tan,
    "cot": sp.cot,
    "sec": sp.sec,
    "csc": sp.csc,
    "sqrt": sp.sqrt,
    "exp": sp.exp,
    "ln": sp.log,
    "log": sp.log,
    "abs": sp.Abs,
}

# Uzun isimler önce gelmeli, yoksa "arcsin" içindeki "sin" yakalanır.
FUNCTION_PATTERN = "|".join(sorted(FUNCTIONS, key=len, reverse=True))

NAMESPACE = {
    **FUNCTIONS,
    "x": x,
    "y": y,
    "e": sp.E,
    "pi": sp.pi,
    "Yp": Y_PRIME,
    "DX": DX,
    "DY": DY,
}
