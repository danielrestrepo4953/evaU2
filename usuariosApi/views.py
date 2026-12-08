from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiExample, OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from usuariosApi.permissions import UserManagementPermissions
from usuariosApi.serializers import (
    GrupoOutputSerializer,
    UsuarioCreateSerializer,
    UsuarioOutputSerializer,
    UsuarioUpdateSerializer,
)


User = get_user_model()


@extend_schema(
    tags=['Usuarios'],
    summary='Listar grupos de usuarios',
    description=(
        'Devuelve el ID y nombre de cada grupo para facilitar la asignación '
        'de perfiles. Requiere auth.view_user.'
    ),
    responses={
        200: GrupoOutputSerializer(many=True),
        401: OpenApiResponse(description='Autenticación JWT requerida.'),
        403: OpenApiResponse(description='Permiso auth.view_user requerido.'),
    },
    examples=[
        OpenApiExample(
            name='Grupos',
            value={'id': 1, 'name': 'Administrador'},
            response_only=True,
            status_codes=['200'],
        ),
    ],
)
@api_view(['GET'])
@permission_classes([IsAuthenticated, UserManagementPermissions])
def grupo_lista(request):
    grupos = Group.objects.order_by('name')
    return Response(GrupoOutputSerializer(grupos, many=True).data)


@extend_schema(
    methods=['GET'],
    tags=['Usuarios'],
    summary='Listar usuarios',
    description='Lista usuarios con campos públicos. Requiere auth.view_user.',
    responses={
        200: UsuarioOutputSerializer(many=True),
        401: OpenApiResponse(description='Autenticación JWT requerida.'),
        403: OpenApiResponse(description='Permiso auth.view_user requerido.'),
    },
    examples=[
        OpenApiExample(
            name='Usuarios',
            value={
                'id': 5,
                'username': 'mecanico',
                'email': 'mecanico@example.com',
                'is_active': True,
                'groups': ['Empleado'],
            },
            response_only=True,
            status_codes=['200'],
        ),
    ],
)
@extend_schema(
    methods=['POST'],
    tags=['Usuarios'],
    summary='Crear usuario',
    description=(
        'Crea una cuenta activa y asigna un grupo. La contraseña debe cumplir '
        'los validadores configurados en Django. Requiere auth.add_user.'
    ),
    request=UsuarioCreateSerializer,
    responses={
        201: UsuarioOutputSerializer,
        400: OpenApiResponse(description='Datos inválidos o contraseña no válida.'),
        401: OpenApiResponse(description='Autenticación JWT requerida.'),
        403: OpenApiResponse(description='Se requiere auth.add_user y perfil Administrador.'),
    },
    examples=[
        OpenApiExample(
            name='Nuevo usuario',
            value={
                'username': 'mecanico',
                'email': 'mecanico@example.com',
                'password': 'Use-Una-Clave-Segura-2026!',
                'is_active': True,
                'group_id': 3,
            },
            request_only=True,
        ),
        OpenApiExample(
            name='Usuario creado',
            value={
                'id': 5,
                'username': 'mecanico',
                'email': 'mecanico@example.com',
                'is_active': True,
                'groups': ['Empleado'],
            },
            response_only=True,
            status_codes=['201'],
        ),
    ],
)
@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated, UserManagementPermissions])
def usuario_lista(request):
    if request.method == 'GET':
        usuarios = User.objects.prefetch_related('groups').order_by(
            User.USERNAME_FIELD
        )
        return Response(UsuarioOutputSerializer(usuarios, many=True).data)

    serializer = UsuarioCreateSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    with transaction.atomic():
        usuario = serializer.save()
    return Response(
        UsuarioOutputSerializer(usuario).data,
        status=status.HTTP_201_CREATED,
    )


def _ensure_different_group(request, usuario):
    grupo_solicitante = request.user.groups.first()
    grupo_objetivo = usuario.groups.first()
    if usuario.pk == request.user.pk or grupo_solicitante == grupo_objetivo:
        raise PermissionDenied(
            'No puedes modificar o eliminar tu cuenta ni usuarios de tu mismo grupo.'
        )


@extend_schema(
    methods=['GET'],
    tags=['Usuarios'],
    summary='Consultar usuario',
    description='Obtiene un usuario por ID, sin incluir contraseña ni datos sensibles.',
    responses={
        200: UsuarioOutputSerializer,
        401: OpenApiResponse(description='Autenticación JWT requerida.'),
        403: OpenApiResponse(description='Permiso auth.view_user requerido.'),
        404: OpenApiResponse(description='Usuario no encontrado.'),
    },
)
@extend_schema(
    methods=['PUT'],
    tags=['Usuarios'],
    summary='Actualizar usuario',
    description=(
        'Actualiza parcialmente los campos enviados. Puede cambiar la contraseña '
        'y el grupo; la contraseña nunca se devuelve. No permite modificar la '
        'propia cuenta ni cuentas del mismo grupo.'
    ),
    request=UsuarioUpdateSerializer,
    responses={
        200: UsuarioOutputSerializer,
        400: OpenApiResponse(description='Datos inválidos.'),
        401: OpenApiResponse(description='Autenticación JWT requerida.'),
        403: OpenApiResponse(description='Permiso auth.change_user requerido o acción no permitida.'),
        404: OpenApiResponse(description='Usuario no encontrado.'),
    },
    examples=[
        OpenApiExample(
            name='Actualizar usuario',
            value={
                'email': 'mecanico.actualizado@example.com',
                'is_active': True,
            },
            request_only=True,
        ),
        OpenApiExample(
            name='Cambiar contraseña',
            value={'password': 'Use-Otra-Clave-Segura-2026!'},
            request_only=True,
        ),
    ],
)
@extend_schema(
    methods=['DELETE'],
    tags=['Usuarios'],
    summary='Eliminar usuario',
    description=(
        'Elimina permanentemente la cuenta. No permite eliminar la propia cuenta '
        'ni usuarios del mismo grupo.'
    ),
    responses={
        204: OpenApiResponse(description='Usuario eliminado.'),
        401: OpenApiResponse(description='Autenticación JWT requerida.'),
        403: OpenApiResponse(description='Permiso auth.delete_user requerido o acción no permitida.'),
        404: OpenApiResponse(description='Usuario no encontrado.'),
    },
)
@api_view(['GET', 'PUT', 'DELETE'])
@permission_classes([IsAuthenticated, UserManagementPermissions])
def usuario_detalle(request, pk):
    usuario = get_object_or_404(
        User.objects.prefetch_related('groups'),
        pk=pk,
    )

    if request.method == 'GET':
        return Response(UsuarioOutputSerializer(usuario).data)

    _ensure_different_group(request, usuario)

    if request.method == 'PUT':
        serializer = UsuarioUpdateSerializer(
            usuario,
            data=request.data,
        )
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            usuario = serializer.save()
        return Response(UsuarioOutputSerializer(usuario).data)

    with transaction.atomic():
        usuario.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)
