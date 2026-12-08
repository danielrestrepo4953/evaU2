from django.db.models import ProtectedError, RestrictedError
from drf_spectacular.utils import OpenApiExample, OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from clientesApp.models import Cliente
from clientesVehiculosApp.models import ClienteVehiculo
from clientesApi.serializers import (
    ClienteAdminSerializer,
    ClientePublicSerializer,
    ClienteVehiculoSerializer,
)


# ---------------------------------------------------------------------------
# Helpers de permisos y respuestas
# ---------------------------------------------------------------------------

def es_administrador(user):
    return user.is_superuser or user.groups.filter(name='Administrador').exists()


def obtener_serializer_cliente(user):
    if es_administrador(user):
        return ClienteAdminSerializer
    return ClientePublicSerializer


def sin_permiso(mensaje):
    return Response({'detalle': mensaje}, status=status.HTTP_403_FORBIDDEN)


def no_encontrado(mensaje):
    return Response({'detalle': mensaje}, status=status.HTTP_404_NOT_FOUND)


RESP_400 = OpenApiResponse(description='Datos inválidos. Se indica el error por campo.')
RESP_401 = OpenApiResponse(description='Token ausente, inválido o expirado.')
RESP_403 = OpenApiResponse(description='El usuario no tiene permisos para esta operación.')
RESP_404 = OpenApiResponse(description='Registro no encontrado.')

EJEMPLO_CLIENTE = OpenApiExample(
    'Crear cliente',
    request_only=True,
    value={
        'nombre': 'Valentina',
        'apellido': 'Muñoz',
        'correo': 'valentina@correo.cl',
        'cargo': 'Gerente',
        'telefono': '+56 9 8765 4321',
        'direccion': 'Av. Balmaceda 450, La Serena',
        'saldo': '150000.00',
    },
)

EJEMPLO_ASOCIACION_CV = OpenApiExample(
    'Asociar vehículo a cliente',
    request_only=True,
    value={
        'cliente': 1,
        'vehiculo': 1,
        'observacion': 'Vehículo ingresando a mantención preventiva',
    },
)


# ---------------------------------------------------------------------------
# MANTENEDOR: CLIENTES
# ---------------------------------------------------------------------------

