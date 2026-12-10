from io import BytesIO

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse
from openpyxl import load_workbook


class AuthenticationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='usuario_prueba',
            password='UnaClaveSegura123!',
        )

    def test_login_creates_authenticated_session(self):
        response = self.client.post(
            reverse('login'),
            {
                'username': 'usuario_prueba',
                'password': 'UnaClaveSegura123!',
            },
        )

        self.assertRedirects(response, reverse('menu-principal'))
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_invalid_credentials_do_not_create_session(self):
        response = self.client.post(
            reverse('login'),
            {
                'username': 'usuario_prueba',
                'password': 'clave_incorrecta',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_logout_clears_authenticated_session(self):
        self.client.force_login(self.user)

        response = self.client.post(reverse('logout'))

        self.assertRedirects(response, reverse('menu-principal'))
        self.assertFalse(response.wsgi_request.user.is_authenticated)


class UsuariosReportExportTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='usuarios_pdf_user',
            email='user@example.com',
            password='Secure-User-Password-2026!',
        )
        self.user.user_permissions.add(
            Permission.objects.get(
                content_type__app_label='auth',
                codename='view_user',
            )
        )

    def test_pdf_export_requires_user_read_permission(self):
        urls = [
            reverse('exportar_usuarios_pdf'),
            reverse('exportar_usuarios_excel'),
        ]
        for url in urls:
            self.assertEqual(self.client.get(url).status_code, 302)

        unauthorized_user = get_user_model().objects.create_user(
            username='usuarios_pdf_no_permission',
            password='Secure-User-Password-2026!',
        )
        self.client.force_login(unauthorized_user)
        for url in urls:
            self.assertEqual(self.client.get(url).status_code, 403)

    def test_pdf_export_returns_a_valid_download(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse('exportar_usuarios_pdf'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertIn('attachment; filename="usuarios.pdf"', response['Content-Disposition'])
        self.assertTrue(response.content.startswith(b'%PDF'))

    def test_user_list_displays_pdf_export_link(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse('inicio_usuarios'))

        self.assertContains(response, reverse('exportar_usuarios_pdf'))
        self.assertContains(response, reverse('exportar_usuarios_excel'))

    def test_excel_export_contains_safe_user_fields_only(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse('exportar_usuarios_excel'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response['Content-Type'],
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        self.assertIn('attachment; filename="usuarios.xlsx"', response['Content-Disposition'])
        worksheet = load_workbook(
            BytesIO(response.content),
            read_only=True,
            data_only=True,
        )['Reporte']
        self.assertEqual(worksheet['A5'].value, 'Nombre de usuario')
        self.assertEqual(worksheet['A6'].value, self.user.username)
        self.assertEqual(worksheet['B6'].value, self.user.email)
        exported_values = [
            value
            for row in worksheet.iter_rows(values_only=True)
            for value in row
            if value is not None
        ]
        self.assertNotIn(self.user.password, exported_values)
