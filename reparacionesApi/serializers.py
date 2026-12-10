from rest_framework import serializers
from repuestosApp.models import repuestos
from vehiculosApp.models import Vehiculo, Detalle
from reparacionesApp.models import Reparacion, RepuestoUtilizado

class RepuestoSerializer(serializers.ModelSerializer):
    class Meta:
        model = repuestos
        fields = ['id','codigo', 'nombre']


class VehiculoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vehiculo
        fields = [ 'id','marca', 'modelo' ,'anio' ,'patente']
        ref_name = 'ReparacionesVehiculo'

class VehiculoDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = Detalle
        fields = [
            'id',
            'color',
            'tipo_motor',
            'tipo_caja',
            'fecha_ultimo_servicio',
            'kilometraje',
            'estado',
            'observaciones',
        ]

class VehiculoDetalleInputSerializer(serializers.Serializer):
    vehiculo = VehiculoSerializer()
    detalle = VehiculoDetailSerializer()

class VehiculoDetalleOutputSerializer(serializers.Serializer):
    vehiculo = VehiculoSerializer()
    detalle = VehiculoDetailSerializer()

class ReparacionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Reparacion
        fields = ['id', 'detalle', 'fecha', 'vehiculo_id']


class ReparacionInputSerializer(serializers.Serializer):
    vehiculo_id = serializers.PrimaryKeyRelatedField(
        queryset=Vehiculo.objects.all(),
        source='vehiculo',
    )
    detalle = serializers.CharField(max_length=255)


class RepuestoUtilizadoInputSerializer(serializers.Serializer):
    repuesto_id = serializers.PrimaryKeyRelatedField(
        queryset=repuestos.objects.all(),
        source='repuesto',
    )
    cantidad = serializers.IntegerField(min_value=1)


def _validate_repuestos_unicos(repuestos_utilizados):
    repuesto_ids = [item['repuesto'].pk for item in repuestos_utilizados]
    if len(repuesto_ids) != len(set(repuesto_ids)):
        raise serializers.ValidationError(
            'No se puede repetir un repuesto en la misma reparación.'
        )
    return repuestos_utilizados


class ReparacionRegistroInputSerializer(serializers.Serializer):
    reparacion = ReparacionInputSerializer()
    repuestos_utilizados = RepuestoUtilizadoInputSerializer(
        many=True,
        required=False,
        allow_empty=True,
    )

    def validate_repuestos_utilizados(self, repuestos_utilizados):
        return _validate_repuestos_unicos(repuestos_utilizados)


class ReparacionActualizarDetalleSerializer(serializers.Serializer):
    detalle = serializers.CharField(max_length=255, required=False)


class ReparacionActualizarInputSerializer(serializers.Serializer):
    reparacion = ReparacionActualizarDetalleSerializer(required=False)
    repuestos_utilizados = RepuestoUtilizadoInputSerializer(
        many=True,
        required=False,
        allow_empty=True,
    )

    def validate_repuestos_utilizados(self, repuestos_utilizados):
        return _validate_repuestos_unicos(repuestos_utilizados)

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError(
                'Debe enviar el detalle de la reparación o los repuestos utilizados.'
            )
        if 'reparacion' in attrs and not attrs['reparacion']:
            raise serializers.ValidationError({
                'reparacion': 'Debe incluir al menos un campo para actualizar.'
            })
        return attrs


class RepuestosUtilizadosSerializer(serializers.ModelSerializer):
    class Meta:
        model = RepuestoUtilizado
        fields = ['cantidad', 'reparacion_id', 'repuesto_id']


class RepuestoUtilizadoOutputSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source='repuesto.id', read_only=True)
    codigo = serializers.CharField(source='repuesto.codigo', read_only=True)
    nombre = serializers.CharField(source='repuesto.nombre', read_only=True)

    class Meta:
        model = RepuestoUtilizado
        fields = ['id', 'codigo', 'nombre', 'cantidad']


class ReparacionConRepuestosSerializer(serializers.Serializer):
    reparacion = ReparacionSerializer()
    repuestos_utilizados = RepuestoUtilizadoOutputSerializer(many=True)

class VehiculoConReparacionesSerializer(serializers.Serializer):
    vehiculo = VehiculoSerializer()
    reparaciones = ReparacionConRepuestosSerializer(many=True)

class VehiculoDetalleDeleteSerializer(serializers.Serializer):
    vehiculo_id = serializers.IntegerField()
    detalle_id = serializers.IntegerField()

class endpoint1serializer(serializers.Serializer):
    vehiculo = VehiculoSerializer()
    detalle = VehiculoDetailSerializer()
    reparaciones = ReparacionSerializer(many=True)
    repuestos_utilizados = RepuestosUtilizadosSerializer(many=True)
    