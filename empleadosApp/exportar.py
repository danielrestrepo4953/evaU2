"""Exportación de empleados a Excel (openpyxl) y PDF (ReportLab).

Igual que en la API, los datos sensibles (teléfono, correo, dirección) solo
salen en el archivo cuando lo descarga un Administrador.
"""
from datetime import datetime

from django.contrib.auth.decorators import login_required, permission_required
from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from empleadosApp.models import Empleado


def es_administrador(user):
    return user.is_superuser or user.groups.filter(name='Administrador').exists()


def obtener_filas(user):
    """Devuelve (encabezados, filas) según el perfil del usuario."""
    empleados = Empleado.objects.select_related('detalle').all()

    if es_administrador(user):
        encabezados = ['ID', 'RUT', 'Nombre', 'Apellido', 'Cargo',
                       'Teléfono', 'Correo', 'Dirección', 'Fecha contratación']
        filas = []
        for e in empleados:
            d = getattr(e, 'detalle', None)
            filas.append([
                e.id, e.rut, e.nombre, e.apellido, e.cargo,
                d.telefono if d else '',
                d.correo if d else '',
                d.direccion if d else '',
                d.fecha_contratacion.strftime('%d/%m/%Y') if d and d.fecha_contratacion else '',
            ])
    else:
        encabezados = ['ID', 'Nombre', 'Apellido', 'Cargo']
        filas = [[e.id, e.nombre, e.apellido, e.cargo] for e in empleados]

    return encabezados, filas


# ---------------------------------------------------------------------------
# EXCEL
# ---------------------------------------------------------------------------

@login_required
@permission_required('empleadosApp.view_empleado', raise_exception=True)
def exportar_empleados_excel(request):
    encabezados, filas = obtener_filas(request.user)

    # Libro de trabajo y hoja activa
    wb = Workbook()
    ws = wb.active
    ws.title = 'Empleados'

    # Encabezados con estilo
    ws.append(encabezados)
    for celda in ws[1]:
        celda.font = Font(bold=True, color='FFFFFF')
        celda.fill = PatternFill('solid', fgColor='1F4788')
        celda.alignment = Alignment(horizontal='center')

    # Datos de los empleados
    for fila in filas:
        ws.append(fila)

    # Ancho de columnas según el contenido
    for columna in ws.columns:
        largo = max(len(str(c.value or '')) for c in columna)
        ws.column_dimensions[columna[0].column_letter].width = largo + 3

    # Devolver el archivo como respuesta
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = 'attachment; filename="empleados.xlsx"'
    wb.save(response)
    return response


# ---------------------------------------------------------------------------
# PDF
# ---------------------------------------------------------------------------

class CanvasNumerado(canvas.Canvas):
    """Agrega pie de página con 'Página X de Y' a cada hoja."""

    def __init__(self, *args, **kwargs):
        canvas.Canvas.__init__(self, *args, **kwargs)
        self._paginas = []

    def showPage(self):
        self._paginas.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._paginas)
        for estado in self._paginas:
            self.__dict__.update(estado)
            self.dibujar_pie(total)
            canvas.Canvas.showPage(self)
        canvas.Canvas.save(self)

    def dibujar_pie(self, total):
        ancho, _ = self._pagesize
        self.saveState()
        self.setLineWidth(1)
        self.line(0.5 * inch, 0.6 * inch, ancho - 0.5 * inch, 0.6 * inch)
        self.setFont('Helvetica', 8)
        self.drawString(0.5 * inch, 0.35 * inch, f'Página {self._pageNumber} de {total}')
        self.drawRightString(ancho - 0.5 * inch, 0.35 * inch, '2026 - Taller de Reparaciones')
        self.restoreState()


@login_required
@permission_required('empleadosApp.view_empleado', raise_exception=True)
def exportar_empleados_pdf(request):
    encabezados, filas = obtener_filas(request.user)

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="empleados.pdf"'

    # Hoja horizontal para que quepan todas las columnas del Administrador
    doc = SimpleDocTemplate(
        response,
        pagesize=landscape(letter),
        rightMargin=0.5 * inch,
        leftMargin=0.5 * inch,
        topMargin=0.5 * inch,
        bottomMargin=0.8 * inch,
    )

    styles = getSampleStyleSheet()
    estilo_encabezado = ParagraphStyle(
        'Encabezado', parent=styles['Normal'], fontSize=10,
        fontName='Helvetica-Bold', textColor=colors.HexColor('#1f885c'),
        spaceAfter=0.05 * inch,
    )
    estilo_titulo = ParagraphStyle(
        'Titulo', parent=styles['Heading1'], fontSize=20,
        textColor=colors.HexColor('#1f4788'), alignment=TA_CENTER,
        fontName='Helvetica-Bold', spaceAfter=0.2 * inch,
    )
    estilo_celda = ParagraphStyle('Celda', parent=styles['Normal'], fontSize=8, leading=10)

    fecha_actual = datetime.now().strftime('%d/%m/%Y %H:%M')
    elementos = [
        Paragraph('REPORTE DE EMPLEADOS', estilo_encabezado),
        Paragraph('Empresa: Taller de Reparaciones', estilo_encabezado),
        Paragraph(f'Fecha: {fecha_actual}', estilo_encabezado),
        Paragraph(f'Generado por: {request.user.get_username()}', estilo_encabezado),
        Spacer(1, 0.15 * inch),
        Paragraph('Reporte de empleados', estilo_titulo),
    ]

    # Paragraph en las celdas para que el texto largo haga salto de línea
    datos = [[Paragraph(str(valor), estilo_celda) for valor in fila] for fila in filas]
    tabla = Table([encabezados] + datos, repeatRows=1)
    tabla.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1f4788')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f2f2f2')]),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
    ]))
    elementos.append(tabla)

    if not filas:
        elementos.append(Spacer(1, 0.2 * inch))
        elementos.append(Paragraph('No hay empleados registrados.', styles['Normal']))

    doc.build(elementos, canvasmaker=CanvasNumerado)
    return response
