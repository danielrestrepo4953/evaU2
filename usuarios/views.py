from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, permission_required
from django.db import transaction
from django.contrib.auth import get_user_model
from usuarios.forms import UsuarioCreationForm, UsuarioUpdateForm
from django.contrib import messages
from django import forms
from excel_utils import create_excel_report
from pdf_utils import create_pdf_report
# Create your views here.
@login_required
@permission_required('auth.view_user', raise_exception=True)
def principal_usuarios(request):
    User = get_user_model()
    usuarios = User.objects.all().order_by('username')
    return render(request, 'usuarios/inicio.html', {'usuarios': usuarios})


def _datos_reporte_usuarios():
    User = get_user_model()
    usuarios = User.objects.prefetch_related('groups').order_by('username')
    headers = [
        'Nombre de usuario',
        'Correo electrónico',
        'Estado',
        'Grupo(s)',
        'Fecha de creación',
    ]
    rows = []
    for usuario in usuarios:
        grupos = ', '.join(
            usuario.groups.order_by('name').values_list('name', flat=True)
        ) or 'Sin grupo'
        rows.append([
            usuario.username,
            usuario.email or 'Sin correo registrado',
            'Activo' if usuario.is_active else 'Inactivo',
            grupos,
            usuario.date_joined.strftime('%d/%m/%Y %H:%M'),
        ])
    return headers, rows


@login_required
@permission_required('auth.view_user', raise_exception=True)
def exportar_usuarios_pdf(request):
    headers, rows = _datos_reporte_usuarios()
    return create_pdf_report(
        filename='usuarios.pdf',
        title='Usuarios',
        headers=headers,
        rows=rows,
        column_width_ratios=[1.35, 1.8, 0.8, 1.5, 1.55],
        font_size=8,
    )


@login_required
@permission_required('auth.view_user', raise_exception=True)
def exportar_usuarios_excel(request):
    headers, rows = _datos_reporte_usuarios()
    return create_excel_report(
        filename='usuarios.xlsx',
        title='Usuarios',
        headers=headers,
        rows=rows,
    )


@login_required
@permission_required('auth.add_user', raise_exception=True)
def crear_usuario(request):
    if request.method == 'POST':
        form = UsuarioCreationForm(request.POST)
        if form.is_valid():
            usuario = form.save()
            usuario.groups.set([form.cleaned_data['grupo']])
            messages.success(request, "El usuario ha sido creado exitosamente. ")
            return redirect('inicio_usuarios')
    else:
        form = UsuarioCreationForm()
    return render(request, 'usuarios/crear_usuario.html', {'form': form})

@login_required
@permission_required('auth.change_user', raise_exception=True)
def cargar_editar_usuario(request,usuario_id):
    User = get_user_model()
    usuario = User.objects.get(id=usuario_id)
    form = UsuarioCreationForm(instance=usuario)

    if usuario.groups.first() == request.user.groups.first():
        messages.error(request, "No puedes modificar tu propio usuario o usuarios de tu mismo grupo.")
        return redirect('inicio_usuarios')
    return render(request, 'usuarios/crear_usuario.html', {'form': form, 'usuario': usuario})

@login_required
@permission_required('auth.change_user', raise_exception=True)
def editar_usuario(request, usuario_id):
    User = get_user_model()
    usuario = get_object_or_404(User, id=usuario_id)

    if request.method == 'POST':
       form = UsuarioUpdateForm(request.POST, instance=usuario) 

       if form.is_valid():
           usu = form.save()
           usu.groups.set([form.cleaned_data["grupo"]])

           messages.success(request,"El usuario fue modificado correctamente")
           return redirect('inicio_usuarios')

       return render(request, 'usuarios/crear_usuario.html', {'form':form, 'usuario':usuario})


@login_required
@permission_required('auth.delete_user', raise_exception=True)

def eliminar_usuario(request, usuario_id):
    User = get_user_model()
    usuario = get_object_or_404(User, id=usuario_id)

    if usuario.groups.first() == request.user.groups.first():
            messages.error(request, "No puedes eliminar tu propio usuario o usuarios de tu mismo grupo.")
            return redirect('inicio_usuarios')

    if request.method == 'POST':
        usuario.delete()
        messages.success(request, 'Se ha eliminado al usuario exitosamente')
        return redirect('inicio_usuarios')

    return render(request, 'usuarios/eliminar_usuario.html', {'usuario': usuario})
    
        