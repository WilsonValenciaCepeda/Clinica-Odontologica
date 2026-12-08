from django.urls import path
from . import views

app_name = 'reportes'

urlpatterns = [
    path('', views.index, name='index'),
    path('diario/', views.reporte_diario, name='diario'),
    path('mensual/', views.reporte_mensual, name='mensual'),
    path('anual/', views.reporte_anual, name='anual'),
    path('exportar/<str:tipo>/<str:fecha>/', views.exportar_pdf, name='exportar_pdf'),
]