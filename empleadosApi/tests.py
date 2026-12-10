from django.contrib.auth.models import Group, User
from rest_framework import status
from rest_framework.test import APITestCase

from empleadosApp.models import DetalleEmpleado, Empleado


class EmpleadosApiTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user('admin_api', password='clave-segura-123')
        self.admin.groups.add(Group.objects.create(name='Administrador'))
        self.empleado_user = User.objects.create_user('empleado_api', password='clave-segura-123')
        self.empleado_user.groups.add(Group.objects.create(name='Empleado'))

        # Empleado antiguo guardado sin puntos
        self.luis = Empleado.objects.create(rut='12345678-9', nombre='Luis', apellido='Diaz', cargo='Mecánico')
        DetalleEmpleado.objects.create(
            empleado=self.luis, direccion='Calle Uno 123', telefono='+56912345678', correo='luis@correo.cl',
        )

    def datos_empleado(self, rut):
        return {'rut': rut, 'nombre': 'Ana', 'apellido': 'Soto', 'cargo': 'Recepcionista'}

    def test_rut_con_puntos_no_duplica_rut_guardado_sin_puntos(self):
        self.client.force_authenticate(self.admin)
        respuesta = self.client.post('/api/empleados_lista/', self.datos_empleado('12.345.678-9'), format='json')
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('rut', respuesta.data)
        self.assertEqual(Empleado.objects.count(), 1)

    def test_rut_identico_muestra_el_mismo_mensaje(self):
        self.client.force_authenticate(self.admin)
        respuesta = self.client.post('/api/empleados_lista/', self.datos_empleado('12345678-9'), format='json')
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(respuesta.data['rut'], ['Ya existe un empleado registrado con este RUT.'])

    def test_rut_sin_puntos_no_duplica_rut_guardado_con_puntos(self):
        Empleado.objects.create(rut='11.111.111-K', nombre='Pedro', apellido='Rojas', cargo='Jefe')
        self.client.force_authenticate(self.admin)
        respuesta = self.client.post('/api/empleados_lista/', self.datos_empleado('11111111-k'), format='json')
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Empleado.objects.count(), 2)

    def test_rut_se_guarda_normalizado(self):
        self.client.force_authenticate(self.admin)
        respuesta = self.client.post('/api/empleados_lista/', self.datos_empleado('98765432k'), format='json')
        self.assertEqual(respuesta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(respuesta.data['rut'], '98.765.432-K')

    def test_editar_mismo_empleado_con_su_rut_no_es_duplicado(self):
        self.client.force_authenticate(self.admin)
        respuesta = self.client.put(
            f'/api/empleados_detalle/{self.luis.pk}/', {'rut': '12.345.678-9'}, format='json',
        )
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)

    def test_administrador_recibe_todos_los_campos(self):
        self.client.force_authenticate(self.admin)
        respuesta = self.client.get(f'/api/empleados_detalle/{self.luis.pk}/')
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertEqual(set(respuesta.data), {'id', 'rut', 'nombre', 'apellido', 'cargo', 'detalle'})
        self.assertEqual(
            set(respuesta.data['detalle']),
            {'id', 'foto', 'direccion', 'fecha_contratacion', 'telefono', 'correo', 'creado'},
        )

    def test_perfil_usuario_solo_ve_campos_publicos(self):
        self.client.force_authenticate(self.empleado_user)
        respuesta = self.client.get('/api/empleados_lista/')
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertEqual(set(respuesta.data[0]), {'id', 'nombre', 'apellido', 'cargo'})

    def test_sin_token_responde_401(self):
        respuesta = self.client.get('/api/empleados_lista/')
        self.assertEqual(respuesta.status_code, status.HTTP_401_UNAUTHORIZED)