@extend_schema(
    methods=['GET'],
    tags=['Clientes'],
    summary='Listar clientes',
    description='Administrador: todos los campos. Usuario normal: solo campos públicos (oculta correo, teléfono, dirección y saldo).',
    parameters=[OpenApiParameter('q', str, description='Buscar por nombre o apellido.')],
    responses={200: ClienteAdminSerializer(many=True), 401: RESP_401},
)
@extend_schema(
    methods=['POST'],
    tags=['Clientes'],
    summary='Registrar cliente (solo Administrador)',
    request=ClienteAdminSerializer,
    responses={201: ClienteAdminSerializer, 400: RESP_400, 401: RESP_401, 403: RESP_403},
    examples=[EJEMPLO_CLIENTE],
)
@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def cliente_lista(request):
    if request.method == 'GET':
        clientes = Cliente.objects.all()
        busqueda = request.query_params.get('q', '').strip()
        if busqueda:
            clientes = clientes.filter(nombre__icontains=busqueda) | clientes.filter(apellido__icontains=busqueda)
        serializer_clase = obtener_serializer_cliente(request.user)
        return Response(serializer_clase(clientes, many=True).data)

    # POST
    if not es_administrador(request.user):
        return sin_permiso('No tiene permisos para registrar clientes.')
    serializer = ClienteAdminSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(
    methods=['GET'],
    tags=['Clientes'],
    summary='Consultar un cliente por ID',
    responses={200: ClienteAdminSerializer, 401: RESP_401, 404: RESP_404},
)
@extend_schema(
    methods=['PUT'],
    tags=['Clientes'],
    summary='Modificar cliente (solo Administrador)',
    request=ClienteAdminSerializer,
    responses={200: ClienteAdminSerializer, 400: RESP_400, 401: RESP_401, 403: RESP_403, 404: RESP_404},
)
@extend_schema(
    methods=['DELETE'],
    tags=['Clientes'],
    summary='Eliminar cliente (solo Administrador)',
    responses={204: OpenApiResponse(description='Cliente eliminado.'), 401: RESP_401, 403: RESP_403, 404: RESP_404},
)
@api_view(['GET', 'PUT', 'DELETE'])
@permission_classes([IsAuthenticated])
def cliente_detalle(request, pk):
    try:
        cliente = Cliente.objects.get(pk=pk)
    except Cliente.DoesNotExist:
        return no_encontrado('Cliente no encontrado.')

    if request.method == 'GET':
        serializer_clase = obtener_serializer_cliente(request.user)
        return Response(serializer_clase(cliente).data)

    if not es_administrador(request.user):
        return sin_permiso('No tiene permisos para modificar o eliminar clientes.')

    if request.method == 'PUT':
        serializer = ClienteAdminSerializer(cliente, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    # DELETE
    try:
        cliente.delete()
    except (RestrictedError, ProtectedError):
        return Response(
            {'detalle': 'No se puede eliminar el cliente porque tiene registros asociados.'},
            status=status.HTTP_409_CONFLICT,
        )
    return Response(status=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------------------
# TRANSACCIÓN: CLIENTES - VEHÍCULOS
# ---------------------------------------------------------------------------

@extend_schema(
    methods=['GET'],
    tags=['Clientes-Vehículos'],
    summary='Listar asociaciones Cliente - Vehículo',
    parameters=[OpenApiParameter('cliente', int, description='Filtrar por ID de cliente.')],
    responses={200: ClienteVehiculoSerializer(many=True), 401: RESP_401, 403: RESP_403},
)
@extend_schema(
    methods=['POST'],
    tags=['Clientes-Vehículos'],
    summary='Asociar un vehículo a un cliente',
    request=ClienteVehiculoSerializer,
    responses={201: ClienteVehiculoSerializer, 400: RESP_400, 401: RESP_401, 403: RESP_403},
    examples=[EJEMPLO_ASOCIACION_CV],
)
@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def cliente_vehiculo_lista(request):
    if request.method == 'GET':
        if not (es_administrador(request.user) or request.user.has_perm('clientesVehiculosApp.view_clientevehiculo')):
            return sin_permiso('No tiene permisos para ver las asociaciones cliente-vehículo.')
        asociaciones = ClienteVehiculo.objects.select_related('cliente', 'vehiculo').all()
        cliente_id = request.query_params.get('cliente')
        if cliente_id and cliente_id.isdigit():
            asociaciones = asociaciones.filter(cliente_id=cliente_id)
        return Response(ClienteVehiculoSerializer(asociaciones, many=True).data)

    # POST
    if not (es_administrador(request.user) or request.user.has_perm('clientesVehiculosApp.add_clientevehiculo')):
        return sin_permiso('No tiene permisos para registrar asociaciones cliente-vehículo.')
    serializer = ClienteVehiculoSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(
    methods=['GET'],
    tags=['Clientes-Vehículos'],
    summary='Consultar una asociación Cliente - Vehículo',
    responses={200: ClienteVehiculoSerializer, 401: RESP_401, 403: RESP_403, 404: RESP_404},
)
@extend_schema(
    methods=['PUT'],
    tags=['Clientes-Vehículos'],
    summary='Modificar una asociación Cliente - Vehículo',
    request=ClienteVehiculoSerializer,
    responses={200: ClienteVehiculoSerializer, 400: RESP_400, 401: RESP_401, 403: RESP_403, 404: RESP_404},
)
@extend_schema(
    methods=['DELETE'],
    tags=['Clientes-Vehículos'],
    summary='Eliminar una asociación Cliente - Vehículo',
    responses={204: OpenApiResponse(description='Asociación eliminada.'), 401: RESP_401, 403: RESP_403, 404: RESP_404},
)
@api_view(['GET', 'PUT', 'DELETE'])
@permission_classes([IsAuthenticated])
def cliente_vehiculo_detalle(request, pk):
    try:
        asociacion = ClienteVehiculo.objects.select_related('cliente', 'vehiculo').get(pk=pk)
    except ClienteVehiculo.DoesNotExist:
        return no_encontrado('Asociación Cliente-Vehículo no encontrada.')

    if request.method == 'GET':
        if not (es_administrador(request.user) or request.user.has_perm('clientesVehiculosApp.view_clientevehiculo')):
            return sin_permiso('No tiene permisos para ver esta asociación.')
        return Response(ClienteVehiculoSerializer(asociacion).data)

    if request.method == 'PUT':
        if not (es_administrador(request.user) or request.user.has_perm('clientesVehiculosApp.change_clientevehiculo')):
            return sin_permiso('No tiene permisos para modificar esta asociación.')
        serializer = ClienteVehiculoSerializer(asociacion, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    # DELETE
    if not (es_administrador(request.user) or request.user.has_perm('clientesVehiculosApp.delete_clientevehiculo')):
        return sin_permiso('No tiene permisos para eliminar esta asociación.')
    asociacion.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)