from rest_framework.permissions import BasePermission


class _VehiculoModelPermissions(BasePermission):
    permissions_by_method = {}
    message = 'No tienes permisos para realizar esta operación sobre vehículos.'

    def has_permission(self, request, view):
        required_permissions = self.permissions_by_method.get(request.method)
        if required_permissions is None:
            return False
        return request.user.has_perms(required_permissions)


class VehiculoModuleViewPermission(_VehiculoModelPermissions):
    permissions_by_method = {
        'GET': ('vehiculosApp.view_vehiculo',),
        'HEAD': ('vehiculosApp.view_vehiculo',),
        'OPTIONS': (),
    }


class VehiculoDetailPermissions(_VehiculoModelPermissions):
    view_permissions = (
        'vehiculosApp.view_vehiculo',
        'vehiculosApp.view_detalle',
    )

    permissions_by_method = {
        'GET': view_permissions,
        'HEAD': view_permissions,
        'POST': (
            'vehiculosApp.add_vehiculo',
            'vehiculosApp.add_detalle',
        ),
        'PUT': (
            'vehiculosApp.change_vehiculo',
            'vehiculosApp.change_detalle',
        ),
        'DELETE': (
            'vehiculosApp.delete_vehiculo',
            'vehiculosApp.delete_detalle',
        ),
        'OPTIONS': (),
    }
