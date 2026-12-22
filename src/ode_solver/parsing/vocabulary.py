"""Girdi okuyucunun tanıdığı isimler ve semboller."""

import sympy as sp

from ..symbols import k, x, y

MAX_ORDER = 9

# Sadece okuma sırasında kullanılan yer tutucular: türevler, D operatörü, dx ve dy.
Y_PRIME = sp.Symbol("Yp")
HIGHER_DERIVATIVES = {n: sp.Symbol(f"Y{n}") for n in range(2, MAX_ORDER + 1)}
OPERATOR = sp.Symbol("DOP")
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
    "k": k,
    "e": sp.E,
    "pi": sp.pi,
    "Yp": Y_PRIME,
    "DX": DX,
    "DY": DY,
    "DOP": OPERATOR,
    **{str(symbol): symbol for symbol in HIGHER_DERIVATIVES.values()},
}

KNOWN_SYMBOLS = {x, y, k, Y_PRIME, OPERATOR, DX, DY, *HIGHER_DERIVATIVES.values()}
