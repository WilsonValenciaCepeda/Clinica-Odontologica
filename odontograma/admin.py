from django.contrib import admin
from .models import Odontograma

@admin.register(Odontograma)
class OdontogramaAdmin(admin.ModelAdmin):
    list_display = ('paciente', 'fecha_consulta', 'odontologo')
    list_filter = ('fecha_consulta', 'odontologo')
    search_fields = ('paciente__nombre_completo', 'odontologo')
    readonly_fields = ('fecha_consulta',)
    fieldsets = (
        ('Información General', {
            'fields': ('paciente', 'fecha_consulta', 'odontologo', 'observaciones')
        }),
        ('Dientes (1-16 Superior)', {
            'fields': ('diente_01', 'diente_02', 'diente_03', 'diente_04', 'diente_05', 
                       'diente_06', 'diente_07', 'diente_08', 'diente_09', 'diente_10',
                       'diente_11', 'diente_12', 'diente_13', 'diente_14', 'diente_15', 'diente_16')
        }),
        ('Dientes (17-32 Inferior)', {
            'fields': ('diente_17', 'diente_18', 'diente_19', 'diente_20', 'diente_21',
                       'diente_22', 'diente_23', 'diente_24', 'diente_25', 'diente_26',
                       'diente_27', 'diente_28', 'diente_29', 'diente_30', 'diente_31', 'diente_32')
        }),
    )