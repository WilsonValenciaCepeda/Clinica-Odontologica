from django.urls import path
from . import views

app_name = 'usuarios'

urlpatterns = [
    path('lista/', views.listar_usuarios, name='lista'),
    path('editar/<int:usuario_id>/', views.editar_usuario_rol, name='editar_rol'),
    path('eliminar/<int:usuario_id>/', views.eliminar_usuario, name='eliminar_usuario'),
    path('configuracion/', views.configuracion_usuario, name='configuracion'),
    path('crear-respaldo/', views.crear_respaldo, name='crear_respaldo'),
    path('restaurar-respaldo/', views.restaurar_respaldo, name='restaurar_respaldo'),
    path('configuracion-respaldo/', views.configuracion_respaldo, name='configuracion_respaldo'),
]