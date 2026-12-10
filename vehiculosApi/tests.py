from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from asignacionesApp.models import Asignacion
from empleadosApp.models import Empleado
from reparacionesApp.models import Reparacion
from vehiculosApp.models import Detalle, Vehiculo


User = get_user_model()


class VehiculosApiPermissionTests(TestCase):
    def setUp(self):
        self.vehiculo = Vehiculo.objects.create(
            marca='Alpine',
            modelo='A-110-50',
            anio=2012,
            patente='PP44FF',
        )
        self.detalle = Detalle.objects.create(
            vehiculo=self.vehiculo,
            color='Azul',
            tipo_motor='V6',
            tipo_caja='Manual',
            fecha_ultimo_servicio='2026-09-27',
            kilometraje=21000,
            estado='Intermedio',
            observaciones='Mantención general',
        )

    def api_client_with_permissions(self, *codenames):
        user = User.objects.create_user(
            username=f'user_{User.objects.count()}',
            password='Secure-User-Password-2026!',
        )
        permissions = Permission.objects.filter(
            content_type__app_label='vehiculosApp',
            codename__in=codenames,
        )
        user.user_permissions.add(*permissions)
        client = APIClient()
        client.force_authenticate(user=user)
        return client

    def test_vehicle_states_requires_module_access_and_returns_allowed_choices(self):
        url = reverse('vehiculos_estados_api')

        self.assertEqual(APIClient().get(url).status_code, 401)

        authenticated_client = self.api_client_with_permissions()
        self.assertEqual(authenticated_client.get(url).status_code, 403)

        client = self.api_client_with_permissions('view_vehiculo')
        response = client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data,
            {
                'estados': [
                    {'valor': 'Bueno', 'descripcion': 'En buen estado'},
                    {
                        'valor': 'Intermedio',
                        'descripcion': 'Condiciones intermedias',
                    },
                    {
                        'valor': 'Malas',
                        'descripcion': 'En malas condiciónes',
                    },
                ],
            },
        )

    def test_list_with_details_requires_both_view_permissions(self):
        url = reverse('vehiculos_lista_api')
        client = self.api_client_with_permissions('view_vehiculo')

        self.assertEqual(client.get(url).status_code, 403)

        client = self.api_client_with_permissions(
            'view_vehiculo',
            'view_detalle',
        )
        response = client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data[0]['vehiculo']['id'], self.vehiculo.id)

    def test_vehicle_detail_requires_both_view_permissions(self):
        url = reverse('vehiculos_detalle_api', kwargs={'pk': self.vehiculo.pk})
        client = self.api_client_with_permissions('view_vehiculo')

        self.assertEqual(client.get(url).status_code, 403)

        client = self.api_client_with_permissions(
            'view_vehiculo',
            'view_detalle',
        )
        self.assertEqual(client.get(url).status_code, 200)

    def test_create_requires_both_add_permissions(self):
        client = self.api_client_with_permissions('add_vehiculo')
        payload = {
            'vehiculo': {
                'marca': 'Volvo',
                'modelo': 'XC40',
                'anio': 2020,
                'patente': 'VV20ZZ',
            },
            'detalle': {
                'color': 'Negro',
                'tipo_motor': 'Híbrido',
                'tipo_caja': 'Automática',
                'fecha_ultimo_servicio': '2026-10-01',
                'kilometraje': 12000,
                'estado': 'Bueno',
                'observaciones': '',
            },
        }

        self.assertEqual(
            client.post(reverse('vehiculos_lista_api'), payload, format='json').status_code,
            403,
        )

        client = self.api_client_with_permissions('add_vehiculo', 'add_detalle')
        response = client.post(
            reverse('vehiculos_lista_api'),
            payload,
            format='json',
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(Vehiculo.objects.filter(patente='VV20ZZ').exists())

    def test_update_requires_both_change_permissions(self):
        client = self.api_client_with_permissions('change_vehiculo')
        url = reverse('vehiculos_detalle_api', kwargs={'pk': self.vehiculo.pk})
        payload = {
            'vehiculo': {
                'marca': 'Alpine',
                'modelo': 'A-110-50',
                'anio': 2012,
                'patente': 'PP44FF',
            },
            'detalle': {
                'color': 'Rojo',
                'tipo_motor': 'V6',
                'tipo_caja': 'Manual',
                'fecha_ultimo_servicio': '2026-10-01',
                'kilometraje': 22000,
                'estado': 'Intermedio',
                'observaciones': 'Actualizado',
            },
        }

        self.assertEqual(
            client.put(url, payload, format='json').status_code,
            403,
        )

        client = self.api_client_with_permissions('change_vehiculo', 'change_detalle')
        response = client.put(url, payload, format='json')

        self.assertEqual(response.status_code, 200)
        self.detalle.refresh_from_db()
        self.assertEqual(self.detalle.color, 'Rojo')

    def test_delete_requires_both_delete_permissions(self):
        url = reverse('vehiculos_detalle_api', kwargs={'pk': self.vehiculo.pk})
        client = self.api_client_with_permissions('delete_vehiculo')

        self.assertEqual(client.delete(url).status_code, 403)
        self.assertTrue(Vehiculo.objects.filter(pk=self.vehiculo.pk).exists())

        client = self.api_client_with_permissions('delete_vehiculo', 'delete_detalle')
        response = client.delete(url)

        self.assertEqual(response.status_code, 204)
        self.assertFalse(Vehiculo.objects.filter(pk=self.vehiculo.pk).exists())

    def test_delete_reports_records_that_restrict_vehicle_deletion(self):
        empleado = Empleado.objects.create(
            rut='12345678-9',
            nombre='Ana',
            apellido='Pérez',
            cargo='Mecánica',
        )
        Asignacion.objects.create(
            empleado=empleado,
            vehiculo=self.vehiculo,
            motivo='Prueba de bloqueo',
        )
        Reparacion.objects.create(
            vehiculo=self.vehiculo,
            detalle='Prueba de bloqueo',
        )
        client = self.api_client_with_permissions(
            'delete_vehiculo',
            'delete_detalle',
        )
        url = reverse('vehiculos_detalle_api', kwargs={'pk': self.vehiculo.pk})

        response = client.delete(url)

        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.data,
            {
                'detail': (
                    'No se puede eliminar el vehículo porque existen '
                    'registros relacionados.'
                ),
                'referencias': ['Asignaciones', 'Reparaciones'],
            },
        )
        self.assertTrue(Vehiculo.objects.filter(pk=self.vehiculo.pk).exists())
