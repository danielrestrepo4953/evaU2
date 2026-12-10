from django.urls import path

from usuariosApi import views


urlpatterns = [
    path('grupos/', views.grupo_lista, name='usuarios_api_grupos'),
    path('', views.usuario_lista, name='usuarios_api_lista'),
    path('<int:pk>/', views.usuario_detalle, name='usuarios_api_detalle'),
]
