from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse, HttpResponse
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.csrf import csrf_exempt
from pacientes.models import Paciente
from usuarios.decorators import rol_required
from .models import Odontograma
from facturacion.models import Pago
from datetime import datetime
import io
import base64
import tempfile
import os

try:
    from reportlab.pdfgen import canvas as pdfcanvas
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import inch
    from reportlab.lib import colors as reportlab_colors
    from PIL import Image as PILImage
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False

@login_required
@rol_required(['ADMIN', 'ODONTO'])
def crear_tratamiento(request, paciente_id):
    """Vista para CREAR un NUEVO tratamiento (siempre desde cero)"""
    paciente = get_object_or_404(Paciente, id=paciente_id)
    
    return render(request, 'odontograma/ver.html', {
        'paciente': paciente,
        'odontograma': None,
        'solo_lectura': False,
        'es_nuevo': True
    })

@login_required
@rol_required(['ADMIN', 'ODONTO'])
def ver_odontograma(request, paciente_id):
    """Vista para VER/EDITAR un tratamiento existente (carga el último)"""
    paciente = get_object_or_404(Paciente, id=paciente_id)
    odontograma = Odontograma.objects.filter(paciente=paciente).first()
    
    return render(request, 'odontograma/ver.html', {
        'paciente': paciente,
        'odontograma': odontograma,
        'solo_lectura': False,
        'es_nuevo': False
    })

@login_required
def ver_odontograma_lectura(request, paciente_id):
    """Vista para ver el odontograma en modo SOLO LECTURA (todos los roles)"""
    paciente = get_object_or_404(Paciente, id=paciente_id)
    odontograma = Odontograma.objects.filter(paciente=paciente).first()
    
    return render(request, 'odontograma/ver.html', {
        'paciente': paciente,
        'odontograma': odontograma,
        'solo_lectura': True,
        'es_nuevo': False
    })

@login_required
@rol_required(['ADMIN', 'ODONTO'])
def guardar_odontograma(request, paciente_id):
    """Vista para guardar el estado de los dientes (API) - CREAR NUEVO TRATAMIENTO"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Método no permitido'}, status=405)
    
    try:
        paciente = get_object_or_404(Paciente, id=paciente_id)
        datos = request.POST.dict()
        
        odontologo = request.user.get_full_name() or request.user.username
        observaciones = datos.get('observaciones', '')
        nombre_tratamiento = datos.get('nombre_tratamiento', '')
        
        try:
            monto_total = float(datos.get('monto_total', 0))
        except ValueError:
            monto_total = 0
        
        odontograma = Odontograma.objects.create(
            paciente=paciente,
            odontologo=odontologo,
            observaciones=observaciones,
            nombre_tratamiento=nombre_tratamiento,
            monto_total=monto_total,
            pagado=False
        )
        
        for i in range(1, 33):
            diente_key = f'diente_{i:02d}'
            estado = datos.get(diente_key, 'SANO')
            setattr(odontograma, diente_key, estado)
        
        odontograma.save()
        
        return JsonResponse({'success': True, 'odontograma_id': odontograma.id})
    
    except Exception as e:
        print("ERROR en guardar_odontograma:", str(e))
        return JsonResponse({'error': str(e)}, status=500)

@login_required
@rol_required(['ADMIN', 'ODONTO'])
def editar_odontograma(request, odontograma_id):
    """Vista para ACTUALIZAR un tratamiento existente (API)"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Método no permitido'}, status=405)
    
    try:
        odontograma = get_object_or_404(Odontograma, id=odontograma_id)
        datos = request.POST.dict()
        
        odontograma.observaciones = datos.get('observaciones', '')
        odontograma.nombre_tratamiento = datos.get('nombre_tratamiento', '')
        
        try:
            odontograma.monto_total = float(datos.get('monto_total', 0))
        except ValueError:
            odontograma.monto_total = 0
        
        for i in range(1, 33):
            diente_key = f'diente_{i:02d}'
            estado = datos.get(diente_key, 'SANO')
            setattr(odontograma, diente_key, estado)
        
        # ELIMINADA LA LÍNEA QUE ACTUALIZABA LA FECHA
        # odontograma.fecha_consulta = timezone.now()
        
        odontograma.save()
        
        return JsonResponse({'success': True, 'odontograma_id': odontograma.id})
    
    except Exception as e:
        print("ERROR en editar_odontograma:", str(e))
        return JsonResponse({'error': str(e)}, status=500)

