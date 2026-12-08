from django.urls import path
from . import views

app_name = 'pacientes'

urlpatterns = [
    path('', views.lista_pacientes, name='lista'),
    path('<int:paciente_id>/', views.detalle_paciente, name='detalle'),
    path('crear/', views.crear_paciente, name='crear'),
    path('<int:paciente_id>/editar/', views.editar_paciente, name='editar'),
    path('<int:paciente_id>/eliminar/', views.eliminar_paciente, name='eliminar'),
    path('buscar/', views.buscar_pacientes, name='buscar'),
]