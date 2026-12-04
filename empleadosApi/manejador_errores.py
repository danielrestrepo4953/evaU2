"""Manejo seguro de errores para toda la API.

Se activa en settings.py con:
    REST_FRAMEWORK = {
        ...
        'EXCEPTION_HANDLER': 'empleadosApi.manejador_errores.manejador_errores_api',
    }

- Errores conocidos de DRF (400, 401, 403, 404, 405): se responden en JSON como siempre.
- Errores inesperados: se registran en el log del servidor y al cliente solo se le
  devuelve un mensaje genérico 500, sin traceback ni datos internos.
"""
import logging

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


def manejador_errores_api(exc, context):
    respuesta = exception_handler(exc, context)
    if respuesta is not None:
        return respuesta

    logger.exception('Error no controlado en %s', context.get('view'))
    return Response(
        {'detalle': 'Ocurrió un error interno en el servidor. Intente nuevamente más tarde.'},
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
