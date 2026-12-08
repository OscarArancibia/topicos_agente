"""Casos de uso del inventario de dispositivos de red."""
from django.db import transaction
from modules.tickets.domain.models import Dispositivo, DispositivoDetalle


@transaction.atomic
def registrar_dispositivo(*, nombre: str, tipo: str, ubicacion: str | None, estado: str,
                          direccion_ip: str | None, direccion_mac: str | None, notas: str) -> Dispositivo:
    """Crea el dispositivo (tabla compartida) y su detalle de inventario en una sola transacción."""
    dispositivo = Dispositivo.objects.create(nombre=nombre, tipo=tipo, ubicacion=ubicacion)
    DispositivoDetalle.objects.create(
        dispositivo=dispositivo, estado=estado, direccion_ip=direccion_ip,
        direccion_mac=direccion_mac, notas=notas,
    )
    return Dispositivo.objects.select_related('detalle').get(pk=dispositivo.pk)
