from rest_framework import serializers
from vehiculosApp.models import Vehiculo, Detalle

class VehiculoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vehiculo
        fields = ['id', 'marca', 'modelo' ,'anio' ,'patente', 'creado']

class VehiculoDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = Detalle
        fields = ['color', 'tipo_motor', 'tipo_caja', 'creado', 'fecha_ultimo_servicio', 'kilometraje', 'estado', 'observaciones']

class VehiculoDetalleInputSerializer(serializers.Serializer):
    vehiculo = VehiculoSerializer()
    detalle = VehiculoDetailSerializer()


class VehiculoConDetallesOutputSerializer(serializers.Serializer):
    vehiculo = VehiculoSerializer()
    detalle = VehiculoDetailSerializer(many=True)


class VehiculoDetalleOutputSerializer(serializers.Serializer):
    vehiculo = VehiculoSerializer()
    detalle = VehiculoDetailSerializer()


class VehiculoDeletionConflictSerializer(serializers.Serializer):
    detail = serializers.CharField()
    referencias = serializers.ListField(child=serializers.CharField())


class VehiculoEstadosOutputSerializer(serializers.Serializer):
    valor = serializers.CharField()
    descripcion = serializers.CharField()


class VehiculoEstadosListOutputSerializer(serializers.Serializer):
    estados = VehiculoEstadosOutputSerializer(many=True)