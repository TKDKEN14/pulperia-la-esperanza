"""Funciones para mostrar números y fechas en las páginas."""
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["", "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def a_decimal(valor):
    """Convierte lo que escribió el usuario (o lo que trae SQL Server) en Decimal."""
    if valor is None:
        return None
    if isinstance(valor, Decimal):
        return valor
    try:
        numero = Decimal(str(valor).strip().replace(",", "."))
    except (InvalidOperation, ValueError):
        return None
    return numero if numero.is_finite() else None


def a_entero(valor, defecto=0):
    try:
        return int(str(valor).strip())
    except (TypeError, ValueError):
        return defecto


def lempiras(valor):
    """1234.5 -> L 1,234.50"""
    numero = a_decimal(valor) or Decimal(0)
    signo = "-" if numero < 0 else ""
    return f"{signo}L {abs(numero):,.2f}"


def numero(valor):
    """Entero con separador de miles."""
    try:
        return f"{int(valor):,}"
    except (TypeError, ValueError):
        return str(valor)


def fecha(valor):
    if isinstance(valor, (date, datetime)):
        return valor.strftime("%d/%m/%Y")
    return valor or ""


def fecha_hora(valor):
    if isinstance(valor, datetime):
        return valor.strftime("%d/%m/%Y %H:%M")
    return fecha(valor)


def fecha_larga(valor):
    """lunes 1 de diciembre de 2026"""
    if isinstance(valor, datetime):
        valor = valor.date()
    if isinstance(valor, date):
        return f"{DIAS[valor.weekday()]} {valor.day} de {MESES[valor.month]} de {valor.year}"
    return str(valor)


def mes(valor):
    try:
        return MESES[int(valor)]
    except (TypeError, ValueError, IndexError):
        return str(valor)


def registrar(app):
    for funcion in (lempiras, numero, fecha, fecha_hora, fecha_larga, mes):
        app.add_template_filter(funcion)
