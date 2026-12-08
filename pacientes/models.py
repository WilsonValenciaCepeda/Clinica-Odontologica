from django.db import models
from datetime import date

class Paciente(models.Model):
    nombre_completo = models.CharField(max_length=200, verbose_name="Nombre Completo")
    ci = models.CharField(max_length=15, unique=True, verbose_name="Cédula de Identidad")
    telefono = models.CharField(max_length=20, blank=True, null=True, verbose_name="Teléfono")
    fecha_registro = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de Registro")
    fecha_nacimiento = models.DateField(blank=True, null=True, verbose_name="Fecha de Nacimiento")
    direccion = models.TextField(blank=True, null=True, verbose_name="Dirección")
    activo = models.BooleanField(default=True, verbose_name="Activo")
    
    @property
    def edad(self):
        """Calcula la edad actual del paciente"""
        if self.fecha_nacimiento:
            hoy = date.today()
            return hoy.year - self.fecha_nacimiento.year - ((hoy.month, hoy.day) < (self.fecha_nacimiento.month, self.fecha_nacimiento.day))
        return None
    @property
    def ultima_visita(self):
        """Devuelve la fecha del último tratamiento. Si no tiene, devuelve None (o la fecha de registro)"""
        ultimo_tratamiento = self.odontogramas.order_by('-fecha_consulta').first()
        if ultimo_tratamiento:
            return ultimo_tratamiento.fecha_consulta.date()
        return None 

    @property
    def dias_desde_ultima_visita(self):
        """Calcula cuántos días han pasado desde la última visita"""
        if self.ultima_visita:
            hoy = date.today()
            delta = hoy - self.ultima_visita
            return delta.days
        return None
    
    def __str__(self):
        return f"{self.nombre_completo} - {self.ci}"
    
    class Meta:
        verbose_name = "Paciente"
        verbose_name_plural = "Pacientes"
        ordering = ['nombre_completo']