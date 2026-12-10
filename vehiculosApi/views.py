from vehiculosApp.models import Vehiculo, Detalle
from vehiculosApi.serializers import (
    VehiculoSerializer,
    VehiculoDetailSerializer,
    VehiculoDetalleInputSerializer,
    VehiculoConDetallesOutputSerializer,
    VehiculoDetalleOutputSerializer,
    VehiculoDeletionConflictSerializer,
    VehiculoEstadosListOutputSerializer,
)
from rest_framework.response import Response
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema, OpenApiExample, OpenApiResponse
from django.db import transaction
from django.db.models.deletion import RestrictedError
from vehiculosApp.estado_choices import estados
from vehiculosApi.permissions import (
    VehiculoDetailPermissions,
    VehiculoModuleViewPermission,
)
# Create your views here.


@extend_schema(
    tags=['Vehiculos'],
    summary='Consultar estados aceptados de vehículos',
    description=(
        'Devuelve los valores aceptados para el campo estado. Requiere '
        'autenticación y el permiso vehiculosApp.view_vehiculo.'
    ),
    responses={
        200: VehiculoEstadosListOutputSerializer,
        401: OpenApiResponse(description='Autenticación JWT requerida.'),
        403: OpenApiResponse(
            description='Permiso vehiculosApp.view_vehiculo requerido.'
        ),
    },
    examples=[
        OpenApiExample(
            name='Estados aceptados',
            value={
                'estados': [
                    {'valor': 'Bueno', 'descripcion': 'En buen estado'},
                    {
                        'valor': 'Intermedio',
                        'descripcion': 'Condiciones intermedias',
                    },
                    {'valor': 'Malas', 'descripcion': 'En malas condiciónes'},
                ],
            },
            response_only=True,
            status_codes=['200'],
        ),
    ],
)
@api_view(['GET'])
@permission_classes([IsAuthenticated, VehiculoModuleViewPermission])
def vehiculo_estados(request):
    return Response(
        {
            'estados': [
                {'valor': valor, 'descripcion': descripcion}
                for valor, descripcion in estados
            ],
        },
        status=status.HTTP_200_OK,
    )


@extend_schema(
    methods=['GET'],
    tags=['Vehiculos'],
    summary='Listar vehículos con sus detalles',
    request=None,
    responses={
        200: VehiculoConDetallesOutputSerializer(many=True),
        401: OpenApiResponse(description='Autenticación JWT requerida.'),
        403: OpenApiResponse(
            description=(
                'Se requieren vehiculosApp.view_vehiculo y '
                'vehiculosApp.view_detalle.'
            )
        ),
    },
)
@extend_schema(
    methods=['POST'],
    tags=['Vehiculos'],
    summary='Registrar vehículo y detalle',
    request=VehiculoDetalleInputSerializer,
    responses={
        200: VehiculoDetalleOutputSerializer,
        400: OpenApiResponse(description='Datos inválidos.'),
        401: OpenApiResponse(description='Autenticación JWT requerida.'),
        403: OpenApiResponse(
            description=(
                'Se requieren vehiculosApp.add_vehiculo y '
                'vehiculosApp.add_detalle.'
            )
        ),
    },
)
@extend_schema(
        tags=['Vehiculos'],
        summary='Listado y creación de vehiculos',
        description= '''
Permite:
1. Obtener todos los vehiculos.
2. Registrar un nuevo vehiculo.

''',
request=VehiculoDetalleInputSerializer,
responses={200: VehiculoDetalleInputSerializer},
examples=[
    OpenApiExample(
        name='Ejemplo de creación de vehiculo',
        description='Ejemplo de JSON para registrar un vehiculo',

        value=
            {
        "vehiculo": {
            "marca": "Alpine",
            "modelo": "A-110-50",
            "anio": 2012,
            "patente": "PP44FF",
        },
        "detalle":
            {
                "color": "Azul oscuro",
                "tipo_motor": "V6 N/A",
                "tipo_caja": "Paddle shifter 6 velocidades",
                "fecha_ultimo_servicio": "2026-09-27",
                "kilometraje": 21000,
                "estado": "Intermedio",
                "observaciones": "Desgaste notable de los frenos y suspensión"
            }

    },
    request_only=True

    ),
    OpenApiExample('Response',
                   value={
                       "vehiculo": {
                                   "marca": "Alpine",
                                   "modelo": "A-110-50",
                                   "anio": 2012,
                                   "patente": "PP44FF",

                               },
                               "detalle":
                                   {
                                       "color": "Azul oscuro",
                                       "tipo_motor": "V6 N/A",
                                       "tipo_caja": "Paddle shifter 6 velocidades",
                                       "fecha_ultimo_servicio": "2026-09-27",
                                       "kilometraje": 21000,
                                       "estado": "Intermedio",
                                       "observaciones": "Desgaste notable de los frenos y suspensión"
                                   }

                   },
                   request_only=True,
                   status_codes=['201']
                   )
]
)

