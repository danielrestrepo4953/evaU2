from datetime import datetime
from html import escape
from pathlib import Path

from django.conf import settings
from django.http import HttpResponse
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from reportlab.platypus import Image, LongTable, Paragraph, SimpleDocTemplate, Spacer, TableStyle


class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        page_count = len(self._saved_page_states)
        for page_number, page_state in enumerate(self._saved_page_states, start=1):
            self.__dict__.update(page_state)
            self.saveState()
            page_width, _ = self._pagesize
            self.setLineWidth(1)
            self.line(0.5 * inch, 0.6 * inch, page_width - 0.5 * inch, 0.6 * inch)
            self.setFont('Helvetica', 8)
            self.drawString(
                0.5 * inch,
                0.3 * inch,
                f'Pagina {page_number} de {page_count}',
            )
            self.drawRightString(
                page_width - 0.5 * inch,
                0.3 * inch,
                f'{datetime.now().year} - Taller de Reparaciones',
            )
            self.restoreState()
            canvas.Canvas.showPage(self)
        canvas.Canvas.save(self)


def _paragraph(value, style):
    text = '' if value is None else str(value)
    return Paragraph(escape(text).replace('\n', '<br/>'), style)


def create_pdf_report(
    *,
    filename,
    title,
    headers,
    rows,
    column_width_ratios,
    landscape_page=False,
    font_size=8,
):
    if len(headers) != len(column_width_ratios):
        raise ValueError('Cada columna del reporte debe tener un ancho definido.')
    if not headers or any(ratio <= 0 for ratio in column_width_ratios):
        raise ValueError('El reporte requiere columnas con anchos positivos.')

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    page_size = landscape(letter) if landscape_page else letter
    doc = SimpleDocTemplate(
        response,
        pagesize=page_size,
        rightMargin=0.5 * inch,
        leftMargin=0.5 * inch,
        topMargin=0.5 * inch,
        bottomMargin=0.7 * inch,
    )

    styles = getSampleStyleSheet()
    company_style = ParagraphStyle(
        'ReportCompany',
        parent=styles['Normal'],
        fontSize=10,
        leading=12,
        fontName='Helvetica-Bold',
        textColor=colors.HexColor('#1f885c'),
        spaceAfter=0.05 * inch,
    )
    title_style = ParagraphStyle(
        'ReportTitle',
        parent=styles['Heading1'],
        fontSize=20,
        leading=23,
        textColor=colors.HexColor('#1f4788'),
        spaceAfter=0.2 * inch,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold',
    )
    header_cell_style = ParagraphStyle(
        'ReportTableHeader',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=font_size,
        leading=font_size + 2,
        textColor=colors.white,
        alignment=TA_CENTER,
        wordWrap='CJK',
        splitLongWords=1,
    )
    body_cell_style = ParagraphStyle(
        'ReportTableBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=font_size,
        leading=font_size + 2,
        wordWrap='CJK',
        splitLongWords=1,
    )

    elements = [
        Paragraph(f'REPORTE DE {escape(title.upper())}', company_style),
        Paragraph('Empresa: Negocio de Reparaciones', company_style),
        Paragraph(
            f'Fecha: {datetime.now().strftime("%d/%m/%Y %H:%M")}',
            company_style,
        ),
        Spacer(1, 0.15 * inch),
    ]
    logo_path = Path(settings.BASE_DIR) / 'static' / 'images' / 'logo.png'
    if logo_path.is_file():
        elements.extend([
            Image(str(logo_path), width=0.8 * inch, height=0.8 * inch),
            Spacer(1, 0.1 * inch),
        ])
    elements.extend([
        Paragraph(f'Reporte de {escape(title.lower())}', title_style),
        Spacer(1, 0.2 * inch),
    ])

    table_data = [[_paragraph(header, header_cell_style) for header in headers]]
    for row in rows:
        if len(row) != len(headers):
            raise ValueError('Cada fila del reporte debe coincidir con sus columnas.')
        table_data.append([_paragraph(value, body_cell_style) for value in row])

    empty_row_index = None
    if len(table_data) == 1:
        empty_row_index = len(table_data)
        table_data.append([
            _paragraph('No hay registros para exportar.', body_cell_style),
            *[''] * (len(headers) - 1),
        ])

    ratio_total = sum(column_width_ratios)
    table = LongTable(
        table_data,
        colWidths=[
            doc.width * ratio / ratio_total
            for ratio in column_width_ratios
        ],
        repeatRows=1,
        splitByRow=1,
        splitInRow=1,
    )
    table_style = [
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1f4788')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
        ('TOPPADDING', (0, 0), (-1, 0), 8),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
        ('TOPPADDING', (0, 1), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 5),
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f2f2f2')),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
    ]
    if empty_row_index is not None:
        table_style.extend([
            ('SPAN', (0, empty_row_index), (-1, empty_row_index)),
            ('ALIGN', (0, empty_row_index), (-1, empty_row_index), 'CENTER'),
        ])
    table.setStyle(TableStyle(table_style))
    elements.append(table)
    doc.build(elements, canvasmaker=NumberedCanvas)
    return response
