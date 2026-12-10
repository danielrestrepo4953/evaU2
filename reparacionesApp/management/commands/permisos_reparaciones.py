from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand
from django.db import transaction


MODELOS_REPARACIONES = ('reparacion', 'repuestoutilizado')
PERMISOS_POR_GRUPO = {
    'Administrador': ('view', 'add', 'change', 'delete'),
    'Supervisor': ('view', 'add', 'change'),
    'Empleado': ('view',),
}


class Command(BaseCommand):
    help = 'Sincroniza los permisos de reparaciones para cada perfil de acceso.'

    @transaction.atomic
    def handle(self, *args, **kwargs):
        permisos_administrados = list(Permission.objects.filter(
            content_type__app_label='reparacionesApp',
            content_type__model__in=MODELOS_REPARACIONES,
        ))

        for nombre_grupo, acciones in PERMISOS_POR_GRUPO.items():
            grupo, _ = Group.objects.get_or_create(name=nombre_grupo)
            permisos_grupo = [
                Permission.objects.get(
                    codename=f'{accion}_{modelo}',
                    content_type__app_label='reparacionesApp',
                )
                for modelo in MODELOS_REPARACIONES
                for accion in acciones
            ]

            grupo.permissions.remove(*permisos_administrados)
            grupo.permissions.add(*permisos_grupo)
            self.stdout.write(f'{nombre_grupo}: {", ".join(acciones)}')

        self.stdout.write('Permisos de reparaciones sincronizados exitosamente.')
