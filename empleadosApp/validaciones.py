"""Validaciones del RUT compartidas por el formulario web y la API de empleados."""
import re

from django.db.models import Value
from django.db.models.functions import Replace, Upper

from empleadosApp.models import Empleado

PATRON_RUT = re.compile(r'^(\d{1,2})\.?(\d{3})\.?(\d{3})-?([\dkK])$')


def normalizar_rut(rut):
    """Devuelve el RUT con formato 12.345.678-9, o None si el formato no es válido."""
    rut = (rut or '').strip().replace(' ', '')
    coincidencia = PATRON_RUT.match(rut)
    if not coincidencia:
        return None
    millones, miles, unidades, dv = coincidencia.groups()
    return f"{millones}.{miles}.{unidades}-{dv.upper()}"


def rut_repetido(rut_normalizado, excluir_pk=None):
    """Indica si otro empleado ya tiene ese RUT.
    Se compara sin puntos porque los empleados antiguos pueden tenerlo guardado así."""
    return (Empleado.objects
            .annotate(rut_sin_puntos=Upper(Replace('rut', Value('.'), Value(''))))
            .filter(rut_sin_puntos=rut_normalizado.replace('.', ''))
            .exclude(pk=excluir_pk)
            .exists())