@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated, VehiculoDetailPermissions])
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
        serializer = VehiculoSerializer(data = request.data.get("vehiculo"))
        det_serializer = VehiculoDetailSerializer(data = request.data.get("detalle"))
        serializer_valido = serializer.is_valid()
        det_serializer_valido = det_serializer.is_valid()
        if not serializer_valido or not det_serializer_valido:

            return Response({
                "vehiculo" : serializer.errors,
                "detalle" : det_serializer.errors,
            }, status= status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            vehiculo_guardado = serializer.save()
            detalle_guardado = det_serializer.save(vehiculo=vehiculo_guardado)

        return Response({
            "vehiculo" : VehiculoSerializer(vehiculo_guardado).data,
            "detalle" : VehiculoDetailSerializer(detalle_guardado).data,
            }, status=status.HTTP_200_OK)




@extend_schema(
        methods=['GET'],
        tags=['Vehiculos'],
        summary='Consultar vehículo y detalle',
        request=None,
        responses={
            200: VehiculoDetalleOutputSerializer,
            401: OpenApiResponse(description='Autenticación JWT requerida.'),
            403: OpenApiResponse(
                description=(
                    'Se requieren vehiculosApp.view_vehiculo y '
                    'vehiculosApp.view_detalle.'
                )
            ),
            404: OpenApiResponse(description='Vehículo no encontrado.'),
        },
)
@extend_schema(
        methods=['PUT'],
        tags=['Vehiculos'],
        summary='Actualizar vehículo y detalle',
        request=VehiculoDetalleInputSerializer,
        responses={
            200: VehiculoDetalleOutputSerializer,
            400: OpenApiResponse(description='Datos inválidos.'),
            401: OpenApiResponse(description='Autenticación JWT requerida.'),
            403: OpenApiResponse(
                description=(
                    'Se requieren vehiculosApp.change_vehiculo y '
                    'vehiculosApp.change_detalle.'
                )
            ),
            404: OpenApiResponse(description='Vehículo no encontrado.'),
        },
)
@extend_schema(
        methods=['DELETE'],
        tags=['Vehiculos'],
        summary='Eliminar vehículo y detalle',
        request=None,
        responses={
            204: OpenApiResponse(description='Vehículo eliminado.'),
            409: OpenApiResponse(
                response=VehiculoDeletionConflictSerializer,
                description=(
                    'La eliminación está bloqueada por registros relacionados. '
                    'Los tipos que actualmente pueden impedirla son Asignaciones '
                    'y Reparaciones. El detalle del vehículo y las relaciones '
                    'cliente-vehículo se eliminan en cascada.'
                ),
                examples=[
                    OpenApiExample(
                        name='Eliminación bloqueada',
                        value={
                            'detail': (
                                'No se puede eliminar el vehículo porque existen '
                                'registros relacionados.'
                            ),
                            'referencias': ['Asignaciones', 'Reparaciones'],
                        },
                        response_only=True,
                        status_codes=['409'],
                    ),
                ],
            ),
            401: OpenApiResponse(description='Autenticación JWT requerida.'),
            403: OpenApiResponse(
                description=(
                    'Se requieren vehiculosApp.delete_vehiculo y '
                    'vehiculosApp.delete_detalle.'
                )
            ),
            404: OpenApiResponse(description='Vehículo no encontrado.'),
        },
)
@extend_schema(
        tags=['Vehiculos'],
        summary='Gestión individual de vehiculos',
        description='''
Ṕermite operaciones CRUD sobre un vehiculo
en particular
''',
request=VehiculoDetalleInputSerializer,
responses={200: VehiculoDetalleInputSerializer},
examples=[
    OpenApiExample(
        name='Ejemplo de edición de vehiculo',
        description='Ejemplo de JSON para registrar un vehiculo',

        value=
            {
        "vehiculo": {
            "marca": "Alpine",
            "modelo": "A-110-50",
            "anio": 2012,
            "patente": "PP44FF",
        },
        "detalle":
            {
                "color": "Azul oscuro",
                "tipo_motor": "V6 N/A",
                "tipo_caja": "Paddle shifter 6 velocidades",
                "fecha_ultimo_servicio": "2026-09-27",
                "kilometraje": 21000,
                "estado": "Intermedio",
                "observaciones": "Desgaste notable de los frenos y suspensión"
            }

    },
    request_only=True

    ),
    OpenApiExample('Response',
                   value={
                       "vehiculo": {
                                   "marca": "Alpine",
                                   "modelo": "A-110-50",
                                   "anio": 2012,
                                   "patente": "PP44FF",

                               },
                               "detalle":
                                   {
                                       "color": "Azul oscuro",
                                       "tipo_motor": "V6 N/A",
                                       "tipo_caja": "Paddle shifter 6 velocidades",
                                       "fecha_ultimo_servicio": "2026-09-27",
                                       "kilometraje": 21000,
                                       "estado": "Intermedio",
                                       "observaciones": "Desgaste notable de los frenos y suspensión"
                                   }

                   },
                   request_only=True,
                   status_codes=['201']
                   )
]
)

@api_view(['GET', 'PUT', 'DELETE'])
@permission_classes([IsAuthenticated, VehiculoDetailPermissions])
def vehiculo_detalle(request, pk):
    dict = {}
    try:
        vehiculo = Vehiculo.objects.get(id=pk)
        detalle = Detalle.objects.get(vehiculo=vehiculo.id)
    except Vehiculo.DoesNotExist:
        return Response(status= status.HTTP_404_NOT_FOUND)

    if request.method == 'GET':
        serializer = VehiculoSerializer(vehiculo)
        detalle_serializer = VehiculoDetailSerializer(detalle)
        dict.update({'vehiculo': serializer.data, 'detalle': detalle_serializer.data})

        return Response(dict, status= status.HTTP_200_OK)

    elif request.method == 'PUT':
        vehiculo_data = request.data.get("vehiculo")
        detalle_data = request.data.get("detalle")
        detalle = Detalle.objects.filter(vehiculo=vehiculo).first()
        vehiculo_serializer = VehiculoSerializer(vehiculo, data=vehiculo_data)
        detalle_serializer = VehiculoDetailSerializer(detalle, data=detalle_data)
        vehiculo_valido = vehiculo_serializer.is_valid()
        detalle_valido = detalle_serializer.is_valid()

        if not vehiculo_valido or not detalle_valido:
            return Response(
                {
                    "vehiculo" : vehiculo_serializer.errors,
                    "detalle" : detalle_serializer.errors,
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        with transaction.atomic():
            vehiculo_guardado = vehiculo_serializer.save()
            detalle_guardado = detalle_serializer.save(vehiculo=vehiculo_guardado)

        return Response({
            "vehiculo" : VehiculoSerializer(vehiculo_guardado).data,
            "detalle" : VehiculoDetailSerializer(detalle_guardado).data,
        }, status=status.HTTP_200_OK)



    elif request.method == 'DELETE':
        try:
            vehiculo.delete()
        except RestrictedError as error:
            referencias = sorted({
                str(obj._meta.verbose_name_plural)
                for obj in error.restricted_objects
            })
            return Response(
                {
                    'detail': (
                        'No se puede eliminar el vehículo porque existen '
                        'registros relacionados.'
                    ),
                    'referencias': referencias,
                },
                status=status.HTTP_409_CONFLICT,
            )
        detalle.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
