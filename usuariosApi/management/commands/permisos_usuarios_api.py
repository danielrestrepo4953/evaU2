from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand
from django.db import transaction


ACCIONES_USUARIO = ('view', 'add', 'change', 'delete')
GRUPOS_SIN_ACCESO = ('Supervisor', 'Empleado')


class Command(BaseCommand):
    help = 'Asigna permisos de gestión de usuarios solo al grupo Administrador.'

    @transaction.atomic
    def handle(self, *args, **kwargs):
        User = get_user_model()
        model_name = User._meta.model_name
        app_label = User._meta.app_label
        permisos_usuario = list(Permission.objects.filter(
            content_type__app_label=app_label,
            content_type__model=model_name,
        ))

        administrador, _ = Group.objects.get_or_create(name='Administrador')
        permisos_admin = [
            Permission.objects.get(
                content_type__app_label=app_label,
                content_type__model=model_name,
                codename=f'{accion}_{model_name}',
            )
            for accion in ACCIONES_USUARIO
        ]
        administrador.permissions.remove(*permisos_usuario)
        administrador.permissions.add(*permisos_admin)

        for nombre_grupo in GRUPOS_SIN_ACCESO:
            Group.objects.get_or_create(name=nombre_grupo)

        for grupo in Group.objects.exclude(pk=administrador.pk):
            grupo.permissions.remove(*permisos_usuario)

        self.stdout.write(
            'Permisos de gestión de usuarios asignados solo a Administrador.'
        )
