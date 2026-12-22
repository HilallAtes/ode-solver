"""Yöntem adları."""

from enum import Enum


class Method(Enum):
    """Kullanıcının seçebileceği yöntemler; değerler ekranda görünen adlardır."""

    SEPARABLE = "Ayrılabilir"
    HOMOGENEOUS = "Homojen"
    LINEAR = "Lineer"
    EXACT = "Exact"
    INTEGRATING_FACTOR = "İntegrasyon çarpanı"
    CONSTANT_COEFFICIENT = "Sabit katsayılı"
    REDUCTION_OF_ORDER = "Mertebe indirgeme"
