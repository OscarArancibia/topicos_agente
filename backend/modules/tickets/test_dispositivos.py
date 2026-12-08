"""Pruebas del inventario de dispositivos: alta, validaciones, filtros y opciones."""
from io import StringIO
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import connection
from django.test import TransactionTestCase
from rest_framework.test import APIClient
from modules.autenticacion.domain.models import AuditLog, UserProfile
from modules.tickets.domain.models import Dispositivo, DispositivoDetalle, Ticket, Usuario

URL = '/api/v1/dispositivos/'


class BaseDispositivos(TransactionTestCase):
    """Preparación común: tablas de negocio y cliente autenticado (sin pruebas propias)."""

    def setUp(self):
        # Las tablas de negocio (managed=False) se crean con el comando del proyecto.
        call_command('preparar_base', stdout=StringIO())
        usuario = get_user_model().objects.create_user(username='inventario', password='clave-de-prueba')
        UserProfile.objects.create(user=usuario, role='ADMIN')
        self.cliente = APIClient()
        self.cliente.force_authenticate(usuario)

    def tearDown(self):
        # El runner no elimina tablas con managed=False.
        with connection.schema_editor() as editor:
            for modelo in [Ticket, Dispositivo, Usuario, AuditLog]:
                editor.delete_model(modelo)

    def registrar(self, **cambios):
        datos = {'nombre': 'Router Cisco RV340', 'tipo': 'Router', 'estado': 'EN_OBSERVACION',
                 'ip': '192.168.10.1', 'mac': '00-1a-2b-3c-4d-10', 'ubicacion': ' Piso 3 · Rack A ', 'notas': 'VLAN 10'}
        datos.update(cambios)
        return self.cliente.post(URL, datos, format='json')


class PruebasDispositivos(BaseDispositivos):
    def test_registra_dispositivo_con_detalle(self):
        respuesta = self.registrar()
        self.assertEqual(respuesta.status_code, 201, respuesta.content)
        datos = respuesta.json()['data']
        self.assertEqual(datos['mac'], '00:1A:2B:3C:4D:10')
        self.assertEqual(datos['ubicacion'], 'Piso 3 · Rack A')
        self.assertEqual(datos['estado'], 'EN_OBSERVACION')
        self.assertIsNotNone(datos['fechaRegistro'])
        self.assertEqual(DispositivoDetalle.objects.get().dispositivo.nombre, 'Router Cisco RV340')

    def test_campos_opcionales_y_estado_por_defecto(self):
        respuesta = self.cliente.post(URL, {'nombre': 'Switch Core', 'tipo': 'Switch', 'ip': '', 'mac': ''}, format='json')
        self.assertEqual(respuesta.status_code, 201, respuesta.content)
        datos = respuesta.json()['data']
        self.assertEqual(datos['estado'], 'OPERATIVO')
        self.assertIsNone(datos['ip'])
        self.assertIsNone(datos['mac'])
        # Varias altas sin IP ni MAC no chocan con la restricción de unicidad
        self.assertEqual(self.cliente.post(URL, {'nombre': 'Switch 2', 'tipo': 'Switch'}, format='json').status_code, 201)

    def test_rechaza_datos_invalidos_o_duplicados(self):
        self.assertEqual(self.registrar().status_code, 201)
        casos = [
            {'nombre': 'router cisco rv340', 'ip': '10.0.0.9', 'mac': ''},   # nombre repetido
            {'nombre': 'Otro', 'ip': '192.168.10.1', 'mac': ''},             # IP repetida
            {'nombre': 'Otro', 'ip': '', 'mac': '00:1A:2B:3C:4D:10'},        # MAC repetida
            {'nombre': 'Otro', 'ip': '999.1.1.1', 'mac': ''},                # IP inválida
            {'nombre': 'Otro', 'ip': '', 'mac': '00:1A:2B'},                 # MAC inválida
            {'nombre': 'Otro', 'ip': '', 'mac': '', 'tipo': 'Impresora'},    # tipo fuera del catálogo
            {'nombre': '  ', 'ip': '', 'mac': ''},                           # nombre vacío
        ]
        for caso in casos:
            with self.subTest(caso=caso):
                self.assertEqual(self.registrar(**caso).status_code, 400)
        self.assertEqual(Dispositivo.objects.count(), 1)

    def test_lista_filtra_y_conserva_dispositivos_previos(self):
        Dispositivo.objects.create(nombre='Router-Demo', tipo='Router', ubicacion='Laboratorio')
        self.registrar()
        self.registrar(nombre='AP WiFi Sala B', tipo='Access Point (WiFi)', estado='OPERATIVO', ip='192.168.20.45', mac='', ubicacion='Auditorio')
        todos = self.cliente.get(URL).json()
        self.assertEqual(len(todos), 3)
        previo = next(d for d in todos if d['nombre'] == 'Router-Demo')
        self.assertIsNone(previo['estado'])
        # El orden exacto depende de la intercalación del motor (SQLite vs PostgreSQL)
        self.assertCountEqual([d['nombre'] for d in self.cliente.get(URL, {'tipo': 'Router'}).json()], ['Router Cisco RV340', 'Router-Demo'])
        self.assertEqual([d['nombre'] for d in self.cliente.get(URL, {'estado': 'OPERATIVO'}).json()], ['AP WiFi Sala B'])
        self.assertEqual([d['nombre'] for d in self.cliente.get(URL, {'busqueda': '192.168.20'}).json()], ['AP WiFi Sala B'])
        self.assertEqual([d['nombre'] for d in self.cliente.get(URL, {'busqueda': 'laborat'}).json()], ['Router-Demo'])

    def test_opciones_incluye_tipos_existentes(self):
        Dispositivo.objects.create(nombre='Impresora', tipo='Impresora de red')
        datos = self.cliente.get(URL + 'opciones/').json()
        self.assertIn('Impresora de red', datos['tipos'])
        self.assertNotIn('Impresora de red', datos['tiposRegistro'])
        self.assertEqual([e['valor'] for e in datos['estados']], ['OPERATIVO', 'EN_OBSERVACION', 'EN_MANTENIMIENTO'])

    def test_requiere_autenticacion(self):
        self.assertEqual(APIClient().get(URL).status_code, 401)
        self.assertEqual(APIClient().post(URL, {'nombre': 'X', 'tipo': 'Router'}, format='json').status_code, 401)


