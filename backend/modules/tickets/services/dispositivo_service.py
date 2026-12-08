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


@transaction.atomic
def actualizar_dispositivo(dispositivo: Dispositivo, cambios: dict) -> Dispositivo:
    """
    Actualiza los campos editables. La MAC y el tipo no se modifican.
    Los dispositivos previos al inventario reciben su detalle en la primera edición.
    """
    campos_base = [campo for campo in ('nombre', 'ubicacion') if campo in cambios]
    for campo in campos_base:
        setattr(dispositivo, campo, cambios[campo])
    if campos_base:
        dispositivo.save(update_fields=campos_base)

    detalle, _ = DispositivoDetalle.objects.select_for_update().get_or_create(dispositivo=dispositivo)
    traduccion = {'estado': 'estado', 'ip': 'direccion_ip', 'notas': 'notas'}
    campos_detalle = [columna for clave, columna in traduccion.items() if clave in cambios]
    for clave, columna in traduccion.items():
        if clave in cambios:
            setattr(detalle, columna, cambios[clave])
    if campos_detalle:
        detalle.save(update_fields=campos_detalle)
    return Dispositivo.objects.select_related('detalle').get(pk=dispositivo.pk)
