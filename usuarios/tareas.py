import time
import threading
import os
import shutil
from datetime import datetime
from pathlib import Path
from django.conf import settings
from django.db import close_old_connections
from .models import ConfiguracionRespaldo

def hilo_respaldo_automatico():
    while True:
        try:
            close_old_connections()
            config = ConfiguracionRespaldo.objects.first()
            
            if config:
                ahora = datetime.now()
                hora_actual = ahora.strftime('%H:%M')
                hora_configurada = config.hora.strftime('%H:%M')
                
                if hora_actual == hora_configurada:
                    debe_ejecutar = False
                    
                    if config.frecuencia == 'DIARIO':
                        debe_ejecutar = True
                    elif config.frecuencia == 'SEMANAL':
                        if ahora.weekday() == config.dia_semana:
                            debe_ejecutar = True
                    elif config.frecuencia == 'MENSUAL':
                        if ahora.day == config.dia_mes:
                            debe_ejecutar = True
                            
                    if debe_ejecutar:
                        fecha_hoy = ahora.strftime('%Y_%m_%d')
                        nombre_archivo = f"respaldoDB_auto_{fecha_hoy}_{config.frecuencia}.sgo"
                        
                        escritorio = Path.home() / "Desktop"
                        if not escritorio.exists():
                            escritorio = Path.home() / "Escritorio"
                            
                        carpeta_respaldos = escritorio / 'Backup_SGO'
                        ruta_respaldo = carpeta_respaldos / nombre_archivo
                        
                        if not carpeta_respaldos.exists():
                            carpeta_respaldos.mkdir(parents=True, exist_ok=True)
                        
                        if not ruta_respaldo.exists():
                            db_path = os.path.join(settings.BASE_DIR, 'db.sqlite3')
                            shutil.copy2(db_path, ruta_respaldo)
                            print(f"✅ Respaldo automático creado: {nombre_archivo}")
                            
                        time.sleep(61)
                else:
                    time.sleep(30)
            else:
                time.sleep(60)
                
        except Exception as e:
            print(f"Error en el hilo de respaldos: {e}")
            time.sleep(60)

def iniciar_hilo():
    hilo = threading.Thread(target=hilo_respaldo_automatico, daemon=True)
    hilo.start()