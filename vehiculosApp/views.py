from django.contrib import messages
from django.shortcuts import redirect, render, get_object_or_404
from django.http import HttpResponse
from django.conf import settings
from django.contrib.auth.decorators import login_required, permission_required
from django.db import transaction
import json
from pathlib import Path
from vehiculosApp.models import Vehiculo, Detalle
from vehiculosApp.forms import VehiculoForm, DetalleForm, detalle_formset
from excel_utils import create_excel_report
from pdf_utils import create_pdf_report

# Create your views here.
@login_required
def menu_principal(request):
    return render(request, 'principal.html')


@login_required
@permission_required('vehiculosApp.view_vehiculo', raise_exception=True)
def inicio_vehiculos(request):
    vehiculos = Vehiculo.objects.all()
    return render(request, 'vehiculos/inicio.html', {'vehiculos': vehiculos})


def _datos_reporte_vehiculos():
    vehiculos = Vehiculo.objects.select_related('detalle').all()
    headers = ['ID', 'Vehículo', 'Patente', 'Registro', 'Detalle técnico']
    rows = []
    for vehiculo in vehiculos:
        detalle = getattr(vehiculo, 'detalle', None)
        if detalle is None:
            detalle_tecnico = 'Sin detalle técnico registrado.'
        else:
            detalle_tecnico = '\n'.join([
                f'Color: {detalle.color}',
                f'Motor: {detalle.tipo_motor}',
                f'Caja: {detalle.tipo_caja}',
                f'Último servicio: {detalle.fecha_ultimo_servicio:%d/%m/%Y}',
                f'Kilometraje: {detalle.kilometraje}',
                f'Estado: {detalle.get_estado_display()}',
                f'Creado: {detalle.creado:%d/%m/%Y %H:%M}' if detalle.creado else '',
                f'Observaciones: {detalle.observaciones or "Sin observaciones"}',
            ])
        rows.append([
            vehiculo.id,
            f'{vehiculo.marca} {vehiculo.modelo} ({vehiculo.anio})',
            vehiculo.patente,
            vehiculo.creado.strftime('%d/%m/%Y %H:%M') if vehiculo.creado else '',
            detalle_tecnico,
        ])
    return headers, rows


@login_required
@permission_required('vehiculosApp.view_vehiculo', raise_exception=True)
def exportar_vehiculos_pdf(request):
    headers, rows = _datos_reporte_vehiculos()
    return create_pdf_report(
        filename='vehiculos.pdf',
        title='Vehículos',
        headers=headers,
        rows=rows,
        column_width_ratios=[0.5, 1.8, 0.9, 1.1, 5.7],
        landscape_page=True,
        font_size=8,
    )


@login_required
@permission_required('vehiculosApp.view_vehiculo', raise_exception=True)
def exportar_vehiculos_excel(request):
    headers, rows = _datos_reporte_vehiculos()
    return create_excel_report(
        filename='vehiculos.xlsx',
        title='Vehículos',
        headers=headers,
        rows=rows,
        landscape_page=True,
    )


@login_required
@permission_required('vehiculosApp.view_detalle', raise_exception=True)
def detalle_vehiculo(request, vehiculo_id):
    

    vehiculos = Vehiculo.objects.all().values()
    detalles = Detalle.objects.all().values()

    vehiculo = next((v for v in vehiculos if v.get('id') == vehiculo_id), None)
    detalle = next((d for d in detalles if d.get('vehiculo_id') == vehiculo_id), None)

    return render(request, 'vehiculos/detalle.html', {
        'vehiculo': vehiculo,
        'detalle': detalle,
    })

@login_required
@permission_required('vehiculosApp.add_vehiculo', raise_exception=True)
@permission_required('vehiculosApp.add_detalle', raise_exception=True)
def registrar_vehiculo(request):
    if request.method == 'POST':
        form = VehiculoForm(request.POST, request.FILES)
        formset = detalle_formset(request.POST)

        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                vehiculo = form.save()

                formset.instance = vehiculo
                formset.save()
            messages.success(request, 'Se registró el vehiculo correctamente.')
            return redirect('inicio-vehiculos')

    else:
        form = VehiculoForm()
        formset = detalle_formset()

    contexto = {
        'form' : form,
        'formset' : formset,
        }

    return render(request, 'vehiculos/formulario.html', contexto)

@login_required
@permission_required('vehiculosApp.change_vehiculo', raise_exception=True)
@permission_required('vehiculosApp.change_detalle', raise_exception=True)
def cargar_editar_vehiculo(request, vehiculo_id):

    vehiculo= get_object_or_404(Vehiculo, id= vehiculo_id)
    form = VehiculoForm(instance=vehiculo)
    formset = detalle_formset(instance=vehiculo)

    contexto = {
        'form' : form,
        'formset' : formset,
        'vehiculo' : vehiculo
    }

    return render (request, 'vehiculos/formulario.html',
                   contexto)

@login_required
@permission_required('vehiculosApp.change_vehiculo', raise_exception=True)
@permission_required('vehiculosApp.change_detalle', raise_exception=True)
def editar_vehiculo(request, vehiculo_id):
    vehiculo = get_object_or_404(Vehiculo, id= vehiculo_id)

    if request.method == 'POST':
        form = VehiculoForm(request.POST, request.FILES, instance=vehiculo)
        formset = detalle_formset(request.POST, instance= vehiculo)

        if form.is_valid() and formset.is_valid():
            if 'imagen' in request.FILES:
                vehiculo.imagen = request.FILES['imagen']
            with transaction.atomic():
                vehiculo = form.save()
                formset.instance = vehiculo 
                formset.save()

            messages.success(request, 'El vehículo fue editado correctamente.')    
            return redirect('inicio-vehiculos')

        return render(request, 'vehiculos/formulario.html', {
    'form': form,
    'formset': formset,
    'vehiculo': vehiculo,
})

@permission_required('vehiculosApp.delete_vehiculo', raise_exception=True)
@permission_required('vehiculosApp.delete_detalle', raise_exception=True)
def eliminar_vehiculo(request, vehiculo_id):
    vehiculo= get_object_or_404(Vehiculo, id= vehiculo_id)
    detalle = get_object_or_404(Detalle, vehiculo=vehiculo)

    if request.method == 'POST':
        vehiculo.delete()
        detalle.delete()
        messages.success(request, 'El vehículo se ha eliminado correctamente')
        return redirect('inicio-vehiculos')

    return render(request, 'vehiculos/eliminar.html', {'vehiculo' : vehiculo})
