from django.shortcuts import render, redirect, get_object_or_404
from reparacionesApp.models import Reparacion, RepuestoUtilizado
from vehiculosApp.models import Vehiculo
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib import messages
from django.db import transaction
from reparacionesApp.forms import ReparacionForm, RepuestoUtilizadoFormSet
from repuestosApp.models import repuestos
from excel_utils import create_excel_report
from pdf_utils import create_pdf_report

# Create your views here.
@login_required
@permission_required('reparacionesApp.view_reparacion', raise_exception=True)
@permission_required('reparacionesApp.view_repuestoutilizado', raise_exception=True)
def principal_reparaciones(request):
    reparaciones = Reparacion.objects.all()
# vehiculo = next((v for v in vehiculos if v.get('id') == reparaciones.vehiculo_id), None)


    datos = {
        'reparaciones': reparaciones,

    }
    return render(request, 'reparaciones/inicio.html', datos)


def _datos_reporte_reparaciones():
    reparaciones = (
        Reparacion.objects
        .select_related('vehiculo')
        .prefetch_related('repuestos_utilizados__repuesto')
        .all()
    )
    headers = [
        'ID',
        'Fecha',
        'Vehículo',
        'Patente',
        'Detalle de reparación',
        'Repuestos y cantidades',
    ]
    rows = []
    for reparacion in reparaciones:
        repuestos_utilizados = [
            (
                f'{item.repuesto.nombre} ({item.repuesto.codigo}) '
                f'x {item.cantidad}'
            )
            for item in reparacion.repuestos_utilizados.all()
        ]
        rows.append([
            reparacion.id,
            reparacion.fecha.strftime('%d/%m/%Y'),
            (
                f'{reparacion.vehiculo.marca} {reparacion.vehiculo.modelo} '
                f'({reparacion.vehiculo.anio})'
            ),
            reparacion.vehiculo.patente,
            reparacion.detalle,
            '\n'.join(repuestos_utilizados) if repuestos_utilizados else 'Ninguno',
        ])
    return headers, rows


@login_required
@permission_required('reparacionesApp.view_reparacion', raise_exception=True)
@permission_required('reparacionesApp.view_repuestoutilizado', raise_exception=True)
def exportar_reparaciones_pdf(request):
    headers, rows = _datos_reporte_reparaciones()
    return create_pdf_report(
        filename='reparaciones.pdf',
        title='Reparaciones',
        headers=headers,
        rows=rows,
        column_width_ratios=[0.45, 0.8, 1.5, 0.8, 2.4, 3.05],
        landscape_page=True,
        font_size=8,
    )


@login_required
@permission_required('reparacionesApp.view_reparacion', raise_exception=True)
@permission_required('reparacionesApp.view_repuestoutilizado', raise_exception=True)
def exportar_reparaciones_excel(request):
    headers, rows = _datos_reporte_reparaciones()
    return create_excel_report(
        filename='reparaciones.xlsx',
        title='Reparaciones',
        headers=headers,
        rows=rows,
        landscape_page=True,
    )


@login_required
@permission_required('reparacionesApp.add_reparacion', raise_exception=True)
@permission_required('reparacionesApp.add_repuestoutilizado', raise_exception=True)
def registrar_reparacion(request):
    if request.method == 'POST':
        form = ReparacionForm(request.POST)
        formset = RepuestoUtilizadoFormSet(request.POST)

        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                reparacion = form.save()

                formset.instance = reparacion 
                formset.save()
            messages.success(request, 'Se registró la reparación correctamente.')
            return redirect('inicio_reparaciones')

    else:
        form = ReparacionForm()
        formset = RepuestoUtilizadoFormSet()

    contexto = {
        'form' : form,
        'formset' : formset,
        }

    
    return render(request, 'reparaciones/formulario.html', contexto)

@login_required
@permission_required('reparacionesApp.change_reparacion', raise_exception=True)
@permission_required('reparacionesApp.change_repuestoutilizado', raise_exception=True)
def cargar_editar_reparacion(request, reparacion_id):

    reparacion= get_object_or_404(Reparacion, id= reparacion_id)
    form = ReparacionForm(instance=reparacion)
    formset = RepuestoUtilizadoFormSet(instance=reparacion)

    contexto = {
        'form' : form,
        'formset' : formset,
        'reparacion' : reparacion
    }

    return render (request, 'reparaciones/formulario.html',
                   contexto)

@login_required
@permission_required('reparacionesApp.change_reparacion', raise_exception=True)
@permission_required('reparacionesApp.change_repuestoutilizado', raise_exception=True)
def editar_reparacion(request, reparacion_id):
    reparacion = get_object_or_404(Reparacion, id= reparacion_id)

    if request.method == 'POST':
        form = ReparacionForm(request.POST, instance=reparacion)
        formset = RepuestoUtilizadoFormSet(request.POST, instance= reparacion)

        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                reparacion = form.save()
                
                formset.instance = reparacion 
                formset.save()

            messages.success(request, 'La reparación fue editada correctamente.')    
            return redirect('inicio_reparaciones')

@login_required
@permission_required('reparacionesApp.delete_reparacion', raise_exception=True)
@permission_required('reparacionesApp.delete_repuestoutilizado', raise_exception=True)
def eliminar_reparacion(request, reparacion_id):
    reparacion= get_object_or_404(Reparacion, id= reparacion_id)

    if request.method == 'POST':
        reparacion.delete()
        messages.success(request, 'La reparación se ha eliminado correctamente')
        return redirect('inicio_reparaciones')

    return render(request, 'reparaciones/eliminar.html', {'reparacion' : reparacion})