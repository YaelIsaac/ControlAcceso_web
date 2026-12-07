# ==========================================================
#  hora.py  ->  Hora del centro de México
#  El servidor del hosting no usa nuestra zona horaria.
# ==========================================================
from datetime import datetime
from zoneinfo import ZoneInfo

ZONA = ZoneInfo('America/Mexico_City')


def ahora():
    return datetime.now(ZONA)


def hoy():
    return ahora().date()
