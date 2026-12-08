from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import models
from usuarios.decorators import rol_required
from .models import Paciente

@login_required
def lista_pacientes(request):
    pacientes = Paciente.objects.filter(activo=True).prefetch_related('odontogramas').order_by('-fecha_registro')
    return render(request, 'pacientes/lista.html', {'pacientes': pacientes})

@login_required
def detalle_paciente(request, paciente_id):
    paciente = get_object_or_404(Paciente, id=paciente_id)
    return render(request, 'pacientes/detalle.html', {'paciente': paciente})

@login_required
@rol_required(['ADMIN', 'RECEP'])
def crear_paciente(request):
    if request.method == 'POST':
        nombre = request.POST.get('nombre_completo')
        ci = request.POST.get('ci')
        telefono = request.POST.get('telefono')
        fecha_nacimiento = request.POST.get('fecha_nacimiento')
        direccion = request.POST.get('direccion')
        
        if Paciente.objects.filter(ci=ci).exists():
            return JsonResponse({'error': 'Ya existe un paciente con esa CI'}, status=400)
        
        paciente = Paciente.objects.create(
            nombre_completo=nombre,
            ci=ci,
            telefono=telefono,
            fecha_nacimiento=fecha_nacimiento,
            direccion=direccion
        )
        return JsonResponse({'success': True, 'paciente_id': paciente.id})
    
    return render(request, 'pacientes/crear.html')

@login_required
@rol_required(['ADMIN', 'RECEP'])
def editar_paciente(request, paciente_id):
    paciente = get_object_or_404(Paciente, id=paciente_id)
    
    if request.method == 'POST':
        paciente.nombre_completo = request.POST.get('nombre_completo')
        paciente.ci = request.POST.get('ci')
        paciente.telefono = request.POST.get('telefono')
        paciente.fecha_nacimiento = request.POST.get('fecha_nacimiento') or None
        paciente.direccion = request.POST.get('direccion')
        paciente.save()
        
        messages.success(request, 'Paciente actualizado exitosamente')
        return redirect('pacientes:detalle', paciente_id=paciente.id)
    
    return render(request, 'pacientes/editar.html', {'paciente': paciente})

@login_required
@rol_required(['ADMIN'])
def eliminar_paciente(request, paciente_id):
    paciente = get_object_or_404(Paciente, id=paciente_id)
    
    if request.method == 'POST':
        paciente.activo = False
        paciente.save()
        messages.success(request, f'Paciente {paciente.nombre_completo} eliminado correctamente')
        return redirect('pacientes:lista')
    
    return render(request, 'pacientes/eliminar.html', {'paciente': paciente})

@login_required
def buscar_pacientes(request):
    query = request.GET.get('q', '')
    if len(query) < 2:
        return JsonResponse({'results': []})
    
    pacientes = Paciente.objects.filter(
        models.Q(nombre_completo__icontains=query) | 
        models.Q(ci__icontains=query),
        activo=True
    ).order_by('-fecha_registro')[:10]
    
    results = [{
        'id': p.id,
        'nombre': p.nombre_completo,
        'ci': p.ci,
        'telefono': p.telefono
    } for p in pacientes]
    
    return JsonResponse({'results': results})