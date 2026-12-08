from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from django.conf import settings
from django.http import FileResponse
from datetime import datetime
from pathlib import Path
import os
import shutil
from .models import Rol, ConfiguracionRespaldo
from .decorators import rol_required

def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            if user.is_superuser:
                return redirect('/pacientes/')
            try:
                rol = user.rol_usuario.rol
                if rol == 'PENDIENTE':
                    messages.warning(request, '⚠️ Tu cuenta está pendiente de asignación de rol.')
                    logout(request)
                    return redirect('login')
                else:
                    return redirect('pacientes:lista')
            except:
                messages.error(request, 'No tienes un rol asignado.')
                logout(request)
                return redirect('login')
        else:
            messages.error(request, 'Usuario o contraseña incorrectos')
    
    return render(request, 'usuarios/login.html')

def logout_view(request):
    logout(request)
    return redirect('login')

def registrar_usuario(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        password2 = request.POST.get('password2')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email')
        
        if password != password2:
            messages.error(request, 'Las contraseñas no coinciden')
            return render(request, 'usuarios/registro.html')
        
        if User.objects.filter(username=username).exists():
            messages.error(request, 'El nombre de usuario ya existe')
            return render(request, 'usuarios/registro.html')
        
        if User.objects.filter(email=email).exists():
            messages.error(request, 'El correo ya está registrado')
            return render(request, 'usuarios/registro.html')
        
        user = User.objects.create_user(
            username=username, password=password,
            first_name=first_name, last_name=last_name, email=email
        )
        Rol.objects.create(usuario=user, rol='PENDIENTE')
        messages.success(request, '✅ Cuenta creada. Espera asignación de cargo.')
        return redirect('login')
    
    return render(request, 'usuarios/registro.html')

@login_required
@rol_required(['ADMIN'])
def listar_usuarios(request):
    usuarios = User.objects.filter(is_superuser=False)
    return render(request, 'usuarios/lista_usuarios.html', {'usuarios': usuarios})

@login_required
@rol_required(['ADMIN'])
def editar_usuario_rol(request, usuario_id):
    usuario = get_object_or_404(User, id=usuario_id)
    rol_obj, created = Rol.objects.get_or_create(usuario=usuario, defaults={'rol': 'PENDIENTE'})
    
    if request.method == 'POST':
        nuevo_rol = request.POST.get('rol')
        usuario.first_name = request.POST.get('first_name')
        usuario.last_name = request.POST.get('last_name')
        usuario.save()
        
        if nuevo_rol in ['ADMIN', 'ODONTO', 'RECEP']:
            rol_obj.rol = nuevo_rol
            rol_obj.save()
            messages.success(request, f'Rol de {usuario.username} actualizado')
            return redirect('usuarios:lista')
    
    return render(request, 'usuarios/editar_rol.html', {'usuario': usuario, 'rol_actual': rol_obj.rol})

@login_required
@rol_required(['ADMIN'])
def eliminar_usuario(request, usuario_id):
    usuario = get_object_or_404(User, id=usuario_id)
    if request.method == 'POST':
        username = usuario.username
        usuario.delete()
        messages.success(request, f'Usuario {username} eliminado')
        return redirect('usuarios:lista')
    return render(request, 'usuarios/eliminar_usuario.html', {'usuario': usuario})

@login_required
@rol_required(['ADMIN'])
def configuracion_usuario(request):
    if request.method == 'POST':
        nuevo_nombre = request.POST.get('first_name')
        nuevo_username = request.POST.get('username')
        nueva_password = request.POST.get('password')
        
        if nuevo_username and nuevo_username != request.user.username:
            if User.objects.filter(username=nuevo_username).exists():
                messages.error(request, '❌ El nombre de usuario ya está en uso.')
                return redirect('usuarios:configuracion')
            request.user.username = nuevo_username

        if nuevo_nombre is not None:
            request.user.first_name = nuevo_nombre
            
        request.user.save()
            
        if nueva_password:
            request.user.set_password(nueva_password)
            request.user.save()
            
        logout(request)
        messages.success(request, 'Datos actualizados, inicie sesión.')
        return redirect('login')
    
    return render(request, 'usuarios/configuracion.html', {'usuario': request.user})

@login_required
@rol_required(['ADMIN'])
def configuracion_respaldo(request):
    config, created = ConfiguracionRespaldo.objects.get_or_create(id=1)
    
    if request.method == 'POST':
        config.frecuencia = request.POST.get('frecuencia')
        config.hora = request.POST.get('hora')
        
        if config.frecuencia == 'SEMANAL':
            config.dia_semana = request.POST.get('dia_semana')
        else:
            config.dia_semana = None
            
        if config.frecuencia == 'MENSUAL':
            config.dia_mes = request.POST.get('dia_mes')
        else:
            config.dia_mes = None
            
        config.save()
        messages.success(request, '✅ Configuración de copia de seguridad guardada.')
        return redirect('pacientes:lista') 
            
    return render(request, 'usuarios/configuracion_respaldo.html', {'config': config})

@login_required
@rol_required(['ADMIN'])
def crear_respaldo(request):
    if request.method == 'POST':
        import os
        import shutil
        from pathlib import Path
        from datetime import datetime
        from django.conf import settings
        from django.contrib import messages
        from django.shortcuts import redirect
        
        db_path = os.path.join(settings.BASE_DIR, 'db.sqlite3')
        fecha_actual = datetime.now().strftime('%Y_%m_%d_%H%M')
        nombre_respaldo = f'respaldoDB_manual_{fecha_actual}.sgo'
        
        escritorio = Path.home() / "Desktop"
        if not escritorio.exists():
            escritorio = Path.home() / "Escritorio"
            
        carpeta_respaldos = escritorio / 'Backup_SGO'
        os.makedirs(carpeta_respaldos, exist_ok=True)
        
        ruta_respaldo = os.path.join(carpeta_respaldos, nombre_respaldo)
        
        try:
            if os.path.exists(ruta_respaldo):
                os.remove(ruta_respaldo)
                
            shutil.copy2(db_path, ruta_respaldo)
            messages.success(request, f'✅ Respaldo manual creado')
        except Exception as e:
            messages.error(request, f'❌ Error al crear el respaldo: {str(e)}')
        
        return redirect('pacientes:lista')
        
    return redirect('pacientes:lista')

@login_required
@rol_required(['ADMIN'])
def restaurar_respaldo(request):
    if request.method == 'POST' and request.FILES.get('archivo_respaldo'):
        archivo = request.FILES['archivo_respaldo']
        
        if not archivo.name.endswith('.sgo'):
            messages.error(request, '❌ El archivo debe tener la extensión .sgo')
            return redirect('usuarios:configuracion')
            
        db_path = os.path.join(settings.BASE_DIR, 'db.sqlite3')
        
        try:
            with open(db_path, 'wb+') as destino:
                for chunk in archivo.chunks():
                    destino.write(chunk)
            messages.success(request, 'Base de datos restaurada.')
            logout(request)
            return redirect('login')
        except Exception as e:
            messages.error(request, f'❌ Error al restaurar: {str(e)}')
            return redirect('usuarios:configuracion')
            
    return redirect('usuarios:configuracion')
