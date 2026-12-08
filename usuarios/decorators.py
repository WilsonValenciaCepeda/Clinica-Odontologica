from django.shortcuts import redirect
from django.contrib import messages

def rol_required(roles):
    """
    Decorador para restringir el acceso a vistas según el rol del usuario.
    Uso: @rol_required(['ADMIN', 'ODONTO'])
    """
    def decorator(view_func):
        def wrapper(request, *args, **kwargs):
            # Verificar que el usuario esté autenticado
            if not request.user.is_authenticated:
                return redirect('login')
            
            # Los superusuarios (admin de Django) tienen acceso TOTAL
            if request.user.is_superuser:
                return view_func(request, *args, **kwargs)
            
            # Verificar que el usuario tenga un rol asignado
            try:
                if hasattr(request.user, 'rol_usuario') and request.user.rol_usuario.rol in roles:
                    return view_func(request, *args, **kwargs)
                else:
                    messages.error(request, 'No tienes permiso para acceder a esta sección')
                    return redirect('pacientes:lista')
            except:
                # Si no tiene rol asignado, redirigir
                messages.error(request, 'No tienes permiso para acceder a esta sección')
                return redirect('pacientes:lista')
        return wrapper
    return decorator