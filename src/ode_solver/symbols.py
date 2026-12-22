"""Bütün modüllerin paylaştığı SymPy sembolleri."""

import sympy as sp

# x pozitif olmazsa sqrt(u*x**2) ifadesi x*sqrt(u) olarak sadeleşmiyor.
x = sp.Symbol("x", positive=True)
y = sp.Symbol("y")
C = sp.Symbol("C")
# Denklemde sayı yerine yazılabilen sabit: dN/dt = kN
k = sp.Symbol("k", positive=True)


def integration_constants(count):
    """C1, C2, ... sembollerini döndürür."""
    return sp.symbols(f"C1:{count + 1}")
