from rest_framework.generics import ListAPIView
from rest_framework.permissions import IsAuthenticated
from core.permissions import IsAdminRole
from modules.logs.domain.models import AuditLog, LogSeverity
from modules.logs.api.serializers import AuditLogSerializer
from modules.logs.services.log_service import LogService
from django.db.models import Q, Count, Avg

class AuditLogListView(ListAPIView):
    """Lists audit logs with optional filtering by severity and user."""
    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated, IsAdminRole]

    def get_queryset(self, incluir_severidad=True):
        severity = self.request.query_params.get('severity') if incluir_severidad else None
        user = self.request.query_params.get('user', '').strip() or None
        service = LogService()
        registros = service.get_logs(severity=severity, user_identifier=user)
        metodo = self.request.query_params.get('method')
        busqueda = self.request.query_params.get('search', '').strip()
        if metodo:
            registros = registros.filter(method=metodo)
        if busqueda:
            registros = registros.filter(Q(path__icontains=busqueda) | Q(message__icontains=busqueda)
                                         | Q(user_identifier__icontains=busqueda) | Q(ip_address__icontains=busqueda))
        return registros.order_by('-timestamp', '-id')

    def list(self, request, *args, **kwargs):
        registros = self.filter_queryset(self.get_queryset())
        pagina = self.paginate_queryset(registros)
        respuesta = self.get_paginated_response(self.get_serializer(pagina, many=True).data)
        respuesta.data['resumen'] = registros.aggregate(
            total=Count('id'), errores=Count('id', filter=Q(status_code__gte=500)),
            advertencias=Count('id', filter=Q(status_code__gte=400, status_code__lt=500)),
            duracion_media_ms=Avg('duration_ms'))
        # Conteo por severidad con los demás filtros, para que el filtro de severidad no lo anule
        conteo = dict(self.get_queryset(incluir_severidad=False).order_by()
                      .values_list('severity').annotate(total=Count('id')))
        respuesta.data['resumen']['por_severidad'] = {valor: conteo.get(valor, 0) for valor in LogSeverity.values}
        respuesta.data['opciones'] = {
            'severidades': list(LogSeverity.values),
            'metodos': list(AuditLog.objects.order_by('method').values_list('method', flat=True).distinct()),
        }
        return respuesta
