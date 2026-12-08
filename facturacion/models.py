from django.db import models
from pacientes.models import Paciente
from odontograma.models import Odontograma

class Pago(models.Model):
    METODO_PAGO = [
        ('EFECTIVO', 'Efectivo'),
        ('TARJETA', 'Tarjeta'),
        ('TRANSFERENCIA', 'Transferencia'),
    ]
    
    paciente = models.ForeignKey(Paciente, on_delete=models.CASCADE, related_name='pagos')
    tratamiento = models.ForeignKey(Odontograma, on_delete=models.CASCADE, related_name='pagos', null=True, blank=True)
    fecha_pago = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de Pago")
    monto_pagado = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Monto Pagado")
    deuda_restante = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Deuda Restante")
    metodo_pago = models.CharField(max_length=20, choices=METODO_PAGO, default='EFECTIVO', verbose_name="Método de Pago")
    observaciones = models.TextField(blank=True, null=True, verbose_name="Observaciones")
    registrado_por = models.CharField(max_length=100, verbose_name="Registrado por")
    
    def __str__(self):
        return f"Pago de {self.paciente.nombre_completo} - {self.monto_pagado} Bs."
    
    class Meta:
        verbose_name = "Pago"
        verbose_name_plural = "Pagos"
        ordering = ['-fecha_pago']