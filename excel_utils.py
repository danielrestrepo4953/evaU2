from datetime import datetime
from io import BytesIO
from math import ceil

from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter


def create_excel_report(
    *,
    filename,
    title,
    headers,
    rows,
    landscape_page=False,
):
    rows = list(rows)
    if not headers:
        raise ValueError('El reporte requiere al menos una columna.')
    if any(len(row) != len(headers) for row in rows):
        raise ValueError('Cada fila del reporte debe coincidir con sus columnas.')

    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = 'Reporte'
    worksheet.sheet_view.showGridLines = False
    last_column = len(headers)
    last_column_letter = get_column_letter(last_column)

    worksheet.merge_cells(start_row=1, start_column=1, end_row=1, end_column=last_column)
    title_cell = worksheet.cell(row=1, column=1, value=f'REPORTE DE {title.upper()}')
    title_cell.font = Font(name='Arial', size=16, bold=True, color='1F4788')
    title_cell.alignment = Alignment(horizontal='center', vertical='center')
    worksheet.row_dimensions[1].height = 28

    worksheet.cell(row=2, column=1, value='Empresa: Negocio de Reparaciones')
    worksheet.cell(
        row=3,
        column=1,
        value=f'Fecha: {datetime.now().strftime("%d/%m/%Y %H:%M")}',
    )
    for row_number in (2, 3):
        worksheet.cell(row=row_number, column=1).font = Font(
            name='Arial',
            size=10,
            bold=True,
            color='1F885C',
        )
    worksheet.merge_cells(start_row=2, start_column=1, end_row=2, end_column=last_column)
    worksheet.merge_cells(start_row=3, start_column=1, end_row=3, end_column=last_column)

    header_row = 5
    header_fill = PatternFill('solid', fgColor='1F4788')
    header_font = Font(name='Arial', size=10, bold=True, color='FFFFFF')
    body_fill = PatternFill('solid', fgColor='F2F2F2')
    cell_border = Border(
        left=Side(style='thin', color='808080'),
        right=Side(style='thin', color='808080'),
        top=Side(style='thin', color='808080'),
        bottom=Side(style='thin', color='808080'),
    )
    for column_number, header in enumerate(headers, start=1):
        cell = worksheet.cell(row=header_row, column=column_number, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(
            horizontal='center',
            vertical='center',
            wrap_text=True,
        )
        cell.border = cell_border
    worksheet.row_dimensions[header_row].height = 30

    for column_number, header in enumerate(headers, start=1):
        values = [str(header)]
        values.extend(
            str(row[column_number - 1])
            for row in rows
            if row[column_number - 1] is not None
        )
        longest_line = max(
            len(line)
            for value in values
            for line in value.splitlines() or ['']
        )
        worksheet.column_dimensions[get_column_letter(column_number)].width = min(
            max(longest_line + 2, 14),
            48,
        )

    for row_number, row in enumerate(rows, start=header_row + 1):
        max_lines = 1
        for column_number, value in enumerate(row, start=1):
            cell = worksheet.cell(row=row_number, column=column_number)
            cell.value = value
            if isinstance(value, str):
                cell.data_type = 's'
            cell.fill = body_fill
            cell.font = Font(name='Arial', size=9, color='000000')
            cell.alignment = Alignment(vertical='top', wrap_text=True)
            cell.border = cell_border

            column_width = worksheet.column_dimensions[
                get_column_letter(column_number)
            ].width
            text = '' if value is None else str(value)
            lines = text.splitlines() or ['']
            available_chars = max(int(column_width) - 2, 1)
            max_lines = max(
                max_lines,
                sum(max(1, ceil(len(line) / available_chars)) for line in lines),
            )
        worksheet.row_dimensions[row_number].height = min(max(22, max_lines * 14), 420)

    if not rows:
        worksheet.merge_cells(
            start_row=header_row + 1,
            start_column=1,
            end_row=header_row + 1,
            end_column=last_column,
        )
        empty_cell = worksheet.cell(
            row=header_row + 1,
            column=1,
            value='No hay registros para exportar.',
        )
        empty_cell.alignment = Alignment(horizontal='center', vertical='center')
        empty_cell.font = Font(name='Arial', size=9, italic=True, color='666666')
        worksheet.row_dimensions[header_row + 1].height = 24

    worksheet.freeze_panes = f'A{header_row + 1}'
    worksheet.auto_filter.ref = f'A{header_row}:{last_column_letter}{max(header_row, worksheet.max_row)}'
    worksheet.print_title_rows = f'1:{header_row}'
    worksheet.sheet_properties.pageSetUpPr.fitToPage = True
    worksheet.page_setup.orientation = 'landscape' if landscape_page else 'portrait'
    worksheet.page_setup.fitToWidth = 1
    worksheet.page_setup.fitToHeight = 0
    worksheet.page_setup.paperSize = worksheet.PAPERSIZE_LETTER
    worksheet.sheet_properties.pageSetUpPr.autoPageBreaks = False

    output = BytesIO()
    workbook.save(output)
    response = HttpResponse(
        output.getvalue(),
        content_type=(
            'application/vnd.openxmlformats-officedocument.'
            'spreadsheetml.sheet'
        ),
    )
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response
