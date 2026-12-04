from django.shortcuts import render
from vehiculosApp.models import Vehiculo, Detalle
from django.http import JsonResponse
from vehiculosApi.serializers import VehiculoSerializer, VehiculoDetailSerializer
from rest_framework.response import Response
from rest_framework import status
from rest_framework.decorators import api_view
# Create your views here.

def vehiculos_list(request):
    vehiculos = Vehiculo.objects.all()
    data = {'vehiculos' : list(
        vehiculos.values('marca', 'modelo', 'anio', 'patente', 'imagen', 'creado')
    )}

    return JsonResponse(data)

@api_view(['GET', 'POST'])
def vehiculos_listado(request):
    if request.method == 'GET':
        list = []
        vehiculos = Vehiculo.objects.all()
        detalle = Detalle.objects.all()
        for vehiculo_s in vehiculos:
            dict = {}
            detalle_vehiculo = detalle.filter(vehiculo=vehiculo_s.id)
            print(detalle_vehiculo)
            serializer= VehiculoSerializer(vehiculo_s)
            detalle_serializer = VehiculoDetailSerializer(detalle_vehiculo, many = True)
            dict.update({'vehiculo' : serializer.data, 'detalle' : detalle_serializer.data})
            list.append(dict)
        return Response(list, status= status.HTTP_200_OK)

        

    elif request.method == 'POST':
        serializer = VehiculoSerializer(data = request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status= status.HTTP_201_CREATED)
        return Response(serializer.errors, status= status.HTTP_400_BAD_REQUEST)


@api_view(['GET', 'PUT', 'DELETE'])
def vehiculo_detalle(request, pk):
    try:
        vehiculo = Vehiculo.objects.get(id=pk)
    except Vehiculo.DoesNotExist:
        return Response(status= status.HTTP_404_NOT_FOUND)

    if request.method == 'GET':
        serializer = VehiculoSerializer(vehiculo)
        return Response(serializer.data)

    elif request.method == 'PUT':
        serializer = VehiculoSerializer(vehiculo, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status= status.HTTP_400_BAD_REQUEST)

    elif request.method == 'DELETE':
        vehiculo.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    