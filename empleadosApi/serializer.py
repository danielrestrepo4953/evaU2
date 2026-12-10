import re

from rest_framework import serializers

from empleadosApp.models import Empleado, DetalleEmpleado
from empleadosApp.validaciones import normalizar_rut, rut_repetido
from asignacionesApp.models import Asignacion

PATRON_TELEFONO = re.compile(r'^\+?[\d ]+$')


# ---------------------------------------------------------------------------
# EMPLEADOS (Mantenedor)
# ---------------------------------------------------------------------------

class DetalleEmpleadoSerializer(serializers.ModelSerializer):
    """Datos sensibles del empleado: solo los ve el Administrador."""

    class Meta:
        model = DetalleEmpleado
        # Todos los campos del modelo (menos el FK al empleado, que ya es el objeto padre).
        # La foto se sube desde la app web; en la API se entrega su URL de solo lectura.
        fields = ['id', 'foto', 'direccion', 'fecha_contratacion', 'telefono', 'correo', 'creado']
        read_only_fields = ['id', 'foto', 'creado']
        extra_kwargs = {
            'direccion': {'help_text': 'Dirección particular del empleado.'},
            'fecha_contratacion': {'help_text': 'Formato AAAA-MM-DD.'},
            'telefono': {'help_text': 'Entre 8 y 12 dígitos. Ej: +56 9 1234 5678'},
            'correo': {'help_text': 'Correo personal del empleado.'},
        }

    def validate_telefono(self, value):
        value = value.strip()
        if not PATRON_TELEFONO.fullmatch(value):
            raise serializers.ValidationError(
                'El teléfono solo puede contener números, espacios y el signo +.'
            )
        digitos = re.sub(r'\D', '', value)
        if not 8 <= len(digitos) <= 12:
            raise serializers.ValidationError('El teléfono debe tener entre 8 y 12 dígitos.')
        return value

    def validate_direccion(self, value):
        value = value.strip()
        if len(value) < 5:
            raise serializers.ValidationError('La dirección debe tener al menos 5 caracteres.')
        return value


class EmpleadoPublicSerializer(serializers.ModelSerializer):
    """Perfil Usuario (Supervisor / Empleado): solo campos públicos.
    No incluye RUT, teléfono, correo ni dirección."""

    class Meta:
        model = Empleado
        fields = ['id', 'nombre', 'apellido', 'cargo']


class EmpleadoAdminSerializer(serializers.ModelSerializer):
    """Perfil Administrador: todos los campos, incluido el detalle sensible."""

    detalle = DetalleEmpleadoSerializer(required=False)

    class Meta:
        model = Empleado
        fields = ['id', 'rut', 'nombre', 'apellido', 'cargo', 'detalle']
        extra_kwargs = {
            # Sin el validador automático de "unique": validate_rut ya revisa duplicados
            # (con y sin puntos) y así el mensaje de error es siempre el mismo.
            'rut': {'help_text': 'RUT con formato 12.345.678-9', 'validators': []},
            'nombre': {'help_text': 'Nombre del empleado.'},
            'apellido': {'help_text': 'Apellido del empleado.'},
            'cargo': {'help_text': 'Ej: Mecánico, Recepcionista, Jefe de taller.'},
        }

    def validate_rut(self, value):
        # Igual que el formulario web: se normaliza a 12.345.678-9 y se compara sin puntos,
        # así "12345678-9" y "12.345.678-9" se reconocen como el mismo RUT.
        rut_normalizado = normalizar_rut(value)
        if not rut_normalizado:
            raise serializers.ValidationError('El RUT debe tener el formato 12.345.678-9 (o 12345678-9).')
        if rut_repetido(rut_normalizado, excluir_pk=self.instance.pk if self.instance else None):
            raise serializers.ValidationError('Ya existe un empleado registrado con este RUT.')
        return rut_normalizado

    def validate_nombre(self, value):
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError('El nombre debe tener al menos 2 caracteres.')
        return value

    def validate_apellido(self, value):
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError('El apellido debe tener al menos 2 caracteres.')
        return value

    def create(self, validated_data):
        detalle_data = validated_data.pop('detalle', None)
        empleado = Empleado.objects.create(**validated_data)
        if detalle_data:
            DetalleEmpleado.objects.create(empleado=empleado, **detalle_data)
        return empleado

    def update(self, instance, validated_data):
        detalle_data = validated_data.pop('detalle', None)
        for campo, valor in validated_data.items():
            setattr(instance, campo, valor)
        instance.save()

        if detalle_data is not None:
            detalle, _ = DetalleEmpleado.objects.get_or_create(
                empleado=instance,
                defaults={'direccion': '', 'telefono': '', 'correo': ''},
            )
            for campo, valor in detalle_data.items():
                setattr(detalle, campo, valor)
            detalle.save()
        return instance


