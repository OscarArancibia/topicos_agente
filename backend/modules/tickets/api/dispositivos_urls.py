from django.urls import path
from modules.tickets.api.views import DispositivoDetalleView, DispositivoListCreateView, DispositivoOpcionesView

urlpatterns = [
    path('', DispositivoListCreateView.as_view(), name='dispositivos-list-create'),
    path('opciones/', DispositivoOpcionesView.as_view(), name='dispositivos-opciones'),
    path('<int:pk>/', DispositivoDetalleView.as_view(), name='dispositivos-detalle'),
]
