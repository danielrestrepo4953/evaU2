from rest_framework import serializers
from repuestosApp.models import repuestos


class RepuestoPublicSerializer(serializers.ModelSerializer):
    class Meta:
        model = repuestos
        fields = ['id', 'codigo', 'nombre', 'precio', 'stock']
        fields = ['id', 'codigo', 'nombre', 'precio', 'stock']


class RepuestoAdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = repuestos
        fields = ['id', 'codigo', 'nombre', 'detalle', 'precio', 'stock', 'imagen', 'creado']
        read_only_fields = ['id', 'creado']
