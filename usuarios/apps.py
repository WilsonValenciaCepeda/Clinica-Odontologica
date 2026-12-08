from django.apps import AppConfig
import os

class UsuariosConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'usuarios'

    def ready(self):
        import usuarios.signals
        
        if os.environ.get('RUN_MAIN') == 'true':
            from .tareas import iniciar_hilo
            iniciar_hilo()