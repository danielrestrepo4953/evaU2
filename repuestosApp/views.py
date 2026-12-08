from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.db.models import ProtectedError, RestrictedError
from django.shortcuts import get_object_or_404, redirect, render

from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill

from repuestosApp.models import repuestos, descripcion
from .forms import RepuestoForm

from reportlab.pdfgen import canvas
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.pagesizes import letter
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from xml.sax.saxutils import escape

@login_required
@permission_required('repuestosApp.view_repuestos', raise_exception=True)
def inicio(request):
    repuesto = repuestos.objects.all()
    return render(request, 'repuestos/repuestos/inicio.html', {'repuestos': repuesto})

@login_required
@permission_required('repuestosApp.view_repuestos', raise_exception=True)
def detalle_repuesto(request, repuesto_id):
    repuesto = get_object_or_404(repuestos, id=repuesto_id)
    detalle = descripcion.objects.filter(repuesto_id=repuesto_id).first()
    return render(
        request,
        'repuestos/repuestos/usuario.html',
        {'repuesto': repuesto, 'detalle': detalle}
    )


@login_required
@permission_required('repuestosApp.add_repuestos', raise_exception=True)
def crear_repuesto(request):
    if request.method == 'POST':
        form = RepuestoForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, 'El repuesto se registró correctamente.')
            return redirect('home_repuestos')
    else:
        form = RepuestoForm()

    return render(request, 'repuestos/repuestos/formulario.html', {'form': form})


@login_required
@permission_required('repuestosApp.change_repuestos', raise_exception=True)
def editar_repuesto(request, repuesto_id):
    repuesto = get_object_or_404(repuestos, id=repuesto_id)
    if request.method == 'POST':
        form = RepuestoForm(request.POST, request.FILES, instance=repuesto)
        if form.is_valid():
            form.save()
            messages.success(request, 'El repuesto se actualizó correctamente.')
            return redirect('home_repuestos')
    else:
        form = RepuestoForm(instance=repuesto)

    return render(request, 'repuestos/repuestos/formulario.html', {
        'form': form,
        'repuesto': repuesto,
    })


@login_required
@permission_required('repuestosApp.delete_repuestos', raise_exception=True)
def eliminar_repuesto(request, repuesto_id):
    repuesto = get_object_or_404(repuestos, id=repuesto_id)
    if request.method == 'POST':
        try:
            repuesto.delete()
        except (ProtectedError, RestrictedError):
            messages.warning(
                request,
                'No se puede eliminar el repuesto porque está asociado a una compra.',
            )
            return redirect('home_repuestos')
        messages.success(request, 'El repuesto se eliminó correctamente.')
        return redirect('home_repuestos')

    return render(request, 'repuestos/repuestos/eliminar.html', {'repuesto': repuesto})



@login_required
@permission_required('repuestosApp.view_repuestos', raise_exception=True)
def exportar_repuestos_excel(request):
    # Obtener todos los repuestos de la base de datos
    lista_repuestos = repuestos.objects.all()
    # Contexto de los repuestos
    context = {'repuestos': lista_repuestos}
    # libro de trabajo de Excel
    wb = Workbook()
    # hoja activa
    ws = wb.active
    # Titulo
    ws.title = "Repuestos"
    # Encabezados de las columnas
    ws.append(['codigo', 'nombre', 'detalle', 'precio', 'stock'])
    # Datos de los repuestos
    for repuesto in lista_repuestos:
        ws.append([repuesto.codigo,
                    repuesto.nombre,
                    repuesto.detalle,
                    repuesto.precio,
                    repuesto.stock])
    # Devolver archivo Excel como repuesta
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['content-Disposition'] = 'attachment; filename="repuestos.xlsx"'
    # Guardar libro de trabajo en la repuesta
    wb.save(response)
    return response


