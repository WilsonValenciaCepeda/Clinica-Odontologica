from django.contrib import admin
from .models import Pago

@admin.register(Pago)
class PagoAdmin(admin.ModelAdmin):
    list_display = ('paciente', 'fecha_pago', 'monto_pagado', 'deuda_restante', 'metodo_pago')
    list_filter = ('metodo_pago', 'fecha_pago')
    search_fields = ('paciente__nombre_completo',)
    readonly_fields = ('fecha_pago',)