"""Birinci mertebe uygulama problemleri: artma-azalma ve sıcaklık.

İkisi de aynı denklemdir: ``dN/dt = k (N - M)``. Artma-azalmada M = 0'dır,
sıcaklık probleminde M ortam sıcaklığıdır. Çözüm ``N = M + (N0 - M) e^(kt)``.
"""

import re
from dataclasses import dataclass, field

import sympy as sp

from .errors import OdeSolverError, ParseError
from .parsing import parse_expression
from .parsing.normalize import normalize

UNIT = re.compile(
    r"\s*(tl|₺|\$|€|°\s*c|°|dk|dakika|min|yıl|yil|years?|saat|gün|kişi)\s*$", re.IGNORECASE
)


@dataclass(frozen=True)
class ExponentialModel:
    """``N(t) = ambient + (initial - ambient)·e^(rate·t)``"""

    initial: sp.Expr
    rate: sp.Expr
    ambient: sp.Expr = sp.Integer(0)
    steps: list = field(default_factory=list)

    @classmethod
    def from_measurement(cls, initial, time, value, ambient):
        """k bilinmiyorsa ikinci bir ölçümden bulur: ``N(time) = value``."""
        if time == 0:
            raise OdeSolverError("İkinci ölçümün zamanı 0 olamaz.")
        ratio = _ratio(initial, value, ambient)
        rate = sp.log(ratio) / time
        steps = [
            f"{value} = {_formula(initial, ambient)}·e^({time}k)",
            f"k = ln({ratio}) / {time} = {rate.evalf(6)}",
        ]
        return cls(initial, rate, ambient, steps)

    def value_at(self, time):
        return self.ambient + (self.initial - self.ambient) * sp.exp(self.rate * time)

    def time_when(self, value):
        """Değerin ``value`` olduğu anı bulur."""
        if self.rate == 0:
            raise OdeSolverError("k = 0 ise değer hiç değişmez.")
        time = sp.log(_ratio(self.initial, value, self.ambient)) / self.rate
        if time.evalf() < 0:
            raise OdeSolverError(
                f"Değer t > 0 için {value} olmaz; yanlış yönde değişiyor (t = {time.evalf(4)})."
            )
        return time


def _ratio(initial, value, ambient):
    if initial == ambient:
        raise OdeSolverError("Başlangıç değeri ortamla aynıysa değer hiç değişmez.")
    ratio = sp.nsimplify((value - ambient) / (initial - ambient))
    if ratio <= 0:
        raise OdeSolverError(
            f"Değer {initial} ile başlayıp {value} olamaz; {ambient} sınırını geçemez."
        )
    return ratio


def parse_number(text):
    """``20.000 TL``, ``%5``, ``0,05`` ya da ``ln2/5`` yazımlarını sayıya çevirir."""
    cleaned = UNIT.sub("", text.strip())
    percent = re.fullmatch(r"%\s*(.+)|(.+?)\s*%", cleaned)
    if percent:
        return parse_number(percent.group(1) or percent.group(2)) / 100
    # 20.000 binlik ayırıcıdır, 0.045 ise ondalık.
    if re.fullmatch(r"[1-9]\d{0,2}(\.\d{3})+", cleaned):
        cleaned = cleaned.replace(".", "")
    if not cleaned:
        raise ParseError("Sayı eksik.")
    value = parse_expression(normalize(cleaned))
    if value.free_symbols or not value.is_real:
        raise ParseError(f"Sayı olmalı: '{text.strip()}'")
    return value


def solve_problem(initial, ambient="0", rate="", known_time="", known_value="",
                  ask_time="", ask_value=""):
    """Kutulara yazılan metinlerle problemi çözüp ``(model, satırlar)`` döndürür.

    ``rate`` boşsa k, ``known_time`` ve ``known_value`` ölçümünden bulunur.
    ``ask_time`` o andaki değeri, ``ask_value`` o değere ulaşma süresini sorar.
    """
    start = _field("Başlangıç değeri", initial)
    limit = _field("Ortam sıcaklığı", ambient or "0")
    if rate.strip():
        model = ExponentialModel(start, _field("k", rate), limit)
    elif known_time.strip() and known_value.strip():
        model = ExponentialModel.from_measurement(
            start, _field("Ölçüm zamanı", known_time), _field("Ölçülen değer", known_value), limit
        )
    else:
        raise ParseError("k oranını ya da ikinci bir ölçümü (zaman ve değer) yaz.")

    equation = "dN/dt = k·N" if limit == 0 else f"dT/dt = k·(T - {limit})"
    name = "N" if limit == 0 else "T"
    lines = [
        f"Denklem: {equation}",
        f"Ayrılabilir: ∫ d{name}/({name} - {limit}) = ∫ k dt" if limit != 0
        else "Ayrılabilir: ∫ dN/N = ∫ k dt",
        f"t = 0'da {name} = {start} koyunca:  {name} = {_formula(start, limit)}·e^(kt)",
        *model.steps,
        f"{name}(t) = {_formula(start, limit)}·e^({model.rate.evalf(5)}·t)",
        "",
    ]
    if ask_time.strip():
        time = _field("Sorulan zaman", ask_time)
        lines.append(f"t = {time} için {name} = {model.value_at(time).evalf(7)}")
    if ask_value.strip():
        value = _field("Sorulan değer", ask_value)
        lines.append(f"{name} = {value} olması için t = {model.time_when(value).evalf(5)}")
    return model, lines


def _formula(initial, ambient):
    """``100 - 50`` gibi, üstel terimin önündeki kısmı yazar."""
    difference = initial - ambient
    if ambient == 0:
        return str(difference)
    return f"{ambient} {'-' if difference < 0 else '+'} {abs(difference)}"


def _field(name, text):
    try:
        return parse_number(text)
    except ParseError as error:
        raise ParseError(f"{name}: {error}") from error