@login_required
@rol_required(['ADMIN', 'ODONTO'])
def actualizar_odontograma(request, odontograma_id):
    if request.method != 'POST':
        return JsonResponse({'error': 'Método no permitido'}, status=405)
    
    try:
        odontograma = get_object_or_404(Odontograma, id=odontograma_id)
        datos = request.POST.dict()
        
        odontograma.odontologo = request.user.get_full_name() or request.user.username
        odontograma.observaciones = datos.get('observaciones', '')
        odontograma.nombre_tratamiento = datos.get('nombre_tratamiento', '')
        
        try:
            odontograma.monto_total = float(datos.get('monto_total', 0))
        except ValueError:
            odontograma.monto_total = 0
        
        for i in range(1, 33):
            diente_key = f'diente_{i:02d}'
            estado = datos.get(diente_key, 'SANO')
            setattr(odontograma, diente_key, estado)
            
        # ELIMINADA LA LÍNEA QUE ACTUALIZABA LA FECHA
        # odontograma.fecha_consulta = timezone.now()
        
        odontograma.save()
        
        return JsonResponse({'success': True, 'odontograma_id': odontograma.id, 'actualizado': True})
    
    except Exception as e:
        print("ERROR en actualizar_odontograma:", str(e))
        return JsonResponse({'error': str(e)}, status=500)

@login_required
def historial_odontograma(request, paciente_id):
    """Vista para ver el historial de odontogramas (todos los roles)"""
    try:
        paciente = get_object_or_404(Paciente, id=paciente_id)
        historial = Odontograma.objects.filter(paciente=paciente)
        
        data = []
        for odonto in historial:
            pagos = Pago.objects.filter(paciente=paciente, tratamiento=odonto)
            total_pagado = sum(float(p.monto_pagado) for p in pagos) if pagos.exists() else 0
            deuda_restante = max(0, float(odonto.monto_total) - total_pagado)
            
            data.append({
                'id': odonto.id,
                'fecha': odonto.fecha_consulta.strftime('%d/%m/%Y %H:%M'),
                'odontologo': odonto.odontologo,
                'nombre_tratamiento': odonto.nombre_tratamiento or 'Sin nombre',
                'monto_total': float(odonto.monto_total),
                'deuda_restante': deuda_restante,
                'pagado': odonto.pagado
            })
        
        return JsonResponse({'historial': data})
    except Exception as e:
        print("ERROR en historial_odontograma:", str(e))
        return JsonResponse({'error': str(e)}, status=500)

@login_required
def ultimo_odontograma_api(request, paciente_id):
    """API para obtener el último odontograma de un paciente"""
    paciente = get_object_or_404(Paciente, id=paciente_id)
    ultimo = Odontograma.objects.filter(paciente=paciente).first()
    
    if not ultimo:
        return JsonResponse({'odontograma': None, 'fecha': None})
    
    data = {
        'odontograma': {},
        'fecha': ultimo.fecha_consulta.strftime('%d/%m/%Y %H:%M'),
        'odontologo': ultimo.odontologo,
        'nombre_tratamiento': ultimo.nombre_tratamiento,
        'monto_total': float(ultimo.monto_total)
    }
    
    for i in range(1, 33):
        campo = f'diente_{i:02d}'
        data['odontograma'][campo] = getattr(ultimo, campo, 'SANO')
    
    return JsonResponse(data)

@login_required
def ver_tratamientos(request, paciente_id):
    """Vista para ver los tratamientos de un paciente (SOLO LECTURA - todos los roles)"""
    paciente = get_object_or_404(Paciente, id=paciente_id)
    historial = Odontograma.objects.filter(paciente=paciente)
    
    return render(request, 'odontograma/ver_tratamientos.html', {
        'paciente': paciente,
        'historial': historial
    })

