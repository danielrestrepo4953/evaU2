from django.db.models import ProtectedError, RestrictedError
from drf_spectacular.utils import (
    OpenApiExample,
    OpenApiParameter,
    OpenApiResponse,
    PolymorphicProxySerializer,
    extend_schema,
)
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from asignacionesApp.models import Asignacion
from empleadosApi.serializer import (
    AsignacionSerializer,
    EmpleadoAdminSerializer,
    EmpleadoPublicSerializer,
)
from empleadosApp.models import Empleado


# ---------------------------------------------------------------------------
# Helpers de permisos
# ---------------------------------------------------------------------------

def es_administrador(user):
    return user.is_superuser or user.groups.filter(name='Administrador').exists()


def obtener_serializer_empleado(user):
    """Serializers diferenciados: el Administrador ve todo, el resto solo lo público."""
    if es_administrador(user):
        return EmpleadoAdminSerializer
    return EmpleadoPublicSerializer


def sin_permiso(mensaje):
    return Response({'detalle': mensaje}, status=status.HTTP_403_FORBIDDEN)


def no_encontrado(mensaje):
    return Response({'detalle': mensaje}, status=status.HTTP_404_NOT_FOUND)


# Respuestas comunes para la documentación de Swagger
RESP_401 = OpenApiResponse(description='Token ausente, inválido o expirado.')
RESP_403 = OpenApiResponse(description='El usuario no tiene permisos para esta operación.')
RESP_404 = OpenApiResponse(description='Registro no encontrado.')
RESP_400 = OpenApiResponse(description='Datos inválidos. Se indica el error por campo.')


def empleado_segun_perfil(many=False):
    """En Swagger la consulta de empleados muestra las dos respuestas posibles (oneOf):
    la del Administrador (todos los campos) y la del perfil Usuario (solo campos públicos)."""
    return PolymorphicProxySerializer(
        component_name='EmpleadoSegunPerfil',
        serializers=[EmpleadoAdminSerializer, EmpleadoPublicSerializer],
        resource_type_field_name=None,
        many=many,
    )


DESC_PERFIL = 'Administrador: todos los campos. Supervisor/Empleado: solo id, nombre, apellido y cargo.'

EJEMPLO_EMPLEADO = OpenApiExample(
    'Crear empleado',
    request_only=True,
    value={
        'rut': '12.345.678-9',
        'nombre': 'Camila',
        'apellido': 'Rojas',
        'cargo': 'Mecánico',
        'detalle': {
            'direccion': 'Av. del Mar 1234, La Serena',
            'fecha_contratacion': '2025-03-01',
            'telefono': '+56 9 1234 5678',
            'correo': 'camila.rojas@correo.cl',
        },
    },
)
EJEMPLO_EMPLEADO_PUBLICO = OpenApiExample(
    'Respuesta perfil Usuario',
    response_only=True,
    value={'id': 1, 'nombre': 'Camila', 'apellido': 'Rojas', 'cargo': 'Mecánico'},
)
EJEMPLO_ASIGNACION = OpenApiExample(
    'Asignar vehículo',
    request_only=True,
    value={
        'empleado': 1,
        'vehiculo': 3,
        'fecha_inicio': '2026-11-27',
        'motivo': 'Prueba de ruta después de la reparación',
        'estado': 'Activa',
    },
)
EJEMPLO_FINALIZAR = OpenApiExample(
    'Finalizar asignación',
    request_only=True,
    value={'estado': 'Finalizada', 'fecha_fin': '2026-11-30'},
)


# ---------------------------------------------------------------------------
# EMPLEADOS
# ---------------------------------------------------------------------------

