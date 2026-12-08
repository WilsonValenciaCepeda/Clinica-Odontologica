from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse, HttpResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from pacientes.models import Paciente
from odontograma.models import Odontograma
from usuarios.decorators import rol_required
from .models import Pago
from decimal import Decimal
import qrcode
from io import BytesIO
import socket
from datetime import datetime
import io
import base64
import tempfile
import os
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch
from reportlab.lib.colors import Color

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors
    from reportlab.lib.units import inch
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False

@login_required
@rol_required(['ADMIN', 'RECEP'])
def registrar_pago(request, paciente_id, tratamiento_id=None):
    paciente = get_object_or_404(Paciente, id=paciente_id)
    
    if tratamiento_id:
        tratamiento = get_object_or_404(Odontograma, id=tratamiento_id, paciente=paciente)
    else:
        tratamiento = Odontograma.objects.filter(paciente=paciente, pagado=False).first()
        if not tratamiento:
            tratamiento = Odontograma.objects.filter(paciente=paciente).first()
    
    if not tratamiento:
        return render(request, 'facturacion/registrar_pago.html', {
            'paciente': paciente,
            'monto_total': 0,
            'deuda_restante': 0,
            'total_abonado': 0,
            'tratamiento': None,
            'tratamiento_id': None,
            'error': 'Este paciente no tiene tratamientos registrados.'
        })
    
    monto_total = float(tratamiento.monto_total) if tratamiento.monto_total else 0
    
    pagos = Pago.objects.filter(paciente=paciente, tratamiento=tratamiento).order_by('-fecha_pago')
    total_pagado = sum(float(p.monto_pagado) for p in pagos) if pagos.exists() else 0
    deuda_restante = max(0, monto_total - total_pagado)
    total_abonado = monto_total - deuda_restante
    
    return render(request, 'facturacion/registrar_pago.html', {
        'paciente': paciente,
        'monto_total': monto_total,
        'deuda_restante': deuda_restante,
        'total_abonado': total_abonado,
        'tratamiento': tratamiento,
        'tratamiento_id': tratamiento.id,
        'pagos': pagos
    })

@login_required
def ver_deuda(request, paciente_id):
    paciente = get_object_or_404(Paciente, id=paciente_id)
    
    tratamientos = Odontograma.objects.filter(paciente=paciente)
    
    monto_total = 0
    deuda_restante = 0
    total_abonado = 0
    
    if tratamientos.exists():
        for t in tratamientos:
            monto_total += float(t.monto_total)
            pagos = Pago.objects.filter(paciente=paciente, tratamiento=t)
            total_pagado = sum(float(p.monto_pagado) for p in pagos) if pagos.exists() else 0
            deuda_restante += max(0, float(t.monto_total) - total_pagado)
        total_abonado = monto_total - deuda_restante
    
    return render(request, 'facturacion/deuda.html', {
        'paciente': paciente,
        'monto_total': monto_total,
        'deuda_restante': deuda_restante,
        'total_abonado': total_abonado
    })

@login_required
def historial_pagos(request, paciente_id):
    paciente = get_object_or_404(Paciente, id=paciente_id)
    return render(request, 'facturacion/historial.html', {'paciente': paciente})

@login_required
@rol_required(['ADMIN', 'RECEP'])
def registrar_pago_api(request, paciente_id, tratamiento_id=None):
    if request.method != 'POST':
        return JsonResponse({'error': 'Método no permitido'}, status=405)
    
    paciente = get_object_or_404(Paciente, id=paciente_id)
    
    if tratamiento_id:
        tratamiento = get_object_or_404(Odontograma, id=tratamiento_id, paciente=paciente)
    else:
        tratamiento = Odontograma.objects.filter(paciente=paciente, pagado=False).first()
        if not tratamiento:
            tratamiento = Odontograma.objects.filter(paciente=paciente).first()
    
    if not tratamiento:
        return JsonResponse({'error': 'No hay tratamientos para este paciente'}, status=400)
    
    monto_total = float(tratamiento.monto_total) if tratamiento.monto_total else 0
    
    if monto_total <= 0:
        return JsonResponse({'error': 'Este tratamiento no tiene un monto registrado'}, status=400)
    
    try:
        monto = float(request.POST.get('monto_pagado', 0))
    except (ValueError, TypeError):
        return JsonResponse({'error': 'Monto inválido'}, status=400)
    
    metodo = request.POST.get('metodo_pago', 'EFECTIVO')
    observaciones = request.POST.get('observaciones', '')
    
    if monto <= 0:
        return JsonResponse({'error': 'El monto debe ser mayor a 0'}, status=400)
    
    pagos = Pago.objects.filter(paciente=paciente, tratamiento=tratamiento)
    total_pagado = sum(float(p.monto_pagado) for p in pagos) if pagos.exists() else 0
    deuda_actual = max(0, monto_total - total_pagado)
    
    if monto > deuda_actual:
        return JsonResponse({
            'error': f'El abono no puede ser mayor a la deuda restante ({deuda_actual:.2f} Bs.)'
        }, status=400)
    
    nueva_deuda = deuda_actual - monto
    
    pago = Pago.objects.create(
        paciente=paciente,
        tratamiento=tratamiento,
        monto_pagado=Decimal(str(monto)),
        deuda_restante=Decimal(str(nueva_deuda)),
        metodo_pago=metodo,
        observaciones=observaciones,
        registrado_por=request.user.get_full_name() or request.user.username
    )
    
    if nueva_deuda <= 0:
        tratamiento.pagado = True
        tratamiento.save()
    
    return JsonResponse({
        'success': True,
        'pago_id': pago.id,
        'deuda_restante': nueva_deuda,
        'pagado_completo': nueva_deuda <= 0
    })

@login_required
def deuda_api(request, paciente_id):
    paciente = get_object_or_404(Paciente, id=paciente_id)
    
    tratamientos = Odontograma.objects.filter(paciente=paciente)
    deuda_total = 0
    
    for t in tratamientos:
        pagos = Pago.objects.filter(paciente=paciente, tratamiento=t)
        total_pagado = sum(float(p.monto_pagado) for p in pagos) if pagos.exists() else 0
        deuda_total += max(0, float(t.monto_total) - total_pagado)
    
    return JsonResponse({
        'paciente': paciente.nombre_completo,
        'deuda': deuda_total,
        'tiene_deuda': deuda_total > 0
    })

@login_required
def deuda_tratamiento_api(request, paciente_id, tratamiento_id):
    paciente = get_object_or_404(Paciente, id=paciente_id)
    tratamiento = get_object_or_404(Odontograma, id=tratamiento_id, paciente=paciente)
    
    pagos = Pago.objects.filter(paciente=paciente, tratamiento=tratamiento)
    total_pagado = sum(float(p.monto_pagado) for p in pagos) if pagos.exists() else 0
    deuda = max(0, float(tratamiento.monto_total) - total_pagado)
    
    return JsonResponse({
        'paciente': paciente.nombre_completo,
        'tratamiento': tratamiento.nombre_tratamiento or 'Sin nombre',
        'monto_total': float(tratamiento.monto_total),
        'total_pagado': total_pagado,
        'deuda': deuda,
        'pagado': deuda <= 0
    })

@login_required
def historial_pagos_api(request, paciente_id):
    paciente = get_object_or_404(Paciente, id=paciente_id)
    pagos = Pago.objects.filter(paciente=paciente).order_by('-fecha_pago')
    
    data = []
    for pago in pagos:
        data.append({
            'fecha': pago.fecha_pago.strftime('%d/%m/%Y %H:%M'),
            'monto': str(pago.monto_pagado),
            'deuda_restante': str(pago.deuda_restante),
            'metodo': pago.get_metodo_pago_display(),
            'observaciones': pago.observaciones or '',
            'registrado_por': pago.registrado_por,
            'tratamiento': str(pago.tratamiento) if pago.tratamiento else 'Sin tratamiento'
        })
    
    return JsonResponse({'historial': data})

@login_required
def odontograma_api_por_id(request, odontograma_id):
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
def generar_qr_pago(request, tratamiento_id):
    tratamiento = get_object_or_404(Odontograma, id=tratamiento_id)
    
    base_url = "https://playset-swept-repacking.ngrok-free.dev"
    url_pago = f"{base_url}/facturacion/publico/pagar/{tratamiento.paciente.id}/{tratamiento.id}/"
    
    print(f"QR URL: {url_pago}")
    
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(url_pago)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="black", back_color="white")
    
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)
    
    return HttpResponse(buffer, content_type="image/png")

@login_required
def ver_odontograma_por_id(request, odontograma_id):
    odontograma = get_object_or_404(Odontograma, id=odontograma_id)
    paciente = odontograma.paciente
    
    return render(request, 'odontograma/ver.html', {
        'paciente': paciente,
        'odontograma': odontograma,
        'solo_lectura': False,
        'es_nuevo': False,
        'es_edicion': True,
        'odontograma_id': odontograma.id
    })

def pago_publico(request, paciente_id, tratamiento_id):
    tratamiento = get_object_or_404(Odontograma, id=tratamiento_id, paciente_id=paciente_id)
    paciente = tratamiento.paciente
    
    pagos = Pago.objects.filter(paciente=paciente, tratamiento=tratamiento)
    total_pagado = sum(float(p.monto_pagado) for p in pagos) if pagos.exists() else 0
    deuda_restante = max(0, float(tratamiento.monto_total) - total_pagado)
    monto_total = float(tratamiento.monto_total)
    total_abonado = monto_total - deuda_restante
    
    return render(request, 'facturacion/pago_publico.html', {
        'paciente': paciente,
        'tratamiento': tratamiento,
        'monto_total': monto_total,
        'deuda_restante': deuda_restante,
        'total_abonado': total_abonado,
        'pagado_completo': deuda_restante <= 0
    })

@csrf_exempt
def pago_publico_api(request, paciente_id, tratamiento_id):
    if request.method != 'POST':
        return JsonResponse({'error': 'Método no permitido'}, status=405)
    
    try:
        tratamiento = get_object_or_404(Odontograma, id=tratamiento_id, paciente_id=paciente_id)
        paciente = tratamiento.paciente
        
        pagos = Pago.objects.filter(paciente=paciente, tratamiento=tratamiento)
        total_pagado = sum(float(p.monto_pagado) for p in pagos) if pagos.exists() else 0
        deuda_actual = max(0, float(tratamiento.monto_total) - total_pagado)
        
        monto = float(request.POST.get('monto_pagado', 0))
        
        if monto <= 0:
            return JsonResponse({'error': 'El monto debe ser mayor a 0'}, status=400)
        
        if monto > deuda_actual:
            return JsonResponse({
                'error': f'El abono no puede ser mayor a la deuda restante ({deuda_actual:.2f} Bs.)'
            }, status=400)
        
        nueva_deuda = deuda_actual - monto
        
        pago = Pago.objects.create(
            paciente=paciente,
            tratamiento=tratamiento,
            monto_pagado=Decimal(str(monto)),
            deuda_restante=Decimal(str(nueva_deuda)),
            metodo_pago='QR',
            observaciones=f'Pago desde QR - {request.META.get("REMOTE_ADDR", "desconocido")}',
            registrado_por='Cliente QR'
        )
        
        if nueva_deuda <= 0:
            tratamiento.pagado = True
            tratamiento.save()
        
        return JsonResponse({
            'success': True,
            'pago_id': pago.id,
            'deuda_restante': nueva_deuda,
            'pagado_completo': nueva_deuda <= 0
        })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@login_required
@rol_required(['ADMIN', 'ODONTO'])
def eliminar_odontograma(request, odontograma_id):
    if request.method != 'POST':
        return JsonResponse({'error': 'Método no permitido'}, status=405)
    
    try:
        odontograma = get_object_or_404(Odontograma, id=odontograma_id)
        paciente_id = odontograma.paciente.id
        odontograma.delete()
        
        return JsonResponse({'success': True, 'paciente_id': paciente_id})
    
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@login_required
def exportar_odontograma_pdf(request, odontograma_id):
    try:
        from reportlab.pdfgen import canvas
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import inch
        import io
        import base64
        from PIL import Image as PILImage
    except ImportError as e:
        return HttpResponse(f'Error: Falta librería - {str(e)}. Ejecuta: pip install reportlab Pillow', status=500)
    
    try:
        odontograma = get_object_or_404(Odontograma, id=odontograma_id)
        paciente = odontograma.paciente
    except Exception as e:
        return HttpResponse(f'Error: {str(e)}', status=404)
    
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    
    margin = 72
    y_pos = height - margin

    c.setFont("Helvetica-Bold", 22)
    c.drawString(margin, y_pos, "Salud & Sonrisa")
    y_pos -= 30
    
    c.setFont("Helvetica", 14)
    c.drawString(margin, y_pos, "Consultorio Odontologico")
    y_pos -= 20
    
    c.line(margin, y_pos, width - margin, y_pos)
    y_pos -= 30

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

    c.setFont("Helvetica-Bold", 12)
    nombre_tratamiento = odontograma.nombre_tratamiento or "Sin nombre"
    monto_total = float(odontograma.monto_total) if odontograma.monto_total else 0
    c.drawString(margin, y_pos, f"Tratamiento: {nombre_tratamiento}     Costo: {monto_total:.2f} Bs.")
    y_pos -= 30

    imagen_base64 = request.POST.get('imagen', '')
    
    if imagen_base64 and imagen_base64.startswith('data:image/png;base64,'):
        try:
            imagen_base64 = imagen_base64.replace('data:image/png;base64,', '')
            imagen_bytes = base64.b64decode(imagen_base64)
            
            from io import BytesIO
            img_buffer = BytesIO(imagen_bytes)
            
            try:
                from PIL import Image as PILImage
                pil_img = PILImage.open(img_buffer)
                img_buffer.seek(0)
                
                img_width = 6 * inch
                img_height = 3.5 * inch
                
                c.drawImage(img_buffer, margin, y_pos - img_height, width=img_width, height=img_height)
                y_pos -= img_height + 20
                
            except Exception as e:
                print(f"Error al validar imagen: {e}")
                c.setFont("Helvetica", 10)
                c.drawString(margin, y_pos, "(Error: La imagen del odontograma no es válida)")
                y_pos -= 20
            
        except Exception as e:
            print(f"Error al procesar imagen: {e}")
            c.setFont("Helvetica", 10)
            c.drawString(margin, y_pos, f"(Error al cargar la imagen del odontograma)")
            y_pos -= 20
    else:
        c.setFont("Helvetica", 10)
        c.drawString(margin, y_pos, "(No se recibió la imagen del odontograma)")
        y_pos -= 20

    if y_pos < 100:
        c.showPage()
        y_pos = height - margin
        
        c.setFont("Helvetica-Bold", 14)
        c.drawString(margin, y_pos, "Leyenda de colores (continuación)")
        y_pos -= 30
    else:
        c.setFont("Helvetica-Bold", 11)
        c.drawString(margin, y_pos, "Leyenda de colores:")
        y_pos -= 16
    
    c.setFont("Helvetica", 10)
    colores = [
        "Sano: Verde",
        "Caries: Rojo",
        "Obturado: Azul",
        "Ausente: Gris",
        "Endodoncia: Naranja",
        "Corona: Morado",
        "Fractura: Rojo Oscuro"
    ]
    
    for color in colores:
        c.drawString(margin + 20, y_pos, f"- {color}")
        y_pos -= 14

    y_pos -= 10
    if y_pos < 50:
        c.showPage()
        y_pos = height - margin
    
    c.setFont("Helvetica", 9)
    c.drawString(margin, y_pos, f"Reporte generado el {datetime.now().strftime('%d/%m/%Y %H:%M')} - Consultorio Salud & Sonrisa")
    
    c.save()
    buffer.seek(0)
    
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="odontograma_{paciente.nombre_completo}_{odontograma.id}.pdf"'
    return response

@login_required
def generar_factura_pdf(request, pago_id):
    from reportlab.lib.units import mm
    from reportlab.lib import colors
    
    pago = get_object_or_404(Pago, id=pago_id)
    paciente = pago.paciente
    tratamiento = pago.tratamiento
    
    buffer = BytesIO()
    
    ancho, alto = 100*mm, 150*mm
    p = canvas.Canvas(buffer, pagesize=(ancho, alto))
    width, height = ancho, alto
    
    logo_path = os.path.join('usuarios', 'static', 'usuarios', 'logo.png')
    
    if os.path.exists(logo_path):
        p.saveState()
        p.setFillAlpha(0.15)
        tamano_logo = 95 * mm 
        x_centro = (width / 2) - (tamano_logo / 2)
        y_centro = (height / 2) - (tamano_logo / 2)
        p.drawImage(logo_path, x_centro, y_centro, width=tamano_logo, height=tamano_logo, mask='auto')
        p.restoreState()

    if os.path.exists(logo_path):
        p.drawImage(logo_path, 10*mm, height - 25*mm, width=15*mm, height=15*mm, mask='auto')
    
    p.setFont("Helvetica-Bold", 12)
    p.drawString(28*mm, height - 12*mm, "CLÍNICA ODONTOLÓGICA")
    p.setFont("Helvetica-Bold", 11)
    p.drawString(28*mm, height - 19*mm, "        SALUD Y SONRISA")
    
    p.setStrokeColorRGB(0.1, 0.3, 0.4)
    p.setLineWidth(1.5)
    p.line(10*mm, height - 28*mm, width - 10*mm, height - 28*mm)

    p.setFont("Helvetica", 9)
    p.setFillColorRGB(0.3, 0.3, 0.3)
    fecha_str = pago.fecha_pago.strftime('%d de %B, %Y')
    hora_str = pago.fecha_pago.strftime('%H:%M')
    p.drawRightString(width - 10*mm, height - 35*mm, fecha_str)
    p.setFont("Helvetica", 8)
    p.drawRightString(width - 10*mm, height - 40*mm, f"Hora: {hora_str}")
    
    p.setFont("Helvetica-Bold", 9)
    p.setFillColorRGB(0, 0, 0)
    p.drawString(10*mm, height - 35*mm, f"Nro. Recibo: {pago.id:05d}")

    p.setFont("Helvetica-Bold", 10)
    p.drawString(10*mm, height - 44*mm, f"Odontólogo: Dr. {tratamiento.odontologo}")
    
    p.setFont("Helvetica-Bold", 10)
    p.drawString(10*mm, height - 52*mm, f"Paciente: {paciente.nombre_completo}")
    
    p.setFont("Helvetica-Bold", 10)
    p.drawString(10*mm, height - 58*mm, f"CI: {paciente.ci}")

    p.setFillColorRGB(0.95, 0.95, 0.95)
    p.rect(10*mm, height - 70*mm, width - 20*mm, 8*mm, fill=1, stroke=0)
    p.setFillColorRGB(0, 0, 0)
    p.setFont("Helvetica-Bold", 9)
    p.drawString(12*mm, height - 67.5*mm, "Tratamiento")
    p.drawRightString(width - 12*mm, height - 67.5*mm, "Monto Total")
    
    p.setFont("Helvetica", 9)
    p.drawString(12*mm, height - 78*mm, f"- {tratamiento.nombre_tratamiento}")
    p.drawRightString(width - 12*mm, height - 78*mm, f"{tratamiento.monto_total:.2f} Bs")

    p.setFillColorRGB(0.1, 0.3, 0.4)
    p.rect(10*mm, height - 102*mm, width - 20*mm, 10*mm, fill=1, stroke=0)
    p.setFillColorRGB(1, 1, 1)
    p.setFont("Helvetica-Bold", 12)
    p.drawString(12*mm, height - 99*mm, "Total Pagado:")
    p.drawRightString(width - 12*mm, height - 99*mm, f"{pago.monto_pagado:.2f} Bs")

    p.setFillColorRGB(0.8, 0.2, 0.2)
    p.rect(10*mm, height - 116*mm, width - 20*mm, 10*mm, fill=1, stroke=0)
    p.setFillColorRGB(1, 1, 1)
    p.setFont("Helvetica-Bold", 12)
    p.drawString(12*mm, height - 113*mm, "Deuda Pendiente:")
    p.drawRightString(width - 12*mm, height - 113*mm, f"{pago.deuda_restante:.2f} Bs")

    p.setFillColorRGB(0, 0, 0)
    p.setFont("Helvetica-Oblique", 9)
    p.drawRightString(width - 53*mm, height - 129*mm, "¡Gracias por su confianza!")
    p.setFont("Helvetica-Oblique", 10)
    p.drawRightString(width - 64*mm, height - 136*mm, "Salud & Sonrisa")

    p.saveState()
    p.translate(width - 25*mm, 20*mm)
    p.rotate(25)
    p.setStrokeColorRGB(0.6, 0.2, 0.2)
    p.setFillColorRGB(0.6, 0.2, 0.2)
    p.setLineWidth(1.5)
    p.rect(-18*mm, -5*mm, 36*mm, 10*mm, fill=0, stroke=1)
    p.setFont("Helvetica-Bold", 12)
    p.drawCentredString(0, -1.5*mm, "PAGADO")
    p.restoreState()

    p.showPage()
    p.save()
    buffer.seek(0)
    
    return HttpResponse(buffer, content_type='application/pdf')