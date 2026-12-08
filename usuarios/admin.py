from django.contrib import admin
from .models import Rol, ConfiguracionRespaldo

@admin.register(Rol)
class RolAdmin(admin.ModelAdmin):
    list_display = ('usuario', 'rol')
    list_filter = ('rol',)
    search_fields = ('usuario__username', 'usuario__first_name', 'usuario__last_name')
    raw_id_fields = ('usuario',)

@admin.register(ConfiguracionRespaldo)
class ConfiguracionRespaldoAdmin(admin.ModelAdmin):
    list_display = ('frecuencia', 'hora')