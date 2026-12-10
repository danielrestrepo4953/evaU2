from io import BytesIO

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse
from openpyxl import load_workbook

from reparacionesApp.models import Reparacion, RepuestoUtilizado
from repuestosApp.models import repuestos
from vehiculosApp.models import Vehiculo


class ReparacionesReportExportTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='reparaciones_pdf_user',
            password='Secure-User-Password-2026!',
        )
        permissions = Permission.objects.filter(
            content_type__app_label='reparacionesApp',
            codename__in=('view_reparacion', 'view_repuestoutilizado'),
        )
        self.user.user_permissions.add(*permissions)
        self.vehiculo = Vehiculo.objects.create(
            marca='Volvo',
            modelo='XC40',
            anio=2022,
            patente='REP123',
        )
        self.reparacion = Reparacion.objects.create(
            vehiculo=self.vehiculo,
            detalle='Cambio de filtros y revisión general',
        )
        self.repuesto = repuestos.objects.create(
            codigo='FLT01',
            nombre='Filtro de aceite',
            precio=12000,
            stock=8,
            detalle='Filtro compatible',
            imagen='images/repuestos/filtro.png',
        )
        RepuestoUtilizado.objects.create(
            reparacion=self.reparacion,
            repuesto=self.repuesto,
            cantidad=2,
        )

    def test_pdf_export_requires_repair_and_parts_read_permissions(self):
        urls = [
            reverse('exportar_reparaciones_pdf'),
            reverse('exportar_reparaciones_excel'),
        ]
        for url in urls:
            self.assertEqual(self.client.get(url).status_code, 302)

        unauthorized_user = get_user_model().objects.create_user(
            username='reparaciones_pdf_no_permission',
            password='Secure-User-Password-2026!',
        )
        unauthorized_user.user_permissions.add(
            Permission.objects.get(
                content_type__app_label='reparacionesApp',
                codename='view_reparacion',
            )
        )
        self.client.force_login(unauthorized_user)
        for url in urls:
            self.assertEqual(self.client.get(url).status_code, 403)

    def test_pdf_export_returns_a_valid_download(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse('exportar_reparaciones_pdf'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertIn('attachment; filename="reparaciones.pdf"', response['Content-Disposition'])
        self.assertTrue(response.content.startswith(b'%PDF'))

    def test_repair_list_displays_pdf_export_link(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse('inicio_reparaciones'))

        self.assertContains(response, reverse('exportar_reparaciones_pdf'))
        self.assertContains(response, reverse('exportar_reparaciones_excel'))

    def test_excel_export_contains_repair_parts_and_quantities(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse('exportar_reparaciones_excel'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response['Content-Type'],
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        self.assertIn('attachment; filename="reparaciones.xlsx"', response['Content-Disposition'])
        worksheet = load_workbook(
            BytesIO(response.content),
            read_only=True,
            data_only=True,
        )['Reporte']
        self.assertEqual(worksheet['A5'].value, 'ID')
        self.assertIn('Cambio de filtros', worksheet['E6'].value)
        self.assertEqual(
            worksheet['F6'].value,
            'Filtro de aceite (FLT01) x 2',
        )
