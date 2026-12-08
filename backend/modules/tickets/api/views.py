from django.db.models import Q
from rest_framework.generics import ListCreateAPIView, RetrieveUpdateAPIView
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from core.pagination import PageSizePagination
from modules.tickets.domain.models import Dispositivo, DispositivoEstado, Ticket, TIPOS_DISPOSITIVO
from modules.tickets.api.filters import filter_tickets
from modules.tickets.api.serializers import (
    DispositivoSerializer, EdicionDispositivoSerializer, RegistroDispositivoSerializer, TicketSerializer,
)
from modules.tickets.services.dispositivo_service import actualizar_dispositivo, registrar_dispositivo
from modules.tickets.services.usuario_service import resolver_usuario_negocio

class TicketListCreateView(ListCreateAPIView):
    """
    GET  -> UC-BE-02: consulta paginada con filtros categoria, prioridad, estado, fechaInicio y fechaFin.
    POST -> UC-BE-01: registra un ticket con estado inicial PENDIENTE_DIAGNOSTICO.
    """
    serializer_class = TicketSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = PageSizePagination

    def get_queryset(self):
        queryset = Ticket.objects.select_related('usuario', 'dispositivo')
        return filter_tickets(queryset, self.request.query_params)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        usuario = serializer.validated_data.get('usuario') or resolver_usuario_negocio(request.user)
        serializer.save(usuario=usuario)
        return Response({"success": True, "data": serializer.data}, status=status.HTTP_201_CREATED)

class DispositivoListCreateView(ListCreateAPIView):
    """
    GET  -> catálogo de dispositivos (sin paginar, lo usa también el formulario de tickets).
            Filtros opcionales: busqueda (nombre, IP o ubicación), tipo y estado.
    POST -> registra un dispositivo con su detalle de inventario.
    """
    serializer_class = DispositivoSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        queryset = Dispositivo.objects.select_related('detalle').order_by('nombre')
        params = self.request.query_params
        busqueda = params.get('busqueda', '').strip()
        if busqueda:
            queryset = queryset.filter(
                Q(nombre__icontains=busqueda) | Q(ubicacion__icontains=busqueda) | Q(detalle__direccion_ip__icontains=busqueda)
            )
        if params.get('tipo'):
            queryset = queryset.filter(tipo=params['tipo'])
        if params.get('estado'):
            queryset = queryset.filter(detalle__estado=params['estado'])
        return queryset

    def create(self, request, *args, **kwargs):
        entrada = RegistroDispositivoSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        datos = entrada.validated_data
        dispositivo = registrar_dispositivo(
            nombre=datos['nombre'], tipo=datos['tipo'], ubicacion=datos.get('ubicacion'),
            estado=datos['estado'], direccion_ip=datos.get('ip'), direccion_mac=datos.get('mac'),
            notas=datos.get('notas', ''),
        )
        return Response({"success": True, "data": DispositivoSerializer(dispositivo).data}, status=status.HTTP_201_CREATED)


class DispositivoDetalleView(RetrieveUpdateAPIView):
    """
    GET   -> un dispositivo con su detalle de inventario.
    PATCH -> edita nombre, estado, IP, ubicación o notas (la MAC y el tipo son de solo lectura).
    """
    serializer_class = DispositivoSerializer
    permission_classes = [IsAuthenticated]
    queryset = Dispositivo.objects.select_related('detalle')
    http_method_names = ['get', 'patch', 'head', 'options']

    def update(self, request, *args, **kwargs):
        dispositivo = self.get_object()
        entrada = EdicionDispositivoSerializer(dispositivo, data=request.data, partial=True)
        entrada.is_valid(raise_exception=True)
        actualizado = actualizar_dispositivo(dispositivo, entrada.validated_data)
        return Response({"success": True, "data": DispositivoSerializer(actualizado).data})


class DispositivoOpcionesView(APIView):
    """Valores válidos para el formulario y los filtros del inventario."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        existentes = Dispositivo.objects.exclude(tipo__isnull=True).exclude(tipo='').values_list('tipo', flat=True).distinct()
        tipos = TIPOS_DISPOSITIVO + sorted(set(existentes) - set(TIPOS_DISPOSITIVO))
        return Response({
            'tipos': tipos,
            'tiposRegistro': TIPOS_DISPOSITIVO,
            'estados': [{'valor': valor, 'etiqueta': etiqueta} for valor, etiqueta in DispositivoEstado.choices],
        })
