from django.urls import path
from modules.tickets.api.views import DispositivoListCreateView, DispositivoOpcionesView

urlpatterns = [
    path('', DispositivoListCreateView.as_view(), name='dispositivos-list-create'),
    path('opciones/', DispositivoOpcionesView.as_view(), name='dispositivos-opciones'),
]
