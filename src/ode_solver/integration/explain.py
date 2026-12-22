"""İntegralin hangi yöntemle alındığını açıklar."""

from collections import deque

from sympy.integrals.manualintegrate import integral_steps

from ..timeout import run_with_timeout


def describe_method(expression, variable):
    """Kullanılan ilk önemli yöntemi yazıyla döndürür, bulunamazsa ``None``."""
    root = run_with_timeout(lambda: integral_steps(expression, variable), 5)
    if root is None:
        return None

    pending = deque([root])
    while pending:
        rule = pending.popleft()
        name = type(rule).__name__
        if name == "PartsRule":
            return f"Kısmi integrasyon: u = {rule.u},  dv = ({rule.dv}) d{variable}"
        if name == "CyclicPartsRule":
            return "Kısmi integrasyon (iki kez yapıp aynı integrale dönülüyor)"
        if name == "URule":
            return f"Değişken değiştirme: u = {rule.u_func}"
        pending.extend(_child_rules(rule))
    return None


def _child_rules(rule):
    for value in vars(rule).values():
        children = value if isinstance(value, list) else [value]
        yield from (child for child in children if hasattr(child, "integrand"))