@login_required
def ver_odontograma_por_id(request, odontograma_id):
    """Vista para ver un odontograma específico por su ID"""
    odontograma = get_object_or_404(Odontograma, id=odontograma_id)
    paciente = odontograma.paciente
    
    return render(request, 'odontograma/ver.html', {
        'paciente': paciente,
        'odontograma': odontograma,
        'solo_lectura': False,
        'es_nuevo': False,
        'odontograma_id': odontograma.id
    })

@login_required
def ver_odontograma_lectura_por_id(request, odontograma_id):
    """Vista para ver un odontograma específico en modo SOLO LECTURA"""
    odontograma = get_object_or_404(Odontograma, id=odontograma_id)
    paciente = odontograma.paciente
    
    return render(request, 'odontograma/ver.html', {
        'paciente': paciente,
        'odontograma': odontograma,
        'solo_lectura': True,
        'es_nuevo': False,
        'odontograma_id': odontograma.id
    })

@login_required
def odontograma_api_por_id(request, odontograma_id):
    """API para obtener un odontograma específico por su ID"""
    try:
        odontograma = get_object_or_404(Odontograma, id=odontograma_id)
        
        data = {
            'odontograma': {},
            'fecha': odontograma.fecha_consulta.strftime('%d/%m/%Y %H:%M'),
            'odontologo': odontograma.odontologo,
            'nombre_tratamiento': odontograma.nombre_tratamiento or '',
            'monto_total': float(odontograma.monto_total) if odontograma.monto_total else 0,
            'pagado': odontograma.pagado
        }
        
        for i in range(1, 33):
            campo = f'diente_{i:02d}'
            data['odontograma'][campo] = getattr(odontograma, campo, 'SANO')
        
        return JsonResponse(data)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@login_required
