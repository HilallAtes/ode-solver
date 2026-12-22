"""Uzun sürebilen SymPy çağrıları için zaman sınırı."""

import signal
import time


class _TimeLimitReached(BaseException):
    """BaseException: SymPy içindeki ``except Exception`` blokları yutamasın."""


# Çalışmakta olan en dıştaki çağrının bitiş zamanı.
_deadline = None


def _raise_time_limit(signum, frame):
    raise _TimeLimitReached


def run_with_timeout(function, seconds):
    """``function()`` sonucunu, süre dolarsa ya da hata olursa ``None`` döndürür.

    İç içe çağrılarda dıştaki sınır korunur. ``signal`` yalnızca ana iş
    parçacığında ve Unix'te çalıştığı için diğer durumlarda sınır uygulanmaz.
    """
    global _deadline
    outer_deadline = _deadline
    deadline = time.monotonic() + seconds
    if outer_deadline is not None:
        deadline = min(deadline, outer_deadline)

    try:
        signal.signal(signal.SIGALRM, _raise_time_limit)
        _set_alarm(deadline)
    except (ValueError, AttributeError):
        limited = False
    else:
        limited = True
        _deadline = deadline

    try:
        return function()
    except _TimeLimitReached:
        if outer_deadline is not None and time.monotonic() >= outer_deadline:
            raise
        return None
    except Exception:
        # SymPy desteklemediği ifadelerde çok çeşitli istisnalar fırlatıyor;
        # çağıran taraf için hepsi "bu yol işe yaramadı" demek.
        return None
    finally:
        if limited:
            signal.setitimer(signal.ITIMER_REAL, 0)
            _deadline = outer_deadline
            if outer_deadline is not None:
                _set_alarm(outer_deadline)


def _set_alarm(deadline):
    signal.setitimer(signal.ITIMER_REAL, max(deadline - time.monotonic(), 0.001))
