from django.urls import path

from empleadosApi import views

# Rutas con el mismo formato del material complementario (empleados_lista / empleados_detalle)
urlpatterns = [
    path('empleados_lista/', views.empleado_lista, name='empleados_lista'),
    path('empleados_detalle/<int:pk>/', views.empleado_detalle, name='empleados_detalle'),
    path('asignaciones_lista/', views.asignacion_lista, name='asignaciones_lista'),
    path('asignaciones_detalle/<int:pk>/', views.asignacion_detalle, name='asignaciones_detalle'),
]
