"""Kullanıcının yazdığı metni diferansiyel denkleme çevirir."""

from .equation import parse_equation, parse_known_solution
from .expression import parse_expression

__all__ = ["parse_equation", "parse_expression", "parse_known_solution"]
