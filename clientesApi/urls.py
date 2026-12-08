from django.urls import path
from clientesApi import views

urlpatterns = [
    path('clientes_lista/', views.cliente_lista, name='clientes_lista_api'),
    path('clientes_detalle/<int:pk>/', views.cliente_detalle, name='clientes_detalle_api'),
    path('clientes_vehiculos_lista/', views.cliente_vehiculo_lista, name='clientes_vehiculos_lista_api'),
    path('clientes_vehiculos_detalle/<int:pk>/', views.cliente_vehiculo_detalle, name='clientes_vehiculos_detalle_api'),
]