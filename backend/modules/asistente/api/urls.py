from django.urls import path

from modules.asistente.api.views import (
    ConsultaAsistenteView,
    DetalleEjecucionAsistenteView,
    EjecucionesAsistenteView,
    HerramientasAsistenteView,
)

urlpatterns = [
    path('consultar/', ConsultaAsistenteView.as_view(), name='asistente-consultar'),
    path('herramientas/', HerramientasAsistenteView.as_view(), name='asistente-herramientas'),
    path('ejecuciones/', EjecucionesAsistenteView.as_view(), name='asistente-ejecuciones'),
    path('ejecuciones/<int:pk>/', DetalleEjecucionAsistenteView.as_view(), name='asistente-ejecucion'),
]
