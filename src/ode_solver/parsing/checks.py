"""Belirsiz ya da hatalı yazımları yakalayan kontroller.

Yanlış tahmin edip sessizce başka bir denklemi çözmek yerine kullanıcıya
nasıl yazması gerektiğini söyleriz.
"""

import re

from ..errors import ParseError
from ..symbols import x, y
from .vocabulary import DX, DY, FUNCTION_PATTERN, Y_PRIME


def check_parentheses(text):
    opened, closed = text.count("("), text.count(")")
    if opened != closed:
        raise ParseError(
            f"{opened} tane '(' ama {closed} tane ')' var. Parantezleri kontrol et."
        )


def check_division(text):
    """``3/xy`` ya da ``1/x y`` gibi paydası belirsiz bölmeleri reddeder."""
    factor = r"(?!exp)(\d+\.?\d*|[xy]|pi|e)(\^\d+)?"
    rest = r"([a-z][a-z0-9^]*|\([^()]*\))"
    match = re.search(r"([\w.^]*)\s*/\s*" + factor + rest, text)
    if match:
        numerator = match.group(1) or "..."
        denominator = match.group(2) + (match.group(3) or "")
        tail = match.group(4)
        raise ParseError(
            f"'{match.group(0).strip()}' belirsiz: {numerator}/({denominator}{tail}) "
            f"ya da ({numerator}/{denominator})*{tail} yaz."
        )

    spaced = re.search(
        r"([\w.^]*)\s*/\s*([a-z]+|\d+\.?\d*)(\^\d+)?[ \t]+([a-z(\d])", text
    )
    if spaced:
        numerator = spaced.group(1) or "..."
        denominator = spaced.group(2) + (spaced.group(3) or "")
        raise ParseError(
            f"'{spaced.group(0).strip()}' belirsiz: {numerator}/({denominator} ...) mi "
            f"({numerator}/{denominator})*... mi? Parantez kullan."
        )


def check_powers_and_arguments(text):
    """``sinx^2``, ``sinxy``, ``e^2x`` ve ``x^1/2`` yazımlarını reddeder."""
    match = re.search(
        rf"({FUNCTION_PATTERN})\s*(\d*[xy])\s*\^\s*(-?\d+|[xy]|\([^()]*\))", text
    )
    if match:
        name, argument, power = match.groups()
        raise ParseError(
            f"'{name}{argument}^{power}' belirsiz: {name}({argument}^{power}) "
            f"ya da {name}({argument})^{power} yaz."
        )

    match = re.search(rf"({FUNCTION_PATTERN})\s*(\d*[xy][xy]+)", text)
    if match:
        name, argument = match.groups()
        raise ParseError(
            f"'{name}{argument}' belirsiz: {name}({argument}) "
            f"ya da {name}({argument[:-1]})*{argument[-1]} yaz."
        )

    match = re.search(r"e\s*\^\s*(-?\s*)(\d*\.?\d+[a-z(]|[xy][xy])", text)
    if match:
        power = match.group(1).strip() + match.group(2)
        raise ParseError(
            f"'e^{power}' belirsiz: e^({power}) ya da e^{power[:-1]}*{power[-1]} yaz."
        )

    if re.search(r"\^\s*1\s*/\s*\d", text):
        raise ParseError("'^1/2' belirsiz: kesirli üsleri parantezle yaz, örnek: x^(1/2)")


def check_symbols(expression):
    """x ve y dışında bir harf kaldıysa hata verir."""
    unknown = expression.free_symbols - {x, y, Y_PRIME, DX, DY}
    if not unknown:
        return
    names = sorted(str(symbol) for symbol in unknown)
    if names == ["c"]:
        raise ParseError("Sabit C'yi yazma, sadece denklemi yaz (C çözümde kendisi gelir).")
    if names == ["d"]:
        raise ParseError("dx ya da dy'yi y' ile birlikte kullanma.")
    raise ParseError(
        f"Tanınmayan harf(ler): {', '.join(names)}. Sadece x ve y kullan; "
        "fonksiyonları parantezle yaz, örnek: arctan(x)"
    )