@extend_schema(
    methods=['GET'],
    tags=['Empleados'],
    summary='Listar empleados',
    description=DESC_PERFIL,
    parameters=[OpenApiParameter('q', str, description='Buscar por nombre, apellido o cargo.')],
    responses={200: OpenApiResponse(response=empleado_segun_perfil(many=True), description=DESC_PERFIL), 401: RESP_401},
    examples=[EJEMPLO_EMPLEADO_PUBLICO],
)
@extend_schema(
    methods=['POST'],
    tags=['Empleados'],
    summary='Registrar empleado (solo Administrador)',
    request=EmpleadoAdminSerializer,
    responses={201: EmpleadoAdminSerializer, 400: RESP_400, 401: RESP_401, 403: RESP_403},
    examples=[EJEMPLO_EMPLEADO],
)
@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def empleado_lista(request):
    if request.method == 'GET':
        empleados = Empleado.objects.select_related('detalle').all()
        busqueda = request.query_params.get('q', '').strip()
        if busqueda:
            empleados = (
                empleados.filter(nombre__icontains=busqueda)
                | empleados.filter(apellido__icontains=busqueda)
                | empleados.filter(cargo__icontains=busqueda)
            )
        serializer_clase = obtener_serializer_empleado(request.user)
        return Response(serializer_clase(empleados, many=True).data)

    # POST
    if not es_administrador(request.user):
        return sin_permiso('No tiene permisos para registrar empleados.')
    serializer = EmpleadoAdminSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(
    methods=['GET'],
    tags=['Empleados'],
    summary='Consultar un empleado',
    description=DESC_PERFIL,
    responses={200: OpenApiResponse(response=empleado_segun_perfil(), description=DESC_PERFIL), 401: RESP_401, 404: RESP_404},
)
@extend_schema(
    methods=['PUT'],
    tags=['Empleados'],
    summary='Modificar empleado (solo Administrador)',
    description='Se pueden enviar solo los campos a modificar.',
    request=EmpleadoAdminSerializer,
    responses={200: EmpleadoAdminSerializer, 400: RESP_400, 401: RESP_401, 403: RESP_403, 404: RESP_404},
    examples=[EJEMPLO_EMPLEADO],
)
@extend_schema(
    methods=['DELETE'],
    tags=['Empleados'],
    summary='Eliminar empleado (solo Administrador)',
    responses={
        204: OpenApiResponse(description='Empleado eliminado.'),
        401: RESP_401, 403: RESP_403, 404: RESP_404,
        409: OpenApiResponse(description='El empleado tiene asignaciones y no se puede eliminar.'),
    },
)
@api_view(['GET', 'PUT', 'DELETE'])
@permission_classes([IsAuthenticated])
def empleado_detalle(request, pk):
    try:
        empleado = Empleado.objects.select_related('detalle').get(pk=pk)
    except Empleado.DoesNotExist:
        return no_encontrado('Empleado no encontrado.')

    if request.method == 'GET':
        serializer_clase = obtener_serializer_empleado(request.user)
        return Response(serializer_clase(empleado).data)

    if not es_administrador(request.user):
        return sin_permiso('No tiene permisos para modificar o eliminar empleados.')

    if request.method == 'PUT':
        serializer = EmpleadoAdminSerializer(empleado, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    # DELETE
    try:
        empleado.delete()
    except (RestrictedError, ProtectedError):
        return Response(
            {'detalle': 'No se puede eliminar el empleado porque tiene asignaciones de vehículos registradas.'},
            status=status.HTTP_409_CONFLICT,
        )
    return Response(status=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------------------
# ASIGNACIONES (usa los mismos permisos que la app web:
#   Administrador: ver, crear, editar, eliminar
#   Supervisor:    ver, crear, editar
#   Empleado:      ver)
# ---------------------------------------------------------------------------

@extend_schema(
    methods=['GET'],
    tags=['Asignaciones'],
    summary='Listar asignaciones de vehículos',
    parameters=[
        OpenApiParameter('estado', str, enum=['Activa', 'Finalizada'], description='Filtrar por estado.'),
        OpenApiParameter('empleado', int, description='Filtrar por id de empleado.'),
    ],
    responses={200: AsignacionSerializer(many=True), 401: RESP_401, 403: RESP_403},
)
@extend_schema(
    methods=['POST'],
    tags=['Asignaciones'],
    summary='Registrar asignación (Administrador / Supervisor)',
    description='Un vehículo no puede tener dos asignaciones activas al mismo tiempo.',
    request=AsignacionSerializer,
    responses={201: AsignacionSerializer, 400: RESP_400, 401: RESP_401, 403: RESP_403},
    examples=[EJEMPLO_ASIGNACION],
)
@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def asignacion_lista(request):
    if request.method == 'GET':
        if not request.user.has_perm('asignacionesApp.view_asignacion'):
            return sin_permiso('No tiene permisos para ver asignaciones.')
        asignaciones = Asignacion.objects.select_related('empleado', 'vehiculo')
        estado = request.query_params.get('estado')
        if estado in (Asignacion.ACTIVA, Asignacion.FINALIZADA):
            asignaciones = asignaciones.filter(estado=estado)
        empleado_id = request.query_params.get('empleado')
        if empleado_id and empleado_id.isdigit():
            asignaciones = asignaciones.filter(empleado_id=empleado_id)
        return Response(AsignacionSerializer(asignaciones, many=True).data)

    # POST
    if not request.user.has_perm('asignacionesApp.add_asignacion'):
        return sin_permiso('No tiene permisos para registrar asignaciones.')
    serializer = AsignacionSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(
    methods=['GET'],
    tags=['Asignaciones'],
    summary='Consultar una asignación',
    responses={200: AsignacionSerializer, 401: RESP_401, 403: RESP_403, 404: RESP_404},
)
@extend_schema(
    methods=['PUT'],
    tags=['Asignaciones'],
    summary='Modificar asignación (Administrador / Supervisor)',
    description='Se pueden enviar solo los campos a modificar, por ejemplo para finalizarla.',
    request=AsignacionSerializer,
    responses={200: AsignacionSerializer, 400: RESP_400, 401: RESP_401, 403: RESP_403, 404: RESP_404},
    examples=[EJEMPLO_FINALIZAR, EJEMPLO_ASIGNACION],
)
@extend_schema(
    methods=['DELETE'],
    tags=['Asignaciones'],
    summary='Eliminar asignación (solo Administrador)',
    responses={204: OpenApiResponse(description='Asignación eliminada.'), 401: RESP_401, 403: RESP_403, 404: RESP_404},
)
@api_view(['GET', 'PUT', 'DELETE'])
@permission_classes([IsAuthenticated])
def asignacion_detalle(request, pk):
    try:
        asignacion = Asignacion.objects.select_related('empleado', 'vehiculo').get(pk=pk)
    except Asignacion.DoesNotExist:
        return no_encontrado('Asignación no encontrada.')

    if request.method == 'GET':
        if not request.user.has_perm('asignacionesApp.view_asignacion'):
            return sin_permiso('No tiene permisos para ver asignaciones.')
        return Response(AsignacionSerializer(asignacion).data)

    if request.method == 'PUT':
        if not request.user.has_perm('asignacionesApp.change_asignacion'):
            return sin_permiso('No tiene permisos para modificar asignaciones.')
        serializer = AsignacionSerializer(asignacion, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    # DELETE
    if not request.user.has_perm('asignacionesApp.delete_asignacion'):
        return sin_permiso('No tiene permisos para eliminar asignaciones.')
    asignacion.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)
