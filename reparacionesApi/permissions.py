from rest_framework.permissions import BasePermission


class ReparacionesModelPermissions(BasePermission):
    message = 'No tienes permisos para realizar esta operación de reparaciones.'

    permissions_by_method = {
        'GET': (
            'reparacionesApp.view_reparacion',
            'reparacionesApp.view_repuestoutilizado',
        ),
        'HEAD': (
            'reparacionesApp.view_reparacion',
            'reparacionesApp.view_repuestoutilizado',
        ),
        'POST': (
            'reparacionesApp.add_reparacion',
            'reparacionesApp.add_repuestoutilizado',
        ),
        'PUT': (
            'reparacionesApp.change_reparacion',
            'reparacionesApp.change_repuestoutilizado',
        ),
        'DELETE': (
            'reparacionesApp.delete_reparacion',
            'reparacionesApp.delete_repuestoutilizado',
        ),
        'OPTIONS': (),
    }

    def has_permission(self, request, view):
        required_permissions = self.permissions_by_method.get(request.method, ())
        return request.user.has_perms(required_permissions)
