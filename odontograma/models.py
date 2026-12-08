from django.db import models
from pacientes.models import Paciente

class Odontograma(models.Model):
    # Estados posibles para cada diente
    ESTADO_DIENTE = [
        ('SANO', 'Sano'),
        ('CARIES', 'Caries'),
        ('OBTURADO', 'Obturado'),
        ('AUSENTE', 'Ausente'),
        ('ENDODONCIA', 'Endodoncia'),
        ('CORONA', 'Corona'),
        ('FRACTURA', 'Fractura'),
    ]
    
    paciente = models.ForeignKey(Paciente, on_delete=models.CASCADE, related_name='odontogramas')
    fecha_consulta = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de Consulta")
    odontologo = models.CharField(max_length=100, verbose_name="Odontólogo")
    
    # NUEVO: Nombre del tratamiento
    nombre_tratamiento = models.CharField(max_length=200, blank=True, null=True, verbose_name="Nombre del Tratamiento")
    
    # NUEVO: Monto total a pagar para este tratamiento
    monto_total = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Monto Total a Pagar")
    
    # Los 32 dientes (numerados del 1 al 32)
    diente_01 = models.CharField(max_length=20, choices=ESTADO_DIENTE, default='SANO', verbose_name="Diente 01")
    diente_02 = models.CharField(max_length=20, choices=ESTADO_DIENTE, default='SANO', verbose_name="Diente 02")
    diente_03 = models.CharField(max_length=20, choices=ESTADO_DIENTE, default='SANO', verbose_name="Diente 03")
    diente_04 = models.CharField(max_length=20, choices=ESTADO_DIENTE, default='SANO', verbose_name="Diente 04")
    diente_05 = models.CharField(max_length=20, choices=ESTADO_DIENTE, default='SANO', verbose_name="Diente 05")
    diente_06 = models.CharField(max_length=20, choices=ESTADO_DIENTE, default='SANO', verbose_name="Diente 06")
    diente_07 = models.CharField(max_length=20, choices=ESTADO_DIENTE, default='SANO', verbose_name="Diente 07")
    diente_08 = models.CharField(max_length=20, choices=ESTADO_DIENTE, default='SANO', verbose_name="Diente 08")
    diente_09 = models.CharField(max_length=20, choices=ESTADO_DIENTE, default='SANO', verbose_name="Diente 09")
    diente_10 = models.CharField(max_length=20, choices=ESTADO_DIENTE, default='SANO', verbose_name="Diente 10")
    diente_11 = models.CharField(max_length=20, choices=ESTADO_DIENTE, default='SANO', verbose_name="Diente 11")
    diente_12 = models.CharField(max_length=20, choices=ESTADO_DIENTE, default='SANO', verbose_name="Diente 12")
    diente_13 = models.CharField(max_length=20, choices=ESTADO_DIENTE, default='SANO', verbose_name="Diente 13")
    diente_14 = models.CharField(max_length=20, choices=ESTADO_DIENTE, default='SANO', verbose_name="Diente 14")
    diente_15 = models.CharField(max_length=20, choices=ESTADO_DIENTE, default='SANO', verbose_name="Diente 15")
    diente_16 = models.CharField(max_length=20, choices=ESTADO_DIENTE, default='SANO', verbose_name="Diente 16")
    diente_17 = models.CharField(max_length=20, choices=ESTADO_DIENTE, default='SANO', verbose_name="Diente 17")
    diente_18 = models.CharField(max_length=20, choices=ESTADO_DIENTE, default='SANO', verbose_name="Diente 18")
    diente_19 = models.CharField(max_length=20, choices=ESTADO_DIENTE, default='SANO', verbose_name="Diente 19")
    diente_20 = models.CharField(max_length=20, choices=ESTADO_DIENTE, default='SANO', verbose_name="Diente 20")
    diente_21 = models.CharField(max_length=20, choices=ESTADO_DIENTE, default='SANO', verbose_name="Diente 21")
    diente_22 = models.CharField(max_length=20, choices=ESTADO_DIENTE, default='SANO', verbose_name="Diente 22")
    diente_23 = models.CharField(max_length=20, choices=ESTADO_DIENTE, default='SANO', verbose_name="Diente 23")
    diente_24 = models.CharField(max_length=20, choices=ESTADO_DIENTE, default='SANO', verbose_name="Diente 24")
    diente_25 = models.CharField(max_length=20, choices=ESTADO_DIENTE, default='SANO', verbose_name="Diente 25")
    diente_26 = models.CharField(max_length=20, choices=ESTADO_DIENTE, default='SANO', verbose_name="Diente 26")
    diente_27 = models.CharField(max_length=20, choices=ESTADO_DIENTE, default='SANO', verbose_name="Diente 27")
    diente_28 = models.CharField(max_length=20, choices=ESTADO_DIENTE, default='SANO', verbose_name="Diente 28")
    diente_29 = models.CharField(max_length=20, choices=ESTADO_DIENTE, default='SANO', verbose_name="Diente 29")
    diente_30 = models.CharField(max_length=20, choices=ESTADO_DIENTE, default='SANO', verbose_name="Diente 30")
    diente_31 = models.CharField(max_length=20, choices=ESTADO_DIENTE, default='SANO', verbose_name="Diente 31")
    diente_32 = models.CharField(max_length=20, choices=ESTADO_DIENTE, default='SANO', verbose_name="Diente 32")
    
    observaciones = models.TextField(blank=True, null=True, verbose_name="Observaciones")
    pagado = models.BooleanField(default=False, verbose_name="¿Pagado?")

    def __str__(self):
        nombre = self.nombre_tratamiento if self.nombre_tratamiento else "Tratamiento"
        return f"{nombre} - {self.paciente.nombre_completo} - {self.fecha_consulta.strftime('%d/%m/%Y')}"
    
    class Meta:
        verbose_name = "Odontograma"
        verbose_name_plural = "Odontogramas"
        ordering = ['-fecha_consulta']