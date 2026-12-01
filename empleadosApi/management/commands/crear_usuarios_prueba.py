"""Crea dos usuarios de prueba para demostrar la API por perfil.

    python manage.py crear_usuarios_prueba

- admin_prueba    -> grupo Administrador (ve todos los campos)
- empleado_prueba -> grupo Empleado (solo campos públicos)

Las contraseñas se generan al azar y se guardan en usuarios_prueba.txt
(este archivo está en .gitignore y NO se sube a GitHub).
Si los usuarios ya existen, se les genera una contraseña nueva.
"""
import secrets
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand

from vehiculosApp.models import Vehiculo

USUARIOS = [
    ('admin_prueba', 'Administrador'),
    ('empleado_prueba', 'Empleado'),
]


class Command(BaseCommand):
    help = 'Crea usuarios de prueba (Administrador y Empleado) para probar la API.'

    def handle(self, *args, **kwargs):
        lineas = ['USUARIOS DE PRUEBA (no subir a GitHub)', '']

        for username, nombre_grupo in USUARIOS:
            grupo, _ = Group.objects.get_or_create(name=nombre_grupo)
            usuario, creado = User.objects.get_or_create(username=username)
            clave = secrets.token_urlsafe(12)
            usuario.set_password(clave)
            usuario.is_staff = False
            usuario.is_superuser = False
            usuario.save()
            usuario.groups.set([grupo])
            lineas.append(f'{username} | grupo {nombre_grupo} | clave: {clave}')
            self.stdout.write(f"{'Creado' if creado else 'Actualizado'}: {username} ({nombre_grupo})")

        lineas += ['', 'Vehículos disponibles (id - descripción):']
        for v in Vehiculo.objects.all()[:10]:
            lineas.append(f'{v.id} - {v} - {v.patente}')

        archivo = Path(settings.BASE_DIR) / 'usuarios_prueba.txt'
        archivo.write_text('\n'.join(lineas) + '\n', encoding='utf-8')
        self.stdout.write(self.style.SUCCESS(f'Listo. Claves guardadas en {archivo.name}'))
