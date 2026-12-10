from io import BytesIO
import tempfile

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from PIL import Image
from rest_framework.test import APITestCase

from clientesApp.models import Cliente
from compraRepuestosApp.models import CompraRepuesto, DetalleCompra
from repuestosApp.models import repuestos


class RepuestosApiTests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.admin = User.objects.create_user('admin_api', password='clave-segura')
        self.admin.groups.add(Group.objects.get_or_create(name='Administrador')[0])
        self.usuario = User.objects.create_user('usuario_api', password='clave-segura')
        self.repuesto = repuestos.objects.create(
            codigo='REP-001',
            nombre='Bujía',
            precio=5000,
            stock=12,
            detalle='Bujía de encendido',
        )
        self.lista_url = reverse('repuestos_lista')
        self.api_url = reverse('api_repuestos')
        self.detalle_url = reverse('api_repuesto_detalle', args=[self.repuesto.pk])

    def test_usuario_recibe_id_y_solo_campos_publicos(self):
        self.client.force_authenticate(user=self.usuario)

        respuesta = self.client.get(self.lista_url)

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data[0]['id'], self.repuesto.pk)
        self.assertEqual(
            set(respuesta.data[0]),
            {'id', 'codigo', 'nombre', 'precio', 'stock'},
        )

    def test_ruta_de_catalogo_conserva_formato_json_envuelto(self):
        self.client.force_authenticate(user=self.usuario)

        respuesta = self.client.get(self.api_url)

        self.assertEqual(respuesta.status_code, 200)
        self.assertIn('repuestos', respuesta.data)
        self.assertEqual(respuesta.data['repuestos'][0]['id'], self.repuesto.pk)

    def test_administrador_recibe_campos_completos_incluyendo_fecha_creacion(self):
        self.client.force_authenticate(user=self.admin)

        respuesta = self.client.get(self.detalle_url)

        self.assertEqual(respuesta.status_code, 200)
        self.assertIn('id', respuesta.data)
        self.assertIn('imagen', respuesta.data)
        self.assertIn('creado', respuesta.data)
        self.assertIn('detalle', respuesta.data)

    def test_superusuario_recibe_perfil_administrador(self):
        superusuario = get_user_model().objects.create_superuser(
            username='superusuario_api',
            email='superusuario@example.test',
            password='clave-segura',
        )
        self.client.force_authenticate(user=superusuario)

        respuesta = self.client.get(self.detalle_url)

        self.assertEqual(respuesta.status_code, 200)
        self.assertIn('detalle', respuesta.data)

    def test_usuario_sin_rol_administrador_no_puede_crear(self):
        self.client.force_authenticate(user=self.usuario)

        respuesta = self.client.post(self.api_url, {})

        self.assertEqual(respuesta.status_code, 403)
        self.assertFalse(repuestos.objects.filter(codigo='REP-002').exists())

    def test_administrador_puede_crear_repuesto(self):
        image_buffer = BytesIO()
        Image.new('RGB', (1, 1)).save(image_buffer, format='PNG')
        imagen = SimpleUploadedFile(
            'repuesto.png',
            image_buffer.getvalue(),
            content_type='image/png',
        )
        datos = {
            'codigo': 'REP-002',
            'nombre': 'Filtro',
            'detalle': 'Filtro de aceite',
            'precio': 7000,
            'stock': 5,
            'imagen': imagen,
        }

        with tempfile.TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                self.client.force_authenticate(user=self.admin)
                respuesta = self.client.post(self.api_url, datos, format='multipart')

        self.assertEqual(respuesta.status_code, 201)
        self.assertEqual(respuesta.data['codigo'], 'REP-002')
        self.assertIn('id', respuesta.data)
        self.assertTrue(repuestos.objects.filter(codigo='REP-002').exists())

    def test_administrador_puede_actualizar_y_eliminar(self):
        self.client.force_authenticate(user=self.admin)

        respuesta = self.client.put(
            self.detalle_url,
            {'nombre': 'Bujía actualizada'},
            format='json',
        )

        self.assertEqual(respuesta.status_code, 200)
        self.repuesto.refresh_from_db()
        self.assertEqual(self.repuesto.nombre, 'Bujía actualizada')

        respuesta = self.client.delete(self.detalle_url)

        self.assertEqual(respuesta.status_code, 204)
        self.assertFalse(repuestos.objects.filter(pk=self.repuesto.pk).exists())

    def test_stock_negativo_se_rechaza(self):
        self.client.force_authenticate(user=self.admin)

        respuesta = self.client.put(
            self.detalle_url,
            {'stock': -1},
            format='json',
        )

        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('stock', respuesta.data)

    def test_no_elimina_repuesto_usado_en_compra(self):
        cliente = Cliente.objects.create(nombre='Cliente API')
        compra = CompraRepuesto.objects.create(cliente=cliente, proveedor='Proveedor API')
        DetalleCompra.objects.create(
            compra=compra,
            repuesto=self.repuesto,
            cantidad=1,
            precio_unitario=5000,
        )
        self.client.force_authenticate(user=self.admin)

        respuesta = self.client.delete(self.detalle_url)

        self.assertEqual(respuesta.status_code, 409)
        self.assertTrue(repuestos.objects.filter(pk=self.repuesto.pk).exists())
