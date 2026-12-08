from io import StringIO

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from repuestosApp.models import repuestos
from reparacionesApp.models import Reparacion, RepuestoUtilizado
from vehiculosApp.models import Vehiculo


class ReparacionRegistroApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        usuario_admin = get_user_model().objects.create_superuser(
            username='test_admin',
            password='test-password',
        )
        self.client.force_authenticate(user=usuario_admin)
        self.vehiculo = Vehiculo.objects.create(
            marca='Alpine',
            modelo='A-110-50',
            anio=2012,
            patente='PP44FF',
        )
        self.repuesto = repuestos.objects.create(
            codigo='FRE-003',
            nombre='Pastillas de freno',
            precio=100,
            stock=10,
            detalle='Pastillas delanteras',
            imagen='pastillas.png',
        )

    def test_post_creates_repair_and_used_parts(self):
        response = self.client.post(
            reverse('api_reparaciones'),
            {
                'reparacion': {
                    'vehiculo_id': self.vehiculo.id,
                    'detalle': 'Cambio de pastillas de freno',
                },
                'repuestos_utilizados': [
                    {'repuesto_id': self.repuesto.id, 'cantidad': 2},
                ],
            },
            format='json',
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.data['reparacion']['vehiculo_id'],
            self.vehiculo.id,
        )
        self.assertEqual(
            response.data['repuestos_utilizados'][0]['id'],
            self.repuesto.id,
        )
        self.assertEqual(
            response.data['repuestos_utilizados'][0]['cantidad'],
            2,
        )
        self.assertTrue(
            RepuestoUtilizado.objects.filter(
                reparacion__vehiculo=self.vehiculo,
                repuesto=self.repuesto,
                cantidad=2,
            ).exists()
        )

    def test_get_includes_quantity_for_each_used_part(self):
        reparacion = Reparacion.objects.create(
            vehiculo=self.vehiculo,
            detalle='Cambio de pastillas de freno',
        )
        RepuestoUtilizado.objects.create(
            reparacion=reparacion,
            repuesto=self.repuesto,
            cantidad=4,
        )

        response = self.client.get(reverse('api_reparaciones'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data[0]['reparaciones'][0]['repuestos_utilizados'][0]['cantidad'],
            4,
        )

    def test_detail_get_returns_repair_and_used_parts(self):
        reparacion = Reparacion.objects.create(
            vehiculo=self.vehiculo,
            detalle='Cambio de pastillas de freno',
        )
        RepuestoUtilizado.objects.create(
            reparacion=reparacion,
            repuesto=self.repuesto,
            cantidad=2,
        )

        response = self.client.get(
            reverse(
                'api_reparacion_detalle',
                kwargs={
                    'vehiculo_id': self.vehiculo.id,
                    'reparacion_id': reparacion.id,
                },
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['reparacion']['id'], reparacion.id)
        self.assertEqual(response.data['repuestos_utilizados'][0]['cantidad'], 2)

    def test_detail_put_updates_only_submitted_fields(self):
        reparacion = Reparacion.objects.create(
            vehiculo=self.vehiculo,
            detalle='Detalle original',
        )
        RepuestoUtilizado.objects.create(
            reparacion=reparacion,
            repuesto=self.repuesto,
            cantidad=2,
        )

        response = self.client.put(
            reverse(
                'api_reparacion_detalle',
                kwargs={
                    'vehiculo_id': self.vehiculo.id,
                    'reparacion_id': reparacion.id,
                },
            ),
            {'reparacion': {'detalle': 'Detalle actualizado'}},
            format='json',
        )

        reparacion.refresh_from_db()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(reparacion.detalle, 'Detalle actualizado')
        self.assertEqual(response.data['repuestos_utilizados'][0]['cantidad'], 2)

    def test_detail_put_replaces_used_parts_when_list_is_provided(self):
        reparacion = Reparacion.objects.create(
            vehiculo=self.vehiculo,
            detalle='Detalle original',
        )
        RepuestoUtilizado.objects.create(
            reparacion=reparacion,
            repuesto=self.repuesto,
            cantidad=2,
        )

        otro_repuesto = repuestos.objects.create(
            codigo='FRE-004',
            nombre='Disco de freno',
            precio=200,
            stock=5,
            detalle='Disco delantero',
            imagen='disco.png',
        )
        url = reverse(
            'api_reparacion_detalle',
            kwargs={
                'vehiculo_id': self.vehiculo.id,
                'reparacion_id': reparacion.id,
            },
        )
        response = self.client.put(
            url,
            {
                'repuestos_utilizados': [
                    {'repuesto_id': otro_repuesto.id, 'cantidad': 1},
                ],
            },
            format='json',
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data['repuestos_utilizados']), 1)
        self.assertEqual(
            response.data['repuestos_utilizados'][0]['id'],
            otro_repuesto.id,
        )

        response = self.client.put(
            url,
            {'repuestos_utilizados': []},
            format='json',
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['repuestos_utilizados'], [])

    def test_detail_returns_404_for_repair_not_owned_by_vehicle(self):
        otro_vehiculo = Vehiculo.objects.create(
            marca='Volvo',
            modelo='XC40',
            anio=2020,
            patente='VV20ZZ',
        )
        reparacion = Reparacion.objects.create(
            vehiculo=otro_vehiculo,
            detalle='Otra reparación',
        )

        response = self.client.get(
            reverse(
                'api_reparacion_detalle',
                kwargs={
                    'vehiculo_id': self.vehiculo.id,
                    'reparacion_id': reparacion.id,
                },
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_detail_delete_removes_repair_and_used_parts(self):
        reparacion = Reparacion.objects.create(
            vehiculo=self.vehiculo,
            detalle='Cambio de pastillas de freno',
        )
        RepuestoUtilizado.objects.create(
            reparacion=reparacion,
            repuesto=self.repuesto,
            cantidad=2,
        )

        response = self.client.delete(
            reverse(
                'api_reparacion_detalle',
                kwargs={
                    'vehiculo_id': self.vehiculo.id,
                    'reparacion_id': reparacion.id,
                },
            )
        )

        self.assertEqual(response.status_code, 204)
        self.assertFalse(Reparacion.objects.filter(id=reparacion.id).exists())
        self.assertFalse(
            RepuestoUtilizado.objects.filter(reparacion_id=reparacion.id).exists()
        )

    def test_post_rejects_duplicate_parts_without_creating_repair(self):
        response = self.client.post(
            reverse('api_reparaciones'),
            {
                'reparacion': {
                    'vehiculo_id': self.vehiculo.id,
                    'detalle': 'Cambio de pastillas de freno',
                },
                'repuestos_utilizados': [
                    {'repuesto_id': self.repuesto.id, 'cantidad': 1},
                    {'repuesto_id': self.repuesto.id, 'cantidad': 2},
                ],
            },
            format='json',
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Reparacion.objects.count(), 0)

    def crear_usuario_de_perfil(self, nombre_grupo):
        call_command('permisos_reparaciones', stdout=StringIO())
        usuario = get_user_model().objects.create_user(
            username=f'test_{nombre_grupo.lower()}',
            password='test-password',
        )
        usuario.groups.add(Group.objects.get(name=nombre_grupo))
        self.client.force_authenticate(user=usuario)
        return usuario

    def test_repair_api_requires_authentication(self):
        self.client.force_authenticate(user=None)
        response = self.client.get(reverse('api_reparaciones'))

        self.assertEqual(response.status_code, 401)

    def test_employee_can_read_but_cannot_create_update_or_delete(self):
        reparacion = Reparacion.objects.create(
            vehiculo=self.vehiculo,
            detalle='Cambio de pastillas de freno',
        )
        RepuestoUtilizado.objects.create(
            reparacion=reparacion,
            repuesto=self.repuesto,
            cantidad=1,
        )
        self.crear_usuario_de_perfil('Empleado')
        detalle_url = reverse(
            'api_reparacion_detalle',
            kwargs={
                'vehiculo_id': self.vehiculo.id,
                'reparacion_id': reparacion.id,
            },
        )

        self.assertEqual(
            self.client.get(reverse('api_reparaciones')).status_code,
            200,
        )
        self.assertEqual(self.client.get(detalle_url).status_code, 200)
        self.assertEqual(
            self.client.post(
                reverse('api_reparaciones'),
                {
                    'reparacion': {
                        'vehiculo_id': self.vehiculo.id,
                        'detalle': 'Otra reparación',
                    },
                },
                format='json',
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.put(
                detalle_url,
                {'reparacion': {'detalle': 'Detalle editado'}},
                format='json',
            ).status_code,
            403,
        )
        self.assertEqual(self.client.delete(detalle_url).status_code, 403)

    def test_supervisor_can_create_and_update_but_cannot_delete(self):
        self.crear_usuario_de_perfil('Supervisor')
        response = self.client.post(
            reverse('api_reparaciones'),
            {
                'reparacion': {
                    'vehiculo_id': self.vehiculo.id,
                    'detalle': 'Cambio de pastillas de freno',
                },
                'repuestos_utilizados': [
                    {'repuesto_id': self.repuesto.id, 'cantidad': 1},
                ],
            },
            format='json',
        )

        self.assertEqual(response.status_code, 201)
        reparacion_id = response.data['reparacion']['id']
        detalle_url = reverse(
            'api_reparacion_detalle',
            kwargs={
                'vehiculo_id': self.vehiculo.id,
                'reparacion_id': reparacion_id,
            },
        )
        self.assertEqual(
            self.client.put(
                detalle_url,
                {'reparacion': {'detalle': 'Detalle actualizado'}},
                format='json',
            ).status_code,
            200,
        )
        self.assertEqual(self.client.delete(detalle_url).status_code, 403)

    def test_administrator_can_delete_repairs(self):
        reparacion = Reparacion.objects.create(
            vehiculo=self.vehiculo,
            detalle='Cambio de pastillas de freno',
        )
        self.crear_usuario_de_perfil('Administrador')
        detalle_url = reverse(
            'api_reparacion_detalle',
            kwargs={
                'vehiculo_id': self.vehiculo.id,
                'reparacion_id': reparacion.id,
            },
        )

        self.assertEqual(self.client.delete(detalle_url).status_code, 204)