class PruebasEdicionDispositivos(BaseDispositivos):
    def test_editar_nombre_estado_ip_ubicacion_y_notas(self):
        creado = self.registrar().json()['data']
        respuesta = self.cliente.patch(f"{URL}{creado['id']}/", {
            'nombre': 'Router Cisco Piso 3', 'estado': 'EN_MANTENIMIENTO', 'ip': '192.168.10.50',
            'ubicacion': 'Piso 3 · Rack B', 'notas': 'Firmware 1.0.3',
        }, format='json')
        self.assertEqual(respuesta.status_code, 200, respuesta.content)
        datos = respuesta.json()['data']
        self.assertEqual((datos['nombre'], datos['estado'], datos['ip'], datos['ubicacion'], datos['notas']),
                         ('Router Cisco Piso 3', 'EN_MANTENIMIENTO', '192.168.10.50', 'Piso 3 · Rack B', 'Firmware 1.0.3'))
        self.assertEqual(datos['mac'], '00:1A:2B:3C:4D:10')
        self.assertEqual(datos['tipo'], 'Router')

    def test_mac_y_tipo_no_se_pueden_modificar(self):
        creado = self.registrar().json()['data']
        url = f"{URL}{creado['id']}/"
        self.assertEqual(self.cliente.patch(url, {'mac': '00:1A:2B:3C:4D:99'}, format='json').status_code, 400)
        self.assertEqual(self.cliente.patch(url, {'tipo': 'Switch'}, format='json').status_code, 400)
        # Reenviar el mismo valor (en otro formato) no es un cambio
        self.assertEqual(self.cliente.patch(url, {'mac': '00-1a-2b-3c-4d-10', 'estado': 'OPERATIVO'}, format='json').status_code, 200)
        self.assertEqual(DispositivoDetalle.objects.get().direccion_mac, '00:1A:2B:3C:4D:10')

    def test_rechaza_nombre_o_ip_de_otro_dispositivo(self):
        primero = self.registrar().json()['data']
        segundo = self.registrar(nombre='Switch Core', tipo='Switch', ip='192.168.10.12', mac='').json()['data']
        url = f"{URL}{segundo['id']}/"
        self.assertEqual(self.cliente.patch(url, {'nombre': primero['nombre'].upper()}, format='json').status_code, 400)
        self.assertEqual(self.cliente.patch(url, {'ip': primero['ip']}, format='json').status_code, 400)
        # Conservar su propio nombre e IP es válido
        self.assertEqual(self.cliente.patch(url, {'nombre': 'Switch Core', 'ip': '192.168.10.12'}, format='json').status_code, 200)

    def test_dispositivo_previo_recibe_detalle_al_editar(self):
        previo = Dispositivo.objects.create(nombre='Router-Demo', tipo='Router', ubicacion='Laboratorio')
        respuesta = self.cliente.patch(f"{URL}{previo.pk}/", {'estado': 'EN_OBSERVACION', 'ip': '10.0.0.1'}, format='json')
        self.assertEqual(respuesta.status_code, 200, respuesta.content)
        self.assertEqual(respuesta.json()['data']['estado'], 'EN_OBSERVACION')
        self.assertIsNone(respuesta.json()['data']['mac'])

    def test_no_permite_borrar_ni_reemplazar(self):
        creado = self.registrar().json()['data']
        self.assertEqual(self.cliente.delete(f"{URL}{creado['id']}/").status_code, 405)
        self.assertEqual(self.cliente.put(f"{URL}{creado['id']}/", {'nombre': 'X'}, format='json').status_code, 405)
        self.assertEqual(self.cliente.patch(f"{URL}999/", {'nombre': 'X'}, format='json').status_code, 404)