@rol_required(['ADMIN', 'ODONTO'])
def eliminar_odontograma(request, odontograma_id):
    """Vista para ELIMINAR un tratamiento"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Método no permitido'}, status=405)
    
    try:
        odontograma = get_object_or_404(Odontograma, id=odontograma_id)
        paciente_id = odontograma.paciente.id
        odontograma.delete()
        
        return JsonResponse({'success': True, 'paciente_id': paciente_id})
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


# ============================================
# EXPORTAR ODONTOGRAMA A PDF
# ============================================

@login_required
@csrf_exempt
def exportar_odontograma_pdf(request, odontograma_id):
    """Exporta el odontograma a PDF con colores en la leyenda"""
    if not REPORTLAB_AVAILABLE:
        return HttpResponse('Error: ReportLab no está instalado. Ejecuta: pip install reportlab Pillow', status=500)
    
    try:
        odontograma = get_object_or_404(Odontograma, id=odontograma_id)
        paciente = odontograma.paciente
    except Exception as e:
        return HttpResponse(f'Error: Odontograma no encontrado - {str(e)}', status=404)
    
    # Obtener la imagen del canvas desde el POST
    imagen_base64 = request.POST.get('imagen', '')
    imagen_path = None
    
    if imagen_base64 and imagen_base64.startswith('data:image/png;base64,'):
        try:
            imagen_base64 = imagen_base64.replace('data:image/png;base64,', '')
            imagen_bytes = base64.b64decode(imagen_base64)
            
            # Guardar imagen en archivo temporal
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
                f.write(imagen_bytes)
                imagen_path = f.name
                print(f"Imagen guardada en: {imagen_path}")
        except Exception as e:
            print(f"Error al procesar la imagen: {e}")
    
    # Crear buffer para el PDF
    buffer = io.BytesIO()
    c = pdfcanvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    
    margin = 72
    y_pos = height - margin
    
    # ============================================
    # 1. TITULO Y ENCABEZADO
    # ============================================
    c.setFont("Helvetica-Bold", 22)
    c.drawString(margin, y_pos, "Salud & Sonrisa")
    y_pos -= 30
    
    c.setFont("Helvetica", 14)
    c.drawString(margin, y_pos, "Consultorio Odontologico")
    y_pos -= 20
    
    c.line(margin, y_pos, width - margin, y_pos)
    y_pos -= 30
    
    # ============================================
    # 2. INFORMACION DEL PERSONAL Y PACIENTE
    # ============================================
    c.setFont("Helvetica", 11)
    odontologo_nombre = request.user.get_full_name() or request.user.username
    c.drawString(margin, y_pos, f"Odontologo (Doctor): {odontologo_nombre}")
    y_pos -= 18
    
    recepcionista = "No registrado"
    try:
        from usuarios.models import Rol
        recepcionistas = Rol.objects.filter(rol='RECEP')
        if recepcionistas.exists():
            recepcionista = recepcionistas.first().usuario.get_full_name() or recepcionistas.first().usuario.username
    except:
        pass
    c.drawString(margin, y_pos, f"Recepcionista: {recepcionista}")
    y_pos -= 18
    
    c.drawString(margin, y_pos, f"Paciente: {paciente.nombre_completo} - CI: {paciente.ci}")
    y_pos -= 18
    
    # ============================================
    # 3. INFORMACION DEL TRATAMIENTO
    # ============================================
    c.setFont("Helvetica-Bold", 12)
    nombre_tratamiento = odontograma.nombre_tratamiento or "Sin nombre"
    monto_total = float(odontograma.monto_total) if odontograma.monto_total else 0
    c.drawString(margin, y_pos, f"Tratamiento: {nombre_tratamiento}     Costo: {monto_total:.2f} Bs.")
    y_pos -= 30
    
    # ============================================
    # 4. IMAGEN DEL ODONTOGRAMA
    # ============================================
    if imagen_path and os.path.exists(imagen_path):
        try:
            img_width = 8 * inch
            img_height = 5 * inch
            
            c.drawImage(imagen_path, 10, y_pos - img_height, width=img_width, height=img_height)
            y_pos -= img_height + 100  # ← ESPACIO MODERADO
            
            # Eliminar archivo temporal
            try:
                os.unlink(imagen_path)
                print(f"Archivo temporal eliminado: {imagen_path}")
            except:
                pass
        except Exception as e:
            print(f"Error al agregar imagen: {e}")
            c.setFont("Helvetica", 10)
            c.drawString(10, y_pos, f"(Error al cargar la imagen: {str(e)[:50]})")
            y_pos -= 20
    else:
        c.setFont("Helvetica", 10)
        c.drawString(10, y_pos, "(No se recibió la imagen del odontograma)")
        y_pos -= 20
    
    # ============================================
    # 5. LEYENDA DE COLORES (EN LA MISMA PÁGINA)
    # ============================================
    c.setFont("Helvetica-Bold", 12)
    c.drawString(margin, y_pos, "Leyenda de colores:")
    y_pos -= 20
    
    # Colores para la leyenda
    colores_leyenda = [
        ("Sano", reportlab_colors.green),
        ("Caries", reportlab_colors.red),
        ("Obturado", reportlab_colors.blue),
        ("Ausente", reportlab_colors.grey),
        ("Endodoncia", reportlab_colors.orange),
        ("Corona", reportlab_colors.purple),
        ("Fractura", reportlab_colors.darkred),
    ]
    
    # Dibujar cuadrados de color horizontalmente
    x_pos = margin
    y_pos_leyenda = y_pos
    
    for nombre, color in colores_leyenda:
        # Dibujar cuadrado de color
        c.setFillColor(color)
        c.rect(x_pos, y_pos_leyenda - 8, 12, 12, fill=1, stroke=0)
        c.setFillColor(reportlab_colors.black)
        
        # Escribir nombre al lado
        c.setFont("Helvetica", 9)
        c.drawString(x_pos + 16, y_pos_leyenda - 2, nombre)
        
        x_pos += 70  # Espacio entre cada elemento
    
    y_pos -= 30
    
    # ============================================
    # 6. PIE DE PAGINA (EN LA MISMA PÁGINA)
    # ============================================
    y_pos -= 10
    if y_pos < 50:
        c.showPage()
        y_pos = height - margin
    
    c.setFont("Helvetica", 9)
    c.drawString(margin, y_pos, f"Reporte generado el {datetime.now().strftime('%d/%m/%Y %H:%M')} - Consultorio Salud & Sonrisa")
    
    # Guardar el PDF
    c.save()
    buffer.seek(0)
    
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="odontograma_{paciente.nombre_completo}_{odontograma.id}.pdf"'
    return response