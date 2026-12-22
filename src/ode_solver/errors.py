"""Paketin kullandığı hata sınıfları."""


class OdeSolverError(Exception):
    """Kullanıcıya gösterilebilecek bütün hataların ortak sınıfı."""


class ParseError(OdeSolverError, ValueError):
    """Girilen denklem anlaşılamadı ya da belirsiz yazılmış."""


class SolverError(OdeSolverError):
    """Denklem seçilen yöntemle çözülemedi.

    ``steps``, hataya kadar tamamlanan adımları tutar.
    """

    def __init__(self, message):
        super().__init__(message)
        self.steps = []


class MethodNotApplicableError(SolverError):
    """Denklem seçilen yöntemin türüne uymuyor."""


class IntegrationError(SolverError):
    """Yöntem uygun ama gereken bir integral alınamadı."""