class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        canvas.Canvas.__init__(self, *args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        page_count = len(self._saved_page_states)
        for page_number, state in enumerate(self._saved_page_states, start=1):
            self.__dict__.update(state)
            self._draw_footer(page_number, page_count)
            canvas.Canvas.showPage(self)
        canvas.Canvas.save(self)

    def _draw_footer(self, page_number, page_count):
        self.saveState()
        page_width, _ = self._pagesize
        self.setStrokeColor(colors.HexColor('#d9e2ec'))
        self.setLineWidth(0.7)
        self.line(0.55 * inch, 0.55 * inch, page_width - 0.55 * inch, 0.55 * inch)
        self.setFillColor(colors.HexColor('#526477'))
        self.setFont('Helvetica', 8)
        self.drawString(
            0.55 * inch,
            0.34 * inch,
            'Negocio de Reparaciones | Inventario de repuestos',
        )
        self.drawRightString(
            page_width - 0.55 * inch,
            0.34 * inch,
            f'Página {page_number} de {page_count}',
        )
        self.restoreState()

@login_required
@permission_required('repuestosApp.view_repuestos', raise_exception=True)
def exportar_repuestos_pdf(request):
    from django.conf import settings
    import os
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="repuestos.pdf"'
    page_width, _ = letter
    horizontal_margin = 0.55 * inch
    doc = SimpleDocTemplate(
        response,
        pagesize=letter,
        rightMargin=horizontal_margin,
        leftMargin=horizontal_margin,
        topMargin=0.5 * inch,
        bottomMargin=0.75 * inch,
    )
    styles = getSampleStyleSheet()
    company_style = ParagraphStyle(
        'CompanyName',
        parent=styles['Normal'],
        fontSize=9,
        fontName='Helvetica-Bold',
        textColor=colors.white,
        leading=12,
    )
    metadata_style = ParagraphStyle(
        'ReportMetadata',
        parent=styles['Normal'],
        fontSize=8,
        textColor=colors.HexColor('#e2e8f0'),
        alignment=TA_RIGHT,
        leading=12,
    )
    cell_style = ParagraphStyle(
        'TableCell',
        parent=styles['Normal'],
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor('#263746'),
    )
    code_style = ParagraphStyle(
        'CodeCell',
        parent=cell_style,
        fontName='Helvetica-Bold',
        textColor=colors.HexColor('#1f4788'),
    )
    right_cell_style = ParagraphStyle(
        'RightTableCell',
        parent=cell_style,
        alignment=TA_RIGHT,
    )
    center_cell_style = ParagraphStyle(
        'CenterTableCell',
        parent=cell_style,
        alignment=TA_CENTER,
    )
    from datetime import datetime
    fecha_actual = datetime.now().strftime("%d/%m/%Y %H:%M")
    lista_repuestos = list(repuestos.objects.all())
    elementos = []

    logo_path = os.path.join(settings.BASE_DIR, 'static', 'images', 'logo.png')
    if os.path.exists(logo_path):
        logo = Image(logo_path, width=0.45 * inch, height=0.45 * inch)
    else:
        logo = ''

    header_data = [[
        logo,
        Paragraph(
            'NEGOCIO DE REPARACIONES<br/><font size="16">Catálogo de repuestos</font>',
            company_style,
        ),
        Paragraph(
            f'<b>INVENTARIO</b><br/>{fecha_actual}<br/>{len(lista_repuestos)} productos',
            metadata_style,
        ),
    ]]
    header_table = Table(
        header_data,
        colWidths=[0.7 * inch, 4.1 * inch, page_width - (2 * horizontal_margin) - (4.8 * inch)],
        rowHeights=[0.8 * inch],
    )
    header_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#17324d')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]))
    elementos.extend([header_table, Spacer(1, 0.22 * inch)])

    encabezado = ['Código', 'Nombre', 'Detalle', 'Precio', 'Stock']
    datos = [encabezado]
    for repuesto in lista_repuestos:
        precio = f'${repuesto.precio:,}'.replace(',', '.')
        datos.append([
            Paragraph(escape(repuesto.codigo), code_style),
            Paragraph(escape(repuesto.nombre), cell_style),
            Paragraph(escape(repuesto.detalle), cell_style),
            Paragraph(precio, right_cell_style),
            Paragraph(str(repuesto.stock), center_cell_style),
        ])

    tabla = Table(
        datos,
        colWidths=[0.85 * inch, 1.35 * inch, 2.8 * inch, 1.25 * inch, 1.15 * inch],
        repeatRows=1,
        hAlign='LEFT',
    )
    tabla.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1f4788')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('TOPPADDING', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
        ('TOPPADDING', (0, 1), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 8),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN', (0, 0), (0, -1), 'LEFT'),
        ('ALIGN', (1, 0), (2, -1), 'LEFT'),
        ('ALIGN', (3, 0), (3, -1), 'RIGHT'),
        ('ALIGN', (4, 0), (4, -1), 'CENTER'),
        ('LINEBELOW', (0, 0), (-1, 0), 1, colors.HexColor('#1f885c')),
        ('LINEBELOW', (0, 1), (-1, -1), 0.35, colors.HexColor('#d9e2ec')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [
            colors.white,
            colors.HexColor('#f3f6f9'),
        ]),
    ]))
    elementos.append(tabla)
    doc.build(elementos, canvasmaker=NumberedCanvas)
    return response