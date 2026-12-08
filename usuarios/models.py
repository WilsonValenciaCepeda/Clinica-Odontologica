from django.db import models
from django.contrib.auth.models import User

class Rol(models.Model):
    ROLES = [
        ('ADMIN', 'Administrador'),
        ('ODONTO', 'Odontólogo'),
        ('RECEP', 'Recepcionista'),
        ('PENDIENTE', 'Pendiente'),
    ]
    usuario = models.OneToOneField(User, on_delete=models.CASCADE, related_name='rol_usuario')
    rol = models.CharField(max_length=20, choices=ROLES, default='PENDIENTE')

    def __str__(self):
        return f"{self.usuario.username} - {self.get_rol_display()}"


class ConfiguracionRespaldo(models.Model):
    FRECUENCIAS = [
        ('DIARIO', 'Diario'),
        ('SEMANAL', 'Semanal'),
        ('MENSUAL', 'Mensual'),
    ]
    DIAS_SEMANA = [
        (0, 'Lunes'), (1, 'Martes'), (2, 'Miércoles'),
        (3, 'Jueves'), (4, 'Viernes'), (5, 'Sábado'), (6, 'Domingo')
    ]
    DIAS_MES = [(i, str(i)) for i in range(1, 29)]

    frecuencia = models.CharField(max_length=20, choices=FRECUENCIAS, default='DIARIO')
    hora = models.TimeField(default='23:00')
    dia_semana = models.IntegerField(choices=DIAS_SEMANA, null=True, blank=True)
    dia_mes = models.IntegerField(choices=DIAS_MES, null=True, blank=True)

    def __str__(self):
        return f"Respaldo {self.get_frecuencia_display()} a las {self.hora}"