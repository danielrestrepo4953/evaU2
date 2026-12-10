import re
from rest_framework import serializers
from clientesApp.models import Cliente
from clientesVehiculosApp.models import ClienteVehiculo

PATRON_TELEFONO = re.compile(r'^\+?[\d ]+$')


# ---------------------------------------------------------------------------
# CLIENTES (Mantenedor con protección de datos sensibles)
# ---------------------------------------------------------------------------

class ClientePublicSerializer(serializers.ModelSerializer):
    """Perfil Usuario: solo campos públicos/operacionales.
    Oculta correo, teléfono, dirección, saldo e imagen."""

    class Meta:
        model = Cliente
        fields = ['id', 'nombre', 'apellido', 'cargo']


class ClienteAdminSerializer(serializers.ModelSerializer):
    """Perfil Administrador: acceso completo a todos los campos, incluyendo datos sensibles."""

    class Meta:
        model = Cliente
        fields = ['id', 'nombre', 'apellido', 'correo', 'cargo', 'telefono', 'direccion', 'saldo']
        extra_kwargs = {
            'nombre': {'help_text': 'Nombre del cliente (mínimo 2 caracteres).'},
            'apellido': {'help_text': 'Apellido del cliente.'},
            'correo': {'help_text': 'Correo electrónico privado del cliente.'},
            'cargo': {'help_text': 'Cargo o ocupación del cliente.'},
            'telefono': {'help_text': 'Teléfono personal (8 a 12 dígitos).'},
            'direccion': {'help_text': 'Dirección particular del cliente.'},
            'saldo': {'help_text': 'Saldo financiero asociado al cliente.'},
        }

    def validate_nombre(self, value):
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError('El nombre debe tener al menos 2 caracteres.')
        return value

    def validate_telefono(self, value):
        if not value:
            return value
        value = value.strip()
        if not PATRON_TELEFONO.fullmatch(value):
            raise serializers.ValidationError(
                'El teléfono solo puede contener números, espacios y el signo +.'
            )
        digitos = re.sub(r'\D', '', value)
        if not 8 <= len(digitos) <= 12:
            raise serializers.ValidationError('El teléfono debe tener entre 8 y 12 dígitos.')
        return value

    def validate_saldo(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError('El saldo no puede ser un valor negativo.')
        return value


# ---------------------------------------------------------------------------
# CLIENTES - VEHÍCULOS (Transacción del negocio)
# ---------------------------------------------------------------------------

class ClienteVehiculoSerializer(serializers.ModelSerializer):
    """Transacción que asocia un Cliente con un Vehículo."""

    cliente_nombre = serializers.CharField(source='cliente.__str__', read_only=True)
    vehiculo_descripcion = serializers.CharField(source='vehiculo.__str__', read_only=True)

    class Meta:
        model = ClienteVehiculo
        fields = [
            'id', 'cliente', 'cliente_nombre', 'vehiculo',
            'vehiculo_descripcion', 'fecha_registro', 'observacion',
        ]
        read_only_fields = ['fecha_registro']
        extra_kwargs = {
            'cliente': {'help_text': 'ID del cliente dueño del vehículo.'},
            'vehiculo': {'help_text': 'ID del vehículo a asociar.'},
            'observacion': {'help_text': 'Observación o estado de la asociación.'},
        }

    def validate(self, attrs):
        cliente = attrs.get('cliente', getattr(self.instance, 'cliente', None))
        vehiculo = attrs.get('vehiculo', getattr(self.instance, 'vehiculo', None))

        if cliente and vehiculo:
            existe = (
                ClienteVehiculo.objects
                .filter(cliente=cliente, vehiculo=vehiculo)
                .exclude(pk=self.instance.pk if self.instance else None)
                .exists()
            )
            if existe:
                raise serializers.ValidationError({
                    'vehiculo': 'Este vehículo ya se encuentra asociado a este cliente.'
                })
        return attrs