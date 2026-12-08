from django.db.models.signals import post_migrate
from django.dispatch import receiver
from django.contrib.auth.models import User
from .models import Rol

@receiver(post_migrate)
def crear_admin_nativo(sender, **kwargs):
    if sender.name == 'usuarios':
        usuario = 'administrador'
        contrasena = 'administrador'
        
        if not User.objects.filter(username=usuario).exists():
            user = User.objects.create_superuser(usuario, 'admin@saludysonrisa.com', contrasena)
            Rol.objects.create(usuario=user, rol='ADMIN')
            print(f"✅ Usuario nativo creado: {usuario} / {contrasena}")