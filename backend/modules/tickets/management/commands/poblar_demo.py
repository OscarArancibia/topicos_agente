"""Puebla la base con dispositivos y tickets de demostración.

    python backend/manage.py poblar_demo

Se puede repetir: los dispositivos se identifican por su nombre y los tickets por
título + dispositivo, así que una segunda ejecución no duplica filas. No borra ni
modifica datos existentes.

Los tickets que no están pendientes se diagnostican con el pipeline entrenado del
módulo NLP (categoría, probabilidad y tiempo reales). Si el modelo no está
disponible, quedan sin categoría.
"""
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from modules.tickets.domain.models import (
    Dispositivo,
    DispositivoDetalle,
    DispositivoEstado,
    Ticket,
    TicketEstado,
    Usuario,
)

OP, OBS, MANT = DispositivoEstado.OPERATIVO, DispositivoEstado.EN_OBSERVACION, DispositivoEstado.EN_MANTENIMIENTO

# nombre, tipo, ubicación, estado, IP, MAC, notas
DISPOSITIVOS = [
    ('RT-CORE-LIMA', 'Router', 'Lima - Sede Central', OP, '10.10.0.1', '00:1A:2B:10:00:01', 'Router de borde principal.'),
    ('SW-CORE-01', 'Switch', 'Lima - Sede Central', OP, '10.10.0.2', '00:1A:2B:10:00:02', 'Switch de núcleo, rack A.'),
    ('SW-PISO2-01', 'Switch', 'Lima - Piso 2', OP, '10.10.2.2', '00:1A:2B:10:02:02', 'Switch de acceso del piso 2.'),
    ('AP-PISO2-01', 'Access Point (WiFi)', 'Lima - Piso 2', OBS, '10.10.2.10', '00:1A:2B:10:02:10', 'Quejas de cobertura en la sala de reuniones.'),
    ('AP-PISO3-01', 'Access Point (WiFi)', 'Lima - Piso 3', OP, '10.10.3.10', '00:1A:2B:10:03:10', ''),
    ('SRV-DHCP-01', 'Servidor DNS / DHCP', 'Lima - Centro de datos', OBS, '10.10.0.53', '00:1A:2B:10:00:53', 'Pool de la VLAN 20 casi lleno.'),
    ('FW-LIMA-01', 'Firewall / Gateway', 'Lima - Centro de datos', OP, '10.10.0.254', '00:1A:2B:10:00:FE', ''),
    ('RT-AQP-01', 'Router', 'Arequipa - Sucursal', OP, '10.20.0.1', '00:1A:2B:20:00:01', 'Enlace MPLS con Lima.'),
    ('SW-AQP-01', 'Switch', 'Arequipa - Sucursal', OP, '10.20.0.2', '00:1A:2B:20:00:02', ''),
    ('AP-AQP-01', 'Access Point (WiFi)', 'Arequipa - Sucursal', MANT, '10.20.0.10', '00:1A:2B:20:00:10', 'En cambio de firmware.'),
    ('RT-CUSCO-01', 'Router', 'Cusco - Oficina', OP, '10.30.0.1', '00:1A:2B:30:00:01', ''),
    ('AP-LAB-01', 'Access Point (WiFi)', 'Laboratorio', OP, '10.10.9.10', '00:1A:2B:10:09:10', 'Laboratorio de cómputo.'),
]

P, D, E, R = (TicketEstado.PENDIENTE_DIAGNOSTICO, TicketEstado.DIAGNOSTICADO,
              TicketEstado.EN_PROCESO, TicketEstado.RESUELTO)

# dispositivo, título, descripción, estado, prioridad, técnico, comentario, días atrás
TICKETS = [
    ('AP-PISO2-01', 'Wi-Fi lento en sala de reuniones',
     'Los usuarios de la sala de reuniones del piso 2 reportan que el Wi-Fi está muy lento en horas punta; '
     'hay más de 40 clientes conectados al mismo punto de acceso y el canal está saturado.',
     E, 'Alta', 'jperez', 'Se revisa cambio de canal a 5 GHz.', 1),
    ('AP-PISO2-01', 'Señal débil al fondo del piso 2',
     'En las oficinas del fondo del piso 2 la señal Wi-Fi llega con -86 dBm y las laptops se desconectan.',
     D, 'Media', None, None, 3),
    ('AP-PISO2-01', 'Desconexiones intermitentes del Wi-Fi',
     'Los equipos se desconectan del Wi-Fi cada pocos minutos y la intensidad de señal es baja.',
     P, None, None, None, 0),
    ('SRV-DHCP-01', 'Equipos sin dirección IP',
     'Varias computadoras del piso 3 no obtienen dirección IP del servidor DHCP y quedan con una IP 169.254.x.x.',
     E, 'Alta', 'mrojas', 'Se amplía el pool de la VLAN 20.', 2),
    ('SRV-DHCP-01', 'Conflicto de direcciones IP',
     'Dos impresoras reciben la misma dirección IP del DHCP; el pool parece agotado y hay concesiones duplicadas.',
     R, 'Media', 'mrojas', 'Se limpiaron concesiones vencidas y se reservaron IP para impresoras.', 12),
    ('SRV-DHCP-01', 'Consultas DNS sospechosas',
     'El servidor DNS registra miles de consultas a dominios desconocidos desde un mismo equipo, posible malware '
     'o exfiltración por DNS.',
     D, 'Alta', None, None, 4),
    ('FW-LIMA-01', 'Resolución DNS redirigida',
     'Al visitar el portal del banco desde la red interna el DNS devuelve una IP distinta a la oficial; posible '
     'envenenamiento de caché DNS.',
     E, 'Alta', 'lquispe', 'Se vació la caché y se activó DNSSEC en el resolver.', 5),
    ('FW-LIMA-01', 'Tráfico DNS a servidores no autorizados',
     'Se detectan equipos que usan servidores DNS externos no autorizados, saltándose el filtrado del firewall.',
     R, 'Media', 'lquispe', 'Se bloqueó el puerto 53 saliente salvo para el resolver interno.', 20),
    ('RT-CORE-LIMA', 'Latencia alta hacia internet',
     'La latencia hacia internet subió a 350 ms y hay pérdida de paquetes del 8% en el enlace principal.',
     E, 'Alta', 'jperez', 'Se abrió incidencia con el proveedor.', 1),
    ('RT-CORE-LIMA', 'Videollamadas entrecortadas',
     'Las videollamadas se cortan y el ping al gateway tiene picos de 200 ms con jitter elevado.',
     D, 'Media', None, None, 6),
    ('RT-CORE-LIMA', 'Revisión de rendimiento mensual',
     'Revisión mensual del enlace: latencia de 18 ms, sin pérdida de paquetes y utilización del 35%; todo normal.',
     R, 'Baja', 'jperez', 'Sin hallazgos.', 30),
    ('SW-CORE-01', 'Lentitud en aplicaciones internas',
     'El acceso al ERP desde el piso 1 tarda mucho; el tiempo de respuesta y la latencia en la red interna son altos.',
     P, None, None, None, 0),
    ('SW-CORE-01', 'Puerto con errores CRC',
     'El puerto Gi1/0/24 muestra errores y retransmisiones; las transferencias hacia el servidor de archivos son lentas.',
     E, 'Media', 'acastro', 'Se reemplazará el patch cord.', 2),
    ('SW-PISO2-01', 'Sin conexión en escritorio 2B',
     'El escritorio 2B no tiene conexión de red y no obtiene IP; el cable parece estar bien.',
     P, None, None, None, 1),
    ('SW-PISO2-01', 'Red estable tras mantenimiento',
     'Después del mantenimiento la red del piso 2 funciona normal: latencia de 5 ms y sin pérdida de paquetes.',
     R, 'Baja', 'acastro', 'Cierre tras verificación.', 15),
    ('AP-PISO3-01', 'Cobertura insuficiente en piso 3',
     'En el área de contabilidad del piso 3 la señal Wi-Fi es de -90 dBm y los equipos están lejos del punto de acceso.',
     D, 'Media', None, None, 7),
    ('AP-PISO3-01', 'Wi-Fi saturado durante capacitación',
     'Durante la capacitación 60 personas se conectaron al mismo AP; la utilización del canal llegó al 90%.',
     R, 'Media', 'jperez', 'Se agregó un AP temporal.', 25),
    ('RT-AQP-01', 'Enlace MPLS con alta latencia',
     'Desde Arequipa la latencia hacia Lima es de 280 ms y hay pérdida de paquetes del 5%.',
     E, 'Alta', 'mrojas', 'Proveedor revisa el circuito.', 3),
    ('RT-AQP-01', 'Caída del enlace a Lima',
     'La sucursal de Arequipa perdió conexión con Lima durante 20 minutos; el sistema de ventas no respondía.',
     R, 'Alta', 'mrojas', 'Corte del proveedor; servicio restablecido.', 18),
    ('SW-AQP-01', 'Lentitud general en Arequipa',
     'Los usuarios de Arequipa reportan que todo está lento: abrir carpetas compartidas tarda minutos.',
     P, None, None, None, 0),
    ('AP-AQP-01', 'Wi-Fi caído en sucursal Arequipa',
     'El punto de acceso de Arequipa no emite la red Wi-Fi desde la actualización de firmware.',
     E, 'Alta', 'lquispe', 'Se revierte el firmware.', 1),
    ('AP-AQP-01', 'Señal débil en almacén',
     'En el almacén de Arequipa los lectores de código de barras pierden señal; RSSI de -88 dBm.',
     D, 'Media', None, None, 9),
    ('RT-CUSCO-01', 'Equipos no reciben IP en Cusco',
     'En la oficina de Cusco las laptops nuevas no obtienen dirección IP por DHCP.',
     P, None, None, None, 2),
    ('RT-CUSCO-01', 'Funcionamiento normal tras reinicio',
     'Tras reiniciar el router la conexión de Cusco funciona normal, latencia de 25 ms y sin pérdida de paquetes.',
     R, 'Baja', 'acastro', 'Monitoreo sin incidencias.', 10),
    ('AP-LAB-01', 'Laboratorio sin internet',
     'El laboratorio de cómputo se quedó sin internet; los equipos se conectan al Wi-Fi pero no navegan.',
     P, None, None, None, 0),
    ('AP-LAB-01', 'Congestión Wi-Fi en el laboratorio',
     'Con 35 alumnos conectados el Wi-Fi del laboratorio se vuelve inutilizable; el canal está congestionado.',
     D, 'Media', None, None, 5),
    ('Router-Demo', 'Pérdida de paquetes en laboratorio',
     'El router del laboratorio muestra pérdida de paquetes del 10% y latencia de 300 ms hacia el servidor.',
     E, 'Media', 'jperez', 'Se revisa la configuración de QoS.', 4),
    ('Router Cisco', 'Dominio phishing resuelto en piso 4',
     'Un usuario del piso 4 reporta que un dominio parecido al de la empresa resuelve a una IP externa; posible '
     'suplantación por DNS.',
     D, 'Alta', None, None, 2),
]


class Command(BaseCommand):
    help = 'Puebla la base con dispositivos y tickets de demostración (idempotente).'

    @transaction.atomic
    def handle(self, *args, **options):
        dispositivos, nuevos_disp = self._dispositivos()
        tickets_nuevos, diagnosticados = self._tickets(dispositivos)
        self.stdout.write(self.style.SUCCESS(
            f'Dispositivos nuevos: {nuevos_disp} (total {Dispositivo.objects.count()}). '
            f'Tickets nuevos: {tickets_nuevos} (total {Ticket.objects.count()}), '
            f'{diagnosticados} diagnosticados con el modelo.'))

    def _dispositivos(self):
        nuevos = 0
        for nombre, tipo, ubicacion, estado, ip, mac, notas in DISPOSITIVOS:
            dispositivo, creado = Dispositivo.objects.get_or_create(
                nombre=nombre, defaults={'tipo': tipo, 'ubicacion': ubicacion})
            if creado:
                nuevos += 1
                DispositivoDetalle.objects.get_or_create(dispositivo=dispositivo, defaults={
                    'estado': estado, 'direccion_ip': ip, 'direccion_mac': mac, 'notas': notas})
        return {d.nombre: d for d in Dispositivo.objects.all()}, nuevos

    def _tickets(self, dispositivos):
        predecir = self._predictor()
        usuario = Usuario.objects.order_by('id').first()
        ahora = timezone.now()
        nuevos = diagnosticados = 0
        for indice, (disp, titulo, descripcion, estado, prioridad, tecnico, comentario, dias) in enumerate(TICKETS):
            dispositivo = dispositivos.get(disp)
            if dispositivo is None:
                self.stderr.write(f'Se omite «{titulo}»: no existe el dispositivo {disp}.')
                continue
            if Ticket.objects.filter(titulo=titulo, dispositivo=dispositivo).exists():
                continue
            campos = {}
            if estado != P and predecir is not None:
                campos = predecir(descripcion)
                diagnosticados += 1
            ticket = Ticket.objects.create(
                titulo=titulo, descripcion=descripcion, dispositivo=dispositivo, usuario=usuario,
                estado=estado, prioridad=prioridad, usuario_asignado=tecnico, comentario_tecnico=comentario,
                **campos)
            # fecha_creacion es auto_now_add: se ajusta después para repartir los tickets en el tiempo.
            fecha = ahora - timedelta(days=dias, hours=indice % 9, minutes=(indice * 17) % 60)
            Ticket.objects.filter(pk=ticket.pk).update(fecha_creacion=fecha)
            nuevos += 1
        return nuevos, diagnosticados

    def _predictor(self):
        """Diagnóstico real del pipeline entrenado; None si el modelo no está disponible."""
        from django.conf import settings

        from modules.nlp.adapters.modelo_entrenado import ModeloNoDisponible, cargar_pipeline, predecir_diagnostico

        try:
            pipeline = cargar_pipeline(str(settings.NLP_PIPELINE_PATH))
        except ModeloNoDisponible:
            self.stderr.write('Modelo NLP no disponible: los tickets quedan sin categoría.')
            return None
        return lambda texto: predecir_diagnostico(texto, pipeline)
