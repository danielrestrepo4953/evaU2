from django.shortcuts import get_object_or_404, render
from vehiculosApp.models import Vehiculo
from reparacionesApp.models import Reparacion, RepuestoUtilizado
from django.http import JsonResponse
from reparacionesApi.serializers import (
    RepuestoUtilizadoOutputSerializer,
    VehiculoSerializer,
    VehiculoConReparacionesSerializer,
    ReparacionSerializer,
    ReparacionConRepuestosSerializer,
    ReparacionActualizarInputSerializer,
    ReparacionRegistroInputSerializer,
)
from repuestosApi.serializer import RepuestoPublicSerializer
from rest_framework.response import Response
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema, OpenApiExample, OpenApiResponse
from django.db import transaction
from reparacionesApi.permissions import ReparacionesModelPermissions
# Create your views here.
@extend_schema(
    methods=['GET'],
    tags=['Reparaciones'],
    summary='Listado de reparaciones por vehículo',
    description='Obtiene las reparaciones agrupadas por vehículo y sus repuestos utilizados.',
    responses={
        200: VehiculoConReparacionesSerializer(many=True),
        401: OpenApiResponse(description='Autenticación requerida.'),
        403: OpenApiResponse(description='Permisos insuficientes para consultar reparaciones.'),
    },
)
@extend_schema(
    methods=['POST'],
    tags=['Reparaciones'],
    summary='Registro de reparación',
    description='Registra una reparación para un vehículo existente, junto con los repuestos utilizados.',
    request=ReparacionRegistroInputSerializer,
    responses={
        201: ReparacionConRepuestosSerializer,
        400: OpenApiResponse(description='Datos invalidos'),
        401: OpenApiResponse(description='Autenticación requerida.'),
        403: OpenApiResponse(description='Permisos insuficientes para registrar reparaciones.'),
    },
    examples=[
        OpenApiExample(
            name='Registro de reparación',
            description=(
                'Registra una reparación para un vehículo existente. '
                'Los repuestos se identifican por su ID y cantidad.'
            ),
            value={
                'reparacion': {
                    'vehiculo_id': 1,
                    'detalle': 'Cambio de pastillas de freno delanteras',
                },
                'repuestos_utilizados': [
                    {'repuesto_id': 3, 'cantidad': 2},
                ],
            },
            request_only=True,
        ),
        OpenApiExample(
            name='Reparación registrada',
            description='Respuesta con la misma estructura de reparación usada en el GET.',
            value={
                'reparacion': {
                    'id': 1,
                    'detalle': 'Cambio de pastillas de freno delanteras',
                    'fecha': '2026-12-06',
                    'vehiculo_id': 1,
                },
                'repuestos_utilizados': [
                    {
                        'id': 3,
                        'codigo': 'FRE-003',
                        'nombre': 'Pastillas de freno',
                        'cantidad': 2,
                    },
                ],
            },
            response_only=True,
            status_codes=['201'],
        ),
    ],
)
@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated, ReparacionesModelPermissions])

def repuestos_vehiculo_lista(request):
    if request.method == 'GET':
        reparacion = Reparacion.objects.all()
        detalle_rep = RepuestoUtilizado.objects.all()
        vehiculos = Vehiculo.objects.all()
        list4 = []
        for vehiculo in vehiculos:

            list3 = []
            reparacion_vehiculo = reparacion.filter(vehiculo_id=vehiculo.id)
            for repar in reparacion_vehiculo:
                rep_utilizado = detalle_rep.filter(
                    reparacion=repar.id
                ).select_related('repuesto')
                list2 = RepuestoUtilizadoOutputSerializer(
                    rep_utilizado,
                    many=True,
                ).data
                reparacion_serializer = ReparacionSerializer(repar)
                #list3 = []
                list3.append({'reparacion': reparacion_serializer.data, 'repuestos_utilizados': list2})
            vehiculo_serializer = VehiculoSerializer(vehiculo)
            list4.append({'vehiculo': vehiculo_serializer.data, 'reparaciones': list3})
        return Response(list4, status=status.HTTP_200_OK)

    elif request.method == 'POST':
        serializer = ReparacionRegistroInputSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            reparacion_data = serializer.validated_data['reparacion']
            reparacion = Reparacion.objects.create(**reparacion_data)
            repuestos_utilizados = serializer.validated_data.get(
                'repuestos_utilizados',
                [],
            )
            RepuestoUtilizado.objects.bulk_create([
                RepuestoUtilizado(reparacion=reparacion, **repuesto_data)
                for repuesto_data in repuestos_utilizados
            ])

        return Response(
            _reparacion_response(reparacion),
            status=status.HTTP_201_CREATED,
        )

