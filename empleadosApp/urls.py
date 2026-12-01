from django.urls import path
from empleadosApp import views
from empleadosApp import exportar
urlpatterns = [
    path('', views.principal, name="principal" ),
    path('detalle/<int:id>/', views.detalle, name="detalle" ),
    path('registrar/', views.registrar_empleado, name="registrar_empleado" ),
    path('editar/<int:id>/', views.editar_empleado, name="editar_empleado" ),
    path('eliminar/<int:id>/', views.eliminar_empleado, name="eliminar_empleado" ),
    path('exportar_empleados_excel/', exportar.exportar_empleados_excel, name="exportar_empleados_excel"),
    path('exportar_empleados_pdf/', exportar.exportar_empleados_pdf, name="exportar_empleados_pdf"),
]
