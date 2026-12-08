from io import BytesIO

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse
from openpyxl import load_workbook

from vehiculosApp.models import Detalle, Vehiculo


class VehiculosReportExportTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='vehiculos_pdf_user',
            password='Secure-User-Password-2026!',
        )
        self.user.user_permissions.add(
            Permission.objects.get(
                content_type__app_label='vehiculosApp',
                codename='view_vehiculo',
            )
        )
        self.vehiculo = Vehiculo.objects.create(
            marca='Alpine',
            modelo='A-110',
            anio=2020,
            patente='PDF123',
        )
        Detalle.objects.create(
            vehiculo=self.vehiculo,
            color='Azul',
            tipo_motor='V6',
            tipo_caja='Automática',
            kilometraje=25000,
            estado='Bueno',
            observaciones='Revisión completa. ' * 25,
        )

    def test_pdf_export_requires_vehicle_read_permission(self):
        urls = [
            reverse('exportar_vehiculos_pdf'),
            reverse('exportar_vehiculos_excel'),
        ]
        for url in urls:
            self.assertEqual(self.client.get(url).status_code, 302)

        unauthorized_user = get_user_model().objects.create_user(
            username='vehiculos_pdf_no_permission',
            password='Secure-User-Password-2026!',
        )
        self.client.force_login(unauthorized_user)
        for url in urls:
            self.assertEqual(self.client.get(url).status_code, 403)

    def test_pdf_export_returns_a_valid_download(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse('exportar_vehiculos_pdf'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertIn('attachment; filename="vehiculos.pdf"', response['Content-Disposition'])
        self.assertTrue(response.content.startswith(b'%PDF'))

    def test_vehicle_list_displays_pdf_export_link(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse('inicio-vehiculos'))

        self.assertContains(response, reverse('exportar_vehiculos_pdf'))
        self.assertContains(response, reverse('exportar_vehiculos_excel'))

    def test_excel_export_contains_the_same_vehicle_and_detail_data(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse('exportar_vehiculos_excel'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response['Content-Type'],
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        self.assertIn('attachment; filename="vehiculos.xlsx"', response['Content-Disposition'])
        workbook = load_workbook(BytesIO(response.content), read_only=True, data_only=True)
        worksheet = workbook['Reporte']
        self.assertEqual(worksheet['A5'].value, 'ID')
        self.assertEqual(worksheet['B6'].value, 'Alpine A-110 (2020)')
        self.assertIn('Color: Azul', worksheet['E6'].value)
        self.assertIn('Observaciones: Revisión completa.', worksheet['E6'].value)
