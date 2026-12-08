from django.contrib import admin
from .models import Paciente

@admin.register(Paciente)
class PacienteAdmin(admin.ModelAdmin):
    list_display = ('nombre_completo', 'ci', 'telefono', 'fecha_registro', 'activo')
    search_fields = ('nombre_completo', 'ci')
    list_filter = ('activo', 'fecha_registro')
    ordering = ('nombre_completo',)