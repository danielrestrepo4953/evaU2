from rest_framework import serializers
from vehiculosApp.models import Vehiculo, Detalle

class VehiculoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vehiculo
        fields = ['id', 'marca', 'modelo' ,'anio' ,'patente','imagen', 'creado']

class VehiculoDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = Detalle
        fields = ['color', 'tipo_motor', 'tipo_caja', 'creado', 'fecha_ultimo_servicio', 'kilometraje', 'estado', 'observaciones']