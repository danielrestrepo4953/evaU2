from django.db.models.deletion import ProtectedError, RestrictedError
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from drf_spectacular.utils import (
    OpenApiExample,
    OpenApiResponse,
    PolymorphicProxySerializer,
    extend_schema,
)

from repuestosApi.serializer import RepuestoAdminSerializer, RepuestoPublicSerializer
from repuestosApp.models import repuestos as Repuesto


def es_administrador(user):
    return user.is_superuser or user.groups.filter(name='Administrador').exists()


def obtener_serializer(user):
    if es_administrador(user):
        return RepuestoAdminSerializer
    return RepuestoPublicSerializer


REPUESTO_POR_PERFIL = PolymorphicProxySerializer(
    component_name='RepuestoPorPerfil',
    serializers=[RepuestoPublicSerializer, RepuestoAdminSerializer],
    resource_type_field_name=None,
)
EJEMPLO_REPUESTO = OpenApiExample(
    'Crear repuesto',
    request_only=True,
    value={
        'codigo': 'REP-001',
        'nombre': 'Bujía',
        'detalle': 'Bujía de encendido',
        'precio': 5000,
        'stock': 12,
        'imagen': 'bujia.png',
    },
)
EJEMPLO_REPUESTO_PUBLICO = OpenApiExample(
    'Respuesta para usuario',
    response_only=True,
    value={
        'id': 1,
        'codigo': 'REP-001',
        'nombre': 'Bujía',
        'precio': 5000,
        'stock': 12,
    },
)
EJEMPLO_REPUESTO_ADMIN = OpenApiExample(
    'Respuesta para administrador',
    response_only=True,
    value={
        'id': 1,
        'codigo': 'REP-001',
        'nombre': 'Bujía',
        'detalle': 'Bujía de encendido',
        'precio': 5000,
        'stock': 12,
        'imagen': '/media/images/repuestos/bujia.png',
        'creado': '2026-12-07T10:00:00-03:00',
    },
)
EJEMPLO_LISTA_PUBLICA = OpenApiExample(
    'Listado para usuario',
    response_only=True,
    value={
        'repuestos': [
            {
                'id': 1,
                'codigo': 'REP-001',
                'nombre': 'Bujía',
                'precio': 5000,
                'stock': 12,
            },
        ],
    },
)
EJEMPLO_LISTA_ADMIN = OpenApiExample(
    'Listado para administrador',
    response_only=True,
    value={
        'repuestos': [
            {
                'id': 1,
                'codigo': 'REP-001',
                'nombre': 'Bujía',
                'detalle': 'Bujía de encendido',
                'precio': 5000,
                'stock': 12,
                'imagen': '/media/images/repuestos/bujia.png',
                'creado': '2026-12-07T10:00:00-03:00',
            },
        ],
    },
)


def _crear_repuesto(request):
    if not es_administrador(request.user):
        return Response(
            {'detalle': 'No tiene permisos para crear repuestos.'},
            status=status.HTTP_403_FORBIDDEN,
        )

    serializer = RepuestoAdminSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


def _manejar_lista(request, envuelta=False):
    if request.method == 'GET':
        queryset = Repuesto.objects.all()
        serializer_class = obtener_serializer(request.user)
        data = serializer_class(queryset, many=True).data
        return Response({'repuestos': data} if envuelta else data)
    return _crear_repuesto(request)


@extend_schema(
    methods=['GET'],
    tags=['Repuestos'],
    operation_id='repuestos_compat_list',
    summary='Listar repuestos (formato compatible)',
    description='Devuelve la lista dentro de la propiedad JSON "repuestos".',
    responses={
        200: OpenApiResponse(
            description='Lista de repuestos filtrada según el perfil autenticado.',
        ),
        401: OpenApiResponse(description='Token ausente, inválido o expirado.'),
    },
    examples=[EJEMPLO_LISTA_PUBLICA, EJEMPLO_LISTA_ADMIN],
)
@extend_schema(
    methods=['POST'],
    tags=['Repuestos'],
    operation_id='repuestos_compat_create',
    summary='Crear repuesto (solo Administrador)',
    request=RepuestoAdminSerializer,
    responses={
        201: RepuestoAdminSerializer,
        400: OpenApiResponse(description='Datos inválidos; se detallan los errores por campo.'),
        401: OpenApiResponse(description='Token ausente, inválido o expirado.'),
        403: OpenApiResponse(description='El usuario no tiene permisos para crear repuestos.'),
    },
    examples=[EJEMPLO_REPUESTO],
)
@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def repuestos(request):
    return _manejar_lista(request, envuelta=True)


@extend_schema(exclude=True)
@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def repuesto_lista(request):
    return _manejar_lista(request)


def _manejar_detalle(request, pk):
    try:
        repuesto = Repuesto.objects.get(pk=pk)
    except Repuesto.DoesNotExist:
        return Response(
            {'detalle': 'Repuesto no encontrado.'},
            status=status.HTTP_404_NOT_FOUND,
        )

    if request.method == 'GET':
        serializer_class = obtener_serializer(request.user)
        return Response(serializer_class(repuesto).data)

    if not es_administrador(request.user):
        return Response(
            {'detalle': 'No tiene permisos para modificar o eliminar repuestos.'},
            status=status.HTTP_403_FORBIDDEN,
        )

    if request.method == 'PUT':
        serializer = RepuestoAdminSerializer(repuesto, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    try:
        repuesto.delete()
    except (ProtectedError, RestrictedError):
        return Response(
            {'detalle': 'No se puede eliminar el repuesto porque está asociado a una compra.'},
            status=status.HTTP_409_CONFLICT,
        )
    return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(
    methods=['GET'],
    tags=['Repuestos'],
    operation_id='repuesto_retrieve',
    summary='Consultar un repuesto',
    responses={
        200: REPUESTO_POR_PERFIL,
        401: OpenApiResponse(description='Token ausente, inválido o expirado.'),
        404: OpenApiResponse(description='Repuesto no encontrado.'),
    },
    examples=[EJEMPLO_REPUESTO_PUBLICO, EJEMPLO_REPUESTO_ADMIN],
)
@extend_schema(
    methods=['PUT'],
    tags=['Repuestos'],
    operation_id='repuesto_update',
    summary='Actualizar un repuesto (solo Administrador)',
    description='Se pueden enviar solo los campos que se desean modificar.',
    request=RepuestoAdminSerializer,
    responses={
        200: RepuestoAdminSerializer,
        400: OpenApiResponse(description='Datos inválidos; se detallan los errores por campo.'),
        401: OpenApiResponse(description='Token ausente, inválido o expirado.'),
        403: OpenApiResponse(description='El usuario no tiene permisos para actualizar repuestos.'),
        404: OpenApiResponse(description='Repuesto no encontrado.'),
    },
    examples=[EJEMPLO_REPUESTO],
)
@extend_schema(
    methods=['DELETE'],
    tags=['Repuestos'],
    operation_id='repuesto_delete',
    summary='Eliminar un repuesto (solo Administrador)',
    responses={
        204: OpenApiResponse(description='Repuesto eliminado.'),
        401: OpenApiResponse(description='Token ausente, inválido o expirado.'),
        403: OpenApiResponse(description='El usuario no tiene permisos para eliminar repuestos.'),
        404: OpenApiResponse(description='Repuesto no encontrado.'),
        409: OpenApiResponse(description='El repuesto está asociado a una compra.'),
    },
)
@api_view(['GET', 'PUT', 'DELETE'])
@permission_classes([IsAuthenticated])
def repuesto_detalle(request, pk):
    return _manejar_detalle(request, pk)


@extend_schema(exclude=True)
@api_view(['GET', 'PUT', 'DELETE'])
@permission_classes([IsAuthenticated])
def repuesto_detalle_legacy(request, pk):
    return _manejar_detalle(request, pk)
