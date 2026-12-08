from django.urls import path
from . import views

app_name = 'odontograma'

urlpatterns = [
    path('paciente/<int:paciente_id>/crear/', views.crear_tratamiento, name='crear'),
    path('paciente/<int:paciente_id>/', views.ver_odontograma, name='ver'),
    path('paciente/<int:paciente_id>/ver/', views.ver_odontograma_lectura, name='ver_lectura'),
    path('ver/<int:odontograma_id>/', views.ver_odontograma_por_id, name='ver_por_id'),
    path('ver/<int:odontograma_id>/lectura/', views.ver_odontograma_lectura_por_id, name='ver_lectura_por_id'),
    path('paciente/<int:paciente_id>/guardar/', views.guardar_odontograma, name='guardar'),
    path('actualizar/<int:odontograma_id>/', views.actualizar_odontograma, name='actualizar'),
    path('editar/<int:odontograma_id>/', views.editar_odontograma, name='editar'),
    path('eliminar/<int:odontograma_id>/', views.eliminar_odontograma, name='eliminar'),
    path('paciente/<int:paciente_id>/historial/', views.historial_odontograma, name='historial'),
    path('paciente/<int:paciente_id>/tratamientos/', views.ver_tratamientos, name='ver_tratamientos'),
    path('api/paciente/<int:paciente_id>/ultimo/', views.ultimo_odontograma_api, name='ultimo_api'),
    path('api/odontograma/<int:odontograma_id>/', views.odontograma_api_por_id, name='api_por_id'),
    path('exportar-pdf/<int:odontograma_id>/', views.exportar_odontograma_pdf, name='exportar_pdf'),
]