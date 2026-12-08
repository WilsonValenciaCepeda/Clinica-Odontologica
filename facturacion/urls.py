from django.urls import path
from . import views

app_name = 'facturacion'

urlpatterns = [
    path('paciente/<int:paciente_id>/pagar/', views.registrar_pago, name='pagar'),
    path('paciente/<int:paciente_id>/pagar/<int:tratamiento_id>/', views.registrar_pago, name='pagar_tratamiento'),
    path('paciente/<int:paciente_id>/deuda/', views.ver_deuda, name='deuda'),
    path('paciente/<int:paciente_id>/historial/', views.historial_pagos, name='historial'),
    path('qr/<int:tratamiento_id>/', views.generar_qr_pago, name='qr_pago'),
    path('api/paciente/<int:paciente_id>/pagar/', views.registrar_pago_api, name='pagar_api'),
    path('api/paciente/<int:paciente_id>/pagar/<int:tratamiento_id>/', views.registrar_pago_api, name='pagar_api_tratamiento'),
    path('api/paciente/<int:paciente_id>/deuda/', views.deuda_api, name='deuda_api'),
    path('api/paciente/<int:paciente_id>/deuda/<int:tratamiento_id>/', views.deuda_tratamiento_api, name='deuda_tratamiento_api'),
    path('api/paciente/<int:paciente_id>/historial/', views.historial_pagos_api, name='historial_api'),
    path('publico/pagar/<int:paciente_id>/<int:tratamiento_id>/', views.pago_publico, name='pago_publico'),
    path('api/publico/pagar/<int:paciente_id>/<int:tratamiento_id>/', views.pago_publico_api, name='pago_publico_api'),
    path('factura/<int:pago_id>/', views.generar_factura_pdf, name='factura_pdf'),
]