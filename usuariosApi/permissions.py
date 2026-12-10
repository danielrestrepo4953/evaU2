from rest_framework.permissions import BasePermission


class UserManagementPermissions(BasePermission):
    message = 'No tienes permisos para administrar usuarios.'

    permissions_by_method = {
        'GET': 'auth.view_user',
        'HEAD': 'auth.view_user',
        'POST': 'auth.add_user',
        'PUT': 'auth.change_user',
        'DELETE': 'auth.delete_user',
        'OPTIONS': None,
    }

    def has_permission(self, request, view):
        if request.user.is_superuser:
            return True

        if not request.user.groups.filter(name='Administrador').exists():
            return False

        permission = self.permissions_by_method.get(request.method)
        return permission is None or request.user.has_perm(permission)
