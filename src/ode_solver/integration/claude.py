"""SymPy'nin alamadığı integraller için isteğe bağlı Claude yedeği.

``anthropic`` paketi kurulu ve API anahtarı tanımlı değilse kapalıdır.
Gelen cevap, türevi alınıp doğrulanmadan kabul edilmez.
"""

import json
import os
import re

import sympy as sp

from .verify import is_antiderivative

try:
    import anthropic
except ImportError:
    anthropic = None

MODEL = "claude-opus-5-5"
MAX_ATTEMPTS = 2

# Cevapta yalnızca bu isimler geçebilir; dışarıdan gelen metni serbestçe
# değerlendirmek güvenli değil.
ALLOWED_NAMES = {
    "x", "y", "u", "v", "E", "pi", "I",
    "sin", "cos", "tan", "cot", "sec", "csc",
    "asin", "acos", "atan", "acot", "asinh", "acosh", "atanh",
    "sinh", "cosh", "tanh", "exp", "log", "sqrt", "Abs",
}
VARIABLE_NAMES = {"x", "y", "u", "v"}

RESPONSE_FORMAT = {
    "type": "json_schema",
    "schema": {
        "type": "object",
        "properties": {"method": {"type": "string"}, "result": {"type": "string"}},
        "required": ["method", "result"],
        "additionalProperties": False,
    },
}


def is_available():
    has_key = os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN")
    return anthropic is not None and bool(has_key)


def integrate(expression, variable, steps):
    """Claude'a sorar; doğrulanmış sonucu ya da ``None`` döndürür."""
    client = anthropic.Anthropic()
    messages = [{"role": "user", "content": _build_prompt(expression, variable)}]

    for _ in range(MAX_ATTEMPTS):
        response = _request(client, messages, steps)
        if response is None:
            return None

        text = next((block.text for block in response.content if block.type == "text"), "")
        try:
            answer = json.loads(text)
        except json.JSONDecodeError:
            steps.append("Claude'un cevabı okunamadı.")
            return None
        if not answer["result"].strip():
            steps.append("Claude: bu integral elementer fonksiyonlarla yazılamıyor.")
            return None

        result = parse_answer(answer["result"], expression, variable)
        if result is not None and is_antiderivative(result, expression, variable):
            steps.append(f"Claude'un sonucu türev alınarak doğrulandı ({answer['method']}).")
            return result

        steps.append(f"Claude'un sonucu doğrulanamadı: {answer['result']}")
        messages += [
            {"role": "assistant", "content": response.content},
            {"role": "user", "content": "Bu sonucun türevi ilk ifadeyi vermiyor. Tekrar hesapla."},
        ]
    return None


def parse_answer(text, expression, variable):
    """Cevabı, yalnızca izin verilen isimleri içeriyorsa SymPy ifadesine çevirir."""
    text = text.replace("^", "**")
    if not re.fullmatch(r"[0-9a-zA-Z_+\-*/().,\s]*", text):
        return None
    if set(re.findall(r"[A-Za-z_]+", text)) - ALLOWED_NAMES:
        return None

    namespace = {name: getattr(sp, name) for name in ALLOWED_NAMES - VARIABLE_NAMES}
    # Semboller programdakilerle aynı olmalı (örneğin x pozitif tanımlı).
    namespace.update({str(symbol): symbol for symbol in expression.free_symbols | {variable}})
    try:
        return sp.sympify(text, locals=namespace)
    except (sp.SympifyError, TypeError, ValueError, AttributeError):
        return None


def _build_prompt(expression, variable):
    constants = sorted(str(s) for s in expression.free_symbols if s != variable)
    constants_note = f" {', '.join(constants)} sabittir." if constants else ""
    return (
        f"Şu belirsiz integrali al: ∫ ({sp.sstr(expression)}) d{variable}.{constants_note} "
        "Sonucu SymPy'nin okuyabileceği tek satırlık bir ifade olarak ver. "
        f"Sadece şu isimleri kullan: {', '.join(sorted(ALLOWED_NAMES))}. "
        "Çarpma için *, üs için ** kullan. + C ekleme. "
        "Sonuç elementer fonksiyonlarla yazılamıyorsa 'result' alanını boş bırak."
    )


def _request(client, messages, steps):
    try:
        response = client.beta.messages.create(
            model=MODEL,
            max_tokens=16000,
            output_config={"effort": "medium", "format": RESPONSE_FORMAT},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            messages=messages,
        )
    except anthropic.AuthenticationError:
        steps.append("Claude: API anahtarı geçersiz.")
    except anthropic.RateLimitError:
        steps.append("Claude: istek sınırı doldu, biraz sonra tekrar dene.")
    except anthropic.APIConnectionError:
        steps.append("Claude: internet bağlantısı yok.")
    except anthropic.APIStatusError as error:
        steps.append(f"Claude: sunucu hatası ({error.status_code}).")
    else:
        if response.stop_reason != "refusal":
            return response
        steps.append("Claude bu soruyu cevaplamadı.")
    return None