# ---------------------------------------------------------------------------
# ASIGNACIONES (Transacción: Empleado + Vehículo)
# ---------------------------------------------------------------------------

class AsignacionSerializer(serializers.ModelSerializer):
    """Asignación de un vehículo a un empleado.
    Para escribir se envían los id de empleado y vehículo; al leer se
    agregan textos descriptivos (solo nombre del empleado, sin datos sensibles)."""

    empleado_nombre = serializers.CharField(source='empleado.__str__', read_only=True)
    vehiculo_descripcion = serializers.CharField(source='vehiculo.__str__', read_only=True)
    vehiculo_patente = serializers.CharField(source='vehiculo.patente', read_only=True)

    class Meta:
        model = Asignacion
        fields = [
            'id', 'empleado', 'empleado_nombre', 'vehiculo', 'vehiculo_descripcion',
            'vehiculo_patente', 'fecha_inicio', 'fecha_fin', 'motivo', 'estado', 'creado',
        ]
        read_only_fields = ['creado']
        extra_kwargs = {
            'empleado': {'help_text': 'id del empleado al que se asigna el vehículo.'},
            'vehiculo': {'help_text': 'id del vehículo asignado.'},
            'fecha_inicio': {'help_text': 'Formato AAAA-MM-DD. Por defecto, hoy.'},
            'fecha_fin': {'help_text': 'Obligatoria si el estado es Finalizada.'},
            'motivo': {'help_text': 'Mínimo 5 caracteres.'},
            'estado': {'help_text': 'Activa o Finalizada.'},
        }

    def validate_motivo(self, value):
        value = (value or '').strip()
        if len(value) < 5:
            raise serializers.ValidationError('El motivo debe tener al menos 5 caracteres.')
        return value

    def validate(self, attrs):
        # Con PUT parcial algunos campos pueden no venir: se usan los actuales.
        def valor(campo):
            if campo in attrs:
                return attrs[campo]
            return getattr(self.instance, campo, None) if self.instance else None

        vehiculo = valor('vehiculo')
        fecha_inicio = valor('fecha_inicio')
        fecha_fin = valor('fecha_fin')
        estado = valor('estado') or Asignacion.ACTIVA

        errores = {}
        if fecha_inicio and fecha_fin and fecha_fin < fecha_inicio:
            errores['fecha_fin'] = 'La fecha de término no puede ser anterior a la fecha de inicio.'

        if estado == Asignacion.FINALIZADA and not fecha_fin:
            errores['fecha_fin'] = 'Para finalizar una asignación debes indicar la fecha de término.'

        # Regla de negocio: un vehículo solo puede estar asignado a un empleado a la vez
        if estado == Asignacion.ACTIVA and vehiculo:
            ocupado = (
                Asignacion.objects
                .filter(vehiculo=vehiculo, estado=Asignacion.ACTIVA)
                .exclude(pk=self.instance.pk if self.instance else None)
                .select_related('empleado')
                .first()
            )
            if ocupado:
                errores['vehiculo'] = (
                    f'Este vehículo ya está asignado a {ocupado.empleado} '
                    f'(asignación #{ocupado.id}). Finaliza esa asignación primero.'
                )

        if errores:
            raise serializers.ValidationError(errores)
        return attrs
