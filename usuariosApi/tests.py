from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken


User = get_user_model()


class UsuariosApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('permisos_usuarios_api')
        cls.grupo_admin = Group.objects.get(name='Administrador')
        cls.grupo_empleado, _ = Group.objects.get_or_create(name='Empleado')
        cls.admin = User.objects.create_user(
            username='admin_api',
            password='Test-Admin-Password-2026!',
            email='admin@example.com',
        )
        cls.admin.groups.add(cls.grupo_admin)
        cls.usuario = User.objects.create_user(
            username='empleado_api',
            password='Test-Employee-Password-2026!',
            email='empleado@example.com',
        )
        cls.usuario.groups.add(cls.grupo_empleado)

    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(user=self.admin)

    def detail_url(self, user_id=None):
        return reverse(
            'usuarios_api_detalle',
            kwargs={'pk': user_id or self.usuario.pk},
        )

    def test_list_and_detail_return_only_public_user_fields(self):
        list_response = self.client.get(reverse('usuarios_api_lista'))
        detail_response = self.client.get(self.detail_url())

        self.assertEqual(list_response.status_code, 200)
        self.assertEqual(detail_response.status_code, 200)
        self.assertEqual(
            set(detail_response.data),
            {'id', 'username', 'email', 'is_active', 'groups'},
        )
        self.assertEqual(detail_response.data['groups'], ['Empleado'])
        self.assertNotIn('password', detail_response.data)
        self.assertNotIn('is_superuser', detail_response.data)
        self.assertNotIn('user_permissions', detail_response.data)

    def test_group_list_returns_ids_and_names_only(self):
        response = self.client.get(reverse('usuarios_api_grupos'))

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            {'id': self.grupo_admin.pk, 'name': 'Administrador'},
            response.data,
        )
        self.assertTrue(
            all(set(grupo) == {'id', 'name'} for grupo in response.data)
        )

    def test_create_hashes_password_and_returns_no_secret_fields(self):
        response = self.client.post(
            reverse('usuarios_api_lista'),
            {
                'username': 'nuevo_usuario',
                'email': 'nuevo@example.com',
                'password': 'Una-Clave-Muy-Segura-2026!',
                'group_id': self.grupo_empleado.pk,
            },
            format='json',
        )

        self.assertEqual(response.status_code, 201)
        usuario = User.objects.get(username='nuevo_usuario')
        self.assertTrue(usuario.check_password('Una-Clave-Muy-Segura-2026!'))
        self.assertNotIn('password', response.data)
        self.assertNotIn('is_superuser', response.data)
        self.assertEqual(response.data['groups'], ['Empleado'])

    def test_create_rejects_invalid_password(self):
        response = self.client.post(
            reverse('usuarios_api_lista'),
            {
                'username': 'clave_debil',
                'password': '123',
                'group_id': self.grupo_empleado.pk,
            },
            format='json',
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(User.objects.filter(username='clave_debil').exists())

    def test_update_is_partial_and_can_change_password(self):
        response = self.client.put(
            self.detail_url(),
            {
                'email': 'nuevo-email@example.com',
                'password': 'Otra-Clave-Segura-2026!',
            },
            format='json',
        )

        self.usuario.refresh_from_db()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.usuario.email, 'nuevo-email@example.com')
        self.assertTrue(self.usuario.is_active)
        self.assertTrue(self.usuario.check_password('Otra-Clave-Segura-2026!'))
        self.assertNotIn('password', response.data)

    def test_update_rejects_privilege_escalation_fields(self):
        response = self.client.put(
            self.detail_url(),
            {
                'is_superuser': True,
                'email': 'updated@example.com',
            },
            format='json',
        )

        self.assertEqual(response.status_code, 400)
        self.usuario.refresh_from_db()
        self.assertFalse(self.usuario.is_superuser)
        self.assertEqual(self.usuario.email, 'empleado@example.com')

    def test_update_rejects_weak_passwords(self):
        response = self.client.put(
            self.detail_url(),
            {'password': '123'},
            format='json',
        )

        self.assertEqual(response.status_code, 400)
        self.usuario.refresh_from_db()
        self.assertTrue(self.usuario.check_password('Test-Employee-Password-2026!'))

    def test_password_validation_uses_updated_username(self):
        username = 'nuevo_nombre_privado_2026'
        response = self.client.put(
            self.detail_url(),
            {
                'username': username,
                'password': username,
            },
            format='json',
        )

        self.assertEqual(response.status_code, 400)
        self.usuario.refresh_from_db()
        self.assertEqual(self.usuario.username, 'empleado_api')

    def test_update_and_delete_reject_self_and_same_group_accounts(self):
        same_group_user = User.objects.create_user(
            username='otro_admin',
            password='Another-Admin-Password-2026!',
        )
        same_group_user.groups.add(self.grupo_admin)

        self.assertEqual(
            self.client.put(
                self.detail_url(self.admin.pk),
                {'email': 'cambio@example.com'},
                format='json',
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.delete(self.detail_url(same_group_user.pk)).status_code,
            403,
        )
        self.assertTrue(User.objects.filter(pk=same_group_user.pk).exists())

    def test_delete_removes_a_user_from_another_group(self):
        response = self.client.delete(self.detail_url())

        self.assertEqual(response.status_code, 204)
        self.assertFalse(User.objects.filter(pk=self.usuario.pk).exists())

    def test_user_not_found_returns_404(self):
        response = self.client.get(self.detail_url(987654))

        self.assertEqual(response.status_code, 404)

    def test_jwt_token_authenticates_admin(self):
        token = RefreshToken.for_user(self.admin).access_token
        response = APIClient().get(
            reverse('usuarios_api_lista'),
            HTTP_AUTHORIZATION=f'Bearer {token}',
        )

        self.assertEqual(response.status_code, 200)

    def test_anonymous_and_non_admin_users_are_denied(self):
        anonymous_response = APIClient().get(reverse('usuarios_api_lista'))
        self.assertEqual(anonymous_response.status_code, 401)

        for group_name in ('Empleado', 'Supervisor'):
            usuario = User.objects.create_user(
                username=f'usuario_{group_name.lower()}',
                password='Test-Role-Password-2026!',
            )
            usuario.groups.add(Group.objects.get(name=group_name))
            client = APIClient()
            client.force_authenticate(user=usuario)
            response = client.get(reverse('usuarios_api_lista'))
            self.assertEqual(response.status_code, 403)
            self.assertEqual(
                client.get(reverse('usuarios_api_grupos')).status_code,
                403,
            )

    def test_superuser_can_access_without_administrator_group(self):
        superuser = User.objects.create_superuser(
            username='root_api',
            password='Test-Superuser-Password-2026!',
        )
        client = APIClient()
        client.force_authenticate(user=superuser)

        response = client.get(reverse('usuarios_api_lista'))

        self.assertEqual(response.status_code, 200)

    def test_permission_command_is_idempotent_and_limits_auth_user_permissions(self):
        permission = Permission.objects.get(
            content_type__app_label='auth',
            content_type__model='user',
            codename='view_user',
        )
        grupo_personalizado = Group.objects.create(name='OtroPerfil')
        grupo_personalizado.permissions.add(permission)

        call_command('permisos_usuarios_api')
        call_command('permisos_usuarios_api')

        self.assertTrue(self.grupo_admin.permissions.filter(pk=permission.pk).exists())
        self.assertFalse(
            self.grupo_empleado.permissions.filter(pk=permission.pk).exists()
        )
        self.assertFalse(
            grupo_personalizado.permissions.filter(pk=permission.pk).exists()
        )
