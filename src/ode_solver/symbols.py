"""Bütün modüllerin paylaştığı SymPy sembolleri."""

import sympy as sp

# x pozitif olmazsa sqrt(u*x**2) ifadesi x*sqrt(u) olarak sadeleşmiyor.
x = sp.Symbol("x", positive=True)
y = sp.Symbol("y")
C = sp.Symbol("C")