def _reparacion_response(reparacion):
    return {
        'reparacion': ReparacionSerializer(reparacion).data,
        'repuestos_utilizados': RepuestoUtilizadoOutputSerializer(
            reparacion.repuestos_utilizados.select_related('repuesto'),
            many=True,
        ).data,
    }


@extend_schema(
    methods=['GET'],
    tags=['Reparaciones'],
    summary='Consultar reparación de un vehículo',
    description='Obtiene una reparación y sus repuestos utilizados para el vehículo indicado.',
    responses={
        200: ReparacionConRepuestosSerializer,
        404: OpenApiResponse(description='No se encontró la reparación para ese vehículo.'),
        401: OpenApiResponse(description='Autenticación requerida.'),
        403: OpenApiResponse(description='Permisos insuficientes para consultar reparaciones.'),
    },
)
@extend_schema(
    methods=['PUT'],
    tags=['Reparaciones'],
    summary='Actualizar reparación de un vehículo',
    description=(
        'Actualiza parcialmente una reparación. Los campos omitidos no cambian. '
        'Si se envía repuestos_utilizados, reemplaza la lista actual; una lista '
        'vacía elimina todos los repuestos utilizados. El vehículo no se puede cambiar.'
    ),
    request=ReparacionActualizarInputSerializer,
    responses={
        200: ReparacionConRepuestosSerializer,
        400: OpenApiResponse(description='Datos inválidos.'),
        404: OpenApiResponse(description='No se encontró la reparación para ese vehículo.'),
        401: OpenApiResponse(description='Autenticación requerida.'),
        403: OpenApiResponse(description='Permisos insuficientes para actualizar reparaciones.'),
    },
    examples=[
        OpenApiExample(
            name='Actualización parcial de reparación',
            description=(
                'Se actualiza el detalle y se reemplaza la lista completa de repuestos '
                'utilizados.'
            ),
            value={
                'reparacion': {
                    'detalle': 'Cambio de pastillas y limpieza de frenos',
                },
                'repuestos_utilizados': [
                    {'repuesto_id': 3, 'cantidad': 2},
                ],
            },
            request_only=True,
        ),
    ],
)
@extend_schema(
    methods=['DELETE'],
    tags=['Reparaciones'],
    summary='Eliminar reparación de un vehículo',
    description='Elimina la reparación indicada y sus registros de repuestos utilizados.',
    responses={
        204: OpenApiResponse(description='Reparación eliminada.'),
        404: OpenApiResponse(description='No se encontró la reparación para ese vehículo.'),
        401: OpenApiResponse(description='Autenticación requerida.'),
        403: OpenApiResponse(description='Permisos insuficientes para eliminar reparaciones.'),
    },
)
@api_view(['GET', 'PUT', 'DELETE'])
@permission_classes([IsAuthenticated, ReparacionesModelPermissions])
def repuestos_vehiculo_detalle(request, vehiculo_id, reparacion_id):
    reparacion = get_object_or_404(
        Reparacion,
        id=reparacion_id,
        vehiculo_id=vehiculo_id,
    )

    if request.method == 'GET':
        return Response(_reparacion_response(reparacion), status=status.HTTP_200_OK)

    if request.method == 'PUT':
        serializer = ReparacionActualizarInputSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            reparacion_data = serializer.validated_data.get('reparacion', {})
            if 'detalle' in reparacion_data:
                reparacion.detalle = reparacion_data['detalle']
                reparacion.save(update_fields=['detalle'])

            if 'repuestos_utilizados' in serializer.validated_data:
                reparacion.repuestos_utilizados.all().delete()
                RepuestoUtilizado.objects.bulk_create([
                    RepuestoUtilizado(reparacion=reparacion, **repuesto_data)
                    for repuesto_data in serializer.validated_data['repuestos_utilizados']
                ])

        return Response(_reparacion_response(reparacion), status=status.HTTP_200_OK)

    with transaction.atomic():
        reparacion.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)