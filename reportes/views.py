from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from pacientes.models import Paciente
from odontograma.models import Odontograma
from facturacion.models import Pago
from datetime import datetime, timedelta, date
import calendar
from django.http import HttpResponse
from django.template.loader import get_template
from django.db.models import Sum, Count, Q
from decimal import Decimal
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch
from io import BytesIO

MESES_ESPANOL = {
    1: 'Enero', 2: 'Febrero', 3: 'Marzo', 4: 'Abril',
    5: 'Mayo', 6: 'Junio', 7: 'Julio', 8: 'Agosto',
    9: 'Septiembre', 10: 'Octubre', 11: 'Noviembre', 12: 'Diciembre'
}

@login_required
def index(request):
    total_pacientes = Paciente.objects.filter(activo=True).count()
    total_ingresos = Pago.objects.aggregate(total=Sum('monto_pagado'))['total'] or 0
    
    tratamientos = Odontograma.objects.filter(pagado=False)
    total_deuda = 0
    for t in tratamientos:
        pagos = Pago.objects.filter(tratamiento=t)
        total_pagado = sum(float(p.monto_pagado) for p in pagos) if pagos.exists() else 0
        deuda = max(0, float(t.monto_total) - total_pagado)
        total_deuda += deuda
    
    context = {
        'total_pacientes': total_pacientes,
        'total_ingresos': total_ingresos,
        'total_deuda': total_deuda,
    }
    return render(request, 'reportes/index.html', context)

@login_required
def reporte_diario(request):
    fecha = request.GET.get('fecha')
    if fecha:
        try:
            fecha_obj = datetime.strptime(fecha, '%Y-%m-%d').date()
        except ValueError:
            fecha_obj = date.today()
    else:
        fecha_obj = date.today()
    
    fecha_anterior = fecha_obj - timedelta(days=1)
    fecha_siguiente = fecha_obj + timedelta(days=1)
    
    tratamientos_dia = Odontograma.objects.filter(fecha_consulta__date=fecha_obj)
    pagos_dia = Pago.objects.filter(fecha_pago__date=fecha_obj)
    
    pacientes_data = []
    total_general_dia = 0
    total_deuda_dia = 0
    
    for tratamiento in tratamientos_dia:
        pagos_tratamiento = Pago.objects.filter(tratamiento=tratamiento)
        total_pagado = sum(float(p.monto_pagado) for p in pagos_tratamiento) if pagos_tratamiento.exists() else 0
        deuda = max(0, float(tratamiento.monto_total) - total_pagado)
        
        pacientes_data.append({
            'paciente': tratamiento.paciente,
            'odontologo': tratamiento.odontologo,
            'monto_total': float(tratamiento.monto_total),
            'deuda': deuda,
        })
        
        total_general_dia += float(tratamiento.monto_total)
        total_deuda_dia += deuda
    
    total_pacientes_dia = len(pacientes_data)
    total_ingresos_dia = sum(float(p.monto_pagado) for p in pagos_dia) if pagos_dia.exists() else 0
    
    nombre_mes = MESES_ESPANOL.get(fecha_obj.month, '')
    
    context = {
        'fecha': fecha_obj,
        'fecha_anterior': fecha_anterior,
        'fecha_siguiente': fecha_siguiente,
        'pacientes_data': pacientes_data,
        'total_pacientes_dia': total_pacientes_dia,
        'total_ingresos_dia': total_ingresos_dia,
        'total_general_dia': total_general_dia,
        'total_deuda_dia': total_deuda_dia,
        'mes_actual': f"{nombre_mes} {fecha_obj.year}",
    }
    
    return render(request, 'reportes/reporte_diario.html', context)

@login_required
def reporte_mensual(request):
    mes = request.GET.get('mes')
    ano = request.GET.get('ano')
    
    hoy = date.today()
    if mes and ano:
        try:
            mes_obj = int(mes)
            ano_obj = int(ano)
            fecha_obj = date(ano_obj, mes_obj, 1)
        except ValueError:
            fecha_obj = date(hoy.year, hoy.month, 1)
    else:
        fecha_obj = date(hoy.year, hoy.month, 1)
    
    nombres_meses = [{'numero': k, 'nombre': v} for k, v in MESES_ESPANOL.items()]
    ano_actual = hoy.year
    anos_disponibles = list(range(2020, ano_actual + 2))
    dias_mes = calendar.monthrange(fecha_obj.year, fecha_obj.month)[1]
    data_mensual = []
    
    pacientes_mes = Paciente.objects.filter(
        fecha_registro__year=fecha_obj.year,
        fecha_registro__month=fecha_obj.month
    )
    total_pacientes_mes = pacientes_mes.count()
    
    for dia in range(1, dias_mes + 1):
        fecha_dia = date(fecha_obj.year, fecha_obj.month, dia)
        tratamientos_dia = Odontograma.objects.filter(fecha_consulta__date=fecha_dia)
        total_dia = sum(float(t.monto_total) for t in tratamientos_dia) if tratamientos_dia.exists() else 0
        
        data_mensual.append({
            'dia': dia,
            'fecha': fecha_dia,
            'total': total_dia,
        })
    
    tratamientos_mes = Odontograma.objects.filter(
        fecha_consulta__year=fecha_obj.year,
        fecha_consulta__month=fecha_obj.month
    )
    total_mes = sum(float(t.monto_total) for t in tratamientos_mes) if tratamientos_mes.exists() else 0
    
    nombre_mes_actual = MESES_ESPANOL.get(fecha_obj.month, '')
    
    context = {
        'mes': fecha_obj.month,
        'ano': fecha_obj.year,
        'nombre_mes': f"{nombre_mes_actual} {fecha_obj.year}",
        'data_mensual': data_mensual,
        'total_mes': total_mes,
        'dias_mes': dias_mes,
        'total_pacientes_mes': total_pacientes_mes,
        'fecha_str': f"{fecha_obj.year}-{fecha_obj.month:02d}",
        'meses': nombres_meses,
        'anos_disponibles': anos_disponibles,
    }
    
    return render(request, 'reportes/reporte_mensual.html', context)

@login_required
def reporte_anual(request):
    ano = request.GET.get('ano')
    
    hoy = date.today()
    if ano:
        try:
            ano_obj = int(ano)
        except ValueError:
            ano_obj = hoy.year
    else:
        ano_obj = hoy.year
    
    pacientes_ano = Paciente.objects.filter(fecha_registro__year=ano_obj)
    total_pacientes_ano = pacientes_ano.count()
    
    data_anual = []
    for mes in range(1, 13):
        tratamientos_mes = Odontograma.objects.filter(
            fecha_consulta__year=ano_obj,
            fecha_consulta__month=mes
        )
        total_mes = sum(float(t.monto_total) for t in tratamientos_mes) if tratamientos_mes.exists() else 0
        
        data_anual.append({
            'mes': mes,
            'nombre_mes': MESES_ESPANOL.get(mes, ''),
            'total': total_mes,
        })
    
    tratamientos_ano = Odontograma.objects.filter(fecha_consulta__year=ano_obj)
    total_ano = sum(float(t.monto_total) for t in tratamientos_ano) if tratamientos_ano.exists() else 0
    anos_disponibles = list(range(2020, hoy.year + 2))
    
    context = {
        'ano': ano_obj,
        'data_anual': data_anual,
        'total_ano': total_ano,
        'total_pacientes_ano': total_pacientes_ano,
        'anos_disponibles': anos_disponibles,
    }
    
    return render(request, 'reportes/reporte_anual.html', context)

@login_required
def exportar_pdf(request, tipo, fecha):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, 
                           rightMargin=72, leftMargin=72, 
                           topMargin=72, bottomMargin=72)
    
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Title'],
        fontSize=24,
        textColor=colors.HexColor('#1a5276'),
        alignment=1,
        spaceAfter=20
    )
    
    subtitle_style = ParagraphStyle(
        'SubTitle',
        parent=styles['Normal'],
        fontSize=14,
        textColor=colors.HexColor('#154360'),
        alignment=1,
        spaceAfter=15
    )
    
    elementos = []
    
    elementos.append(Paragraph("🦷 SGO | Salud & Sonrisa", title_style))
    elementos.append(Paragraph("Sistema de Gestión Odontológica", subtitle_style))
    elementos.append(Paragraph(f"Reporte {tipo.capitalize()}", subtitle_style))
    elementos.append(Paragraph("<hr color='#1a5276' width='100%'>", styles['Normal']))
    elementos.append(Spacer(1, 0.2*inch))
    
    if tipo == 'diario':
        try:
            fecha_obj = datetime.strptime(fecha, '%Y-%m-%d').date()
        except ValueError:
            fecha_obj = date.today()
        
        elementos.append(Paragraph(f"<b>Fecha:</b> {fecha_obj.strftime('%d/%m/%Y')}", styles['Normal']))
        elementos.append(Spacer(1, 0.2*inch))
        
        tratamientos = Odontograma.objects.filter(fecha_consulta__date=fecha_obj)
        
        data_tabla = [['#', 'Paciente', 'Odontólogo', 'Monto Total', 'Deuda Pendiente']]
        total_general = 0
        total_deuda = 0
        
        for idx, t in enumerate(tratamientos, 1):
            pagos = Pago.objects.filter(tratamiento=t)
            total_pagado = sum(float(p.monto_pagado) for p in pagos) if pagos.exists() else 0
            deuda = max(0, float(t.monto_total) - total_pagado)
            data_tabla.append([
                str(idx),
                t.paciente.nombre_completo,
                t.odontologo,
                f"{t.monto_total:.2f} Bs.",
                f"{deuda:.2f} Bs."
            ])
            total_general += float(t.monto_total)
            total_deuda += deuda
        
        data_tabla.append(['', '', 'TOTAL GENERAL:', f"{total_general:.2f} Bs.", f"{total_deuda:.2f} Bs."])
        
        tabla = Table(data_tabla, colWidths=[0.5*inch, 2*inch, 1.5*inch, 1.2*inch, 1.2*inch])
        tabla.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a5276')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, -1), (-1, -1), colors.lightgrey),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('GRID', (0, 0), (-1, -2), 1, colors.black),
            ('BOX', (0, 0), (-1, -1), 1, colors.black),
        ]))
        elementos.append(tabla)
    
    elif tipo == 'mensual':
        try:
            fecha_obj = datetime.strptime(fecha, '%Y-%m').date()
        except ValueError:
            fecha_obj = date.today()
        
        nombre_mes_pdf = MESES_ESPANOL.get(fecha_obj.month, '')
        
        elementos.append(Paragraph(f"<b>Mes:</b> {nombre_mes_pdf} {fecha_obj.year}", styles['Normal']))
        elementos.append(Spacer(1, 0.2*inch))
        
        data_tabla = [['Día', 'Fecha', 'Total']]
        total_mes = 0
        
        dias_mes = calendar.monthrange(fecha_obj.year, fecha_obj.month)[1]
        for dia in range(1, dias_mes + 1):
            fecha_dia = date(fecha_obj.year, fecha_obj.month, dia)
            pagos_dia = Pago.objects.filter(fecha_pago__date=fecha_dia)
            total_dia = sum(float(p.monto_pagado) for p in pagos_dia) if pagos_dia.exists() else 0
            data_tabla.append([str(dia), fecha_dia.strftime('%d/%m/%Y'), f"{total_dia:.2f} Bs."])
            total_mes += total_dia
        
        data_tabla.append(['', 'TOTAL MES:', f"{total_mes:.2f} Bs."])
        
        tabla = Table(data_tabla, colWidths=[0.8*inch, 1.5*inch, 1.5*inch])
        tabla.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a5276')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, -1), (-1, -1), colors.lightgrey),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('GRID', (0, 0), (-1, -2), 1, colors.black),
            ('BOX', (0, 0), (-1, -1), 1, colors.black),
        ]))
        elementos.append(tabla)
    
    elif tipo == 'anual':
        try:
            ano_obj = int(fecha)
        except ValueError:
            ano_obj = date.today().year
        
        elementos.append(Paragraph(f"<b>Año:</b> {ano_obj}", styles['Normal']))
        elementos.append(Spacer(1, 0.2*inch))
        
        data_tabla = [['Mes', 'Total']]
        total_ano = 0
        
        for mes in range(1, 13):
            pagos_mes = Pago.objects.filter(fecha_pago__year=ano_obj, fecha_pago__month=mes)
            total_mes = sum(float(p.monto_pagado) for p in pagos_mes) if pagos_mes.exists() else 0
            nombre_mes_pdf = MESES_ESPANOL.get(mes, '')
            data_tabla.append([nombre_mes_pdf, f"{total_mes:.2f} Bs."])
            total_ano += total_mes
        
        data_tabla.append(['TOTAL AÑO:', f"{total_ano:.2f} Bs."])
        
        tabla = Table(data_tabla, colWidths=[2.5*inch, 2*inch])
        tabla.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a5276')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, -1), (-1, -1), colors.lightgrey),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('GRID', (0, 0), (-1, -2), 1, colors.black),
            ('BOX', (0, 0), (-1, -1), 1, colors.black),
        ]))
        elementos.append(tabla)
    
    elementos.append(Spacer(1, 0.5*inch))
    elementos.append(Paragraph("<hr color='#1a5276' width='50%' align='center'>", styles['Normal']))
    elementos.append(Paragraph(
        f"<i>Reporte generado el {datetime.now().strftime('%d/%m/%Y %H:%M')} - Consultorio Salud & Sonrisa</i>",
        ParagraphStyle('Footer', parent=styles['Normal'], fontSize=9, textColor=colors.grey, alignment=1)
    ))
    
    doc.build(elementos)
    buffer.seek(0)
    
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="reporte_{tipo}_{fecha}.pdf"'
    return response