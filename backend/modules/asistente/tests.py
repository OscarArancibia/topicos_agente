"""Pruebas del asistente con el cliente falso de agentes/ (ClienteGuion): sin red ni llave."""
from io import StringIO
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.core.management import call_command
from django.db import connection
from django.test import TransactionTestCase, override_settings
from rest_framework.test import APIClient

from modules.asistente.adaptador import ClasificadorDjango, RepositorioDjango
from modules.asistente.models import EjecucionAgente
from modules.asistente.api import views  # deja agentes/ en sys.path
from modules.autenticacion.domain.models import AuditLog as AuditoriaNegocio, UserProfile
from modules.logs.models import AuditLog
from modules.tickets.domain.models import Dispositivo, Ticket, Usuario

from agentes.asistente_consultas.agente import INDICACION_ACLARAR, RESPUESTA_SERVICIO_NO_DISPONIBLE, Decision
from agentes.asistente_consultas.router import Ruta
from agentes.comun.cliente import RespuestaRechazada
from agentes.comun.pruebas import ClienteGuion, respuesta_herramienta, respuesta_texto

URL = '/api/v1/asistente/consultar/'
CREAR_CLIENTE = 'modules.asistente.api.views.crear_cliente'


class BaseAsistente(TransactionTestCase):
    def setUp(self):
        # Las tablas de negocio (managed=False) se crean con el comando del proyecto.
        call_command('preparar_base', stdout=StringIO())
        usuario = get_user_model().objects.create_user(username='consultas', password='clave-de-prueba')
        UserProfile.objects.create(user=usuario, role='OPERATOR')
        self.usuario = usuario
        self.cliente = APIClient()
        self.cliente.force_authenticate(usuario)
        router = Dispositivo.objects.create(nombre='Router Piso 2', tipo='Router', ubicacion='Piso 2')
        Ticket.objects.create(titulo='Sin enlace', descripcion='No hay internet', dispositivo=router,
                              estado='PENDIENTE_DIAGNOSTICO')
        Ticket.objects.create(titulo='Lentitud', descripcion='Va lento', dispositivo=router, estado='RESUELTO')

    def tearDown(self):
        # El runner no elimina tablas con managed=False.
        with connection.schema_editor() as editor:
            for modelo in [Ticket, Dispositivo, Usuario, AuditoriaNegocio]:
                editor.delete_model(modelo)

    def consultar(self, pregunta, cliente_llm=None):
        with mock.patch(CREAR_CLIENTE, return_value=cliente_llm) as crear:
            respuesta = self.cliente.post(URL, {'pregunta': pregunta}, format='json')
        return respuesta, crear


class PruebasConsultaAsistente(BaseAsistente):
    def test_pregunta_vacia_devuelve_400_sin_llamar_al_modelo(self):
        for pregunta in ['', '   ']:
            respuesta, crear = self.consultar(pregunta)
            self.assertEqual(respuesta.status_code, 400)
            self.assertEqual(respuesta.json()['error']['code'], 'PREGUNTA_VACIA')
            crear.assert_not_called()
        self.assertEqual(self.cliente.post(URL, {}, format='json').status_code, 400)

    def test_requiere_autenticacion(self):
        self.assertEqual(APIClient().post(URL, {'pregunta': 'hola'}, format='json').status_code, 401)

    def test_respuesta_normal_con_datos_reales(self):
        cliente_llm = ClienteGuion([
            Ruta(tipo='tickets', confianza=0.92, motivo='tickets pendientes'),
            respuesta_herramienta('contar_tickets', {'estado': 'PENDIENTE_DIAGNOSTICO', 'ubicacion': 'piso 2'}),
            respuesta_texto('Hay **1 ticket pendiente** en el Piso 2.'),
        ])
        respuesta, _ = self.consultar('¿Cuántos tickets pendientes hay en el piso 2?', cliente_llm)

        self.assertEqual(respuesta.status_code, 200, respuesta.content)
        cuerpo = respuesta.json()
        self.assertTrue(cuerpo['success'])
        self.assertEqual(set(cuerpo['data']), {'pregunta', 'tipo', 'respuesta', 'completa', 'aclaracion',
                                               'llamadas', 'costo_total', 'ruta', 'confianza',
                                               'clasificacion', 'registro', 'llamadas_omitidas'})
        self.assertEqual(cuerpo['data']['llamadas_omitidas'], 0)
        self.assertEqual(cuerpo['data']['ruta'], 'consulta')
        self.assertEqual(cuerpo['data']['tipo'], 'tickets')
        self.assertTrue(cuerpo['data']['completa'])
        self.assertFalse(cuerpo['data']['aclaracion'])
        self.assertEqual(cuerpo['data']['llamadas'], 3)
        self.assertIn('1 ticket pendiente', cuerpo['data']['respuesta'])
        self.assertEqual(cuerpo['meta']['confianza'], 0.92)
        self.assertEqual(cuerpo['meta']['herramientas'], ['contar_tickets'])
        # La ejecución quedó registrada con la ruta, la herramienta, sus argumentos y el resultado.
        ejecucion = EjecucionAgente.objects.get(pk=cuerpo['meta']['ejecucion_id'])
        self.assertEqual((ejecucion.estado, ejecucion.ruta, ejecucion.usuario), ('OK', 'consulta', 'consultas'))
        herramienta = next(e for e in ejecucion.eventos if e['evento'] == 'herramienta')
        self.assertEqual(herramienta['argumentos']['estado'], 'PENDIENTE_DIAGNOSTICO')
        self.assertIn('"cantidad": 1', next(e for e in ejecucion.eventos if e['evento'] == 'resultado')['texto'])
        # El ORM contó 1: el resultado de la herramienta volvió al modelo en el último turno.
        resultado = cliente_llm.llamadas[-1]['mensajes'][-1].parts[0].function_response.response
        self.assertIn('"cantidad": 1', resultado['output'])

    def test_pregunta_ambigua_pide_aclaracion(self):
        cliente_llm = ClienteGuion([Ruta(tipo='general', confianza=0.3, motivo='sin tema claro')])
        respuesta, _ = self.consultar('tengo un problema', cliente_llm)

        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.json()['data']
        self.assertTrue(datos['aclaracion'])
        self.assertFalse(datos['completa'])
        self.assertEqual(datos['respuesta'], INDICACION_ACLARAR)
        self.assertEqual(respuesta.json()['meta']['herramientas'], [])

    def test_error_del_modelo_devuelve_502(self):
        for error in [RespuestaRechazada('bloqueada'), ConnectionError('sin red')]:
            def fallar(tipo, mensajes, opciones, error=error):
                raise error

            respuesta, _ = self.consultar('¿Cuántos tickets hay?', ClienteGuion(responder=fallar))
            self.assertEqual(respuesta.status_code, 502)
            cuerpo = respuesta.json()
            self.assertFalse(cuerpo['success'])
            self.assertEqual(cuerpo['error']['code'], 'MODELO_NO_DISPONIBLE')
            self.assertNotIn('bloqueada', str(cuerpo))
            # El fallo también queda registrado, sin el texto del error.
            ejecucion = EjecucionAgente.objects.get(pk=cuerpo['meta']['ejecucion_id'])
            self.assertEqual(ejecucion.estado, 'ERROR_MODELO')
            self.assertNotIn('bloqueada', ejecucion.error)

    def test_cuota_agotada_devuelve_502_con_mensaje_claro(self):
        from google.genai import errors

        def agotada(tipo, mensajes, opciones):
            raise errors.ClientError(429, {'error': {'code': 429, 'status': 'RESOURCE_EXHAUSTED', 'message': 'quota'}})

        respuesta, _ = self.consultar('¿Cuántos tickets hay?', ClienteGuion(responder=agotada))
        self.assertEqual(respuesta.status_code, 502)
        self.assertEqual(respuesta.json()['error']['code'], 'CUOTA_AGOTADA')

    def test_sin_llave_devuelve_503(self):
        with mock.patch(CREAR_CLIENTE, side_effect=views.AsistenteNoConfigurado()):
            respuesta = self.cliente.post(URL, {'pregunta': 'hola'}, format='json')
        self.assertEqual(respuesta.status_code, 503)


class PruebasAdaptador(BaseAsistente):
    def test_traduce_valores_para_el_agente(self):
        admin = get_user_model().objects.create_user(username='admin-logs', password='clave-de-prueba')
        UserProfile.objects.create(user=admin, role='ADMIN')
        repo = RepositorioDjango(admin)
        self.assertEqual(repo.contar_tickets('PENDIENTE_DIAGNOSTICO', None, None, None), 1)
        self.assertEqual(repo.contar_tickets(None, 'Piso 9', None, None), 0)
        self.assertEqual(repo.listar_dispositivos('piso 2', 'router')[0]['nombre'], 'Router Piso 2')

        tickets = repo.tickets_de_dispositivo('router piso 2')
        self.assertEqual({t['estado'] for t in tickets}, {'PENDIENTE_DIAGNOSTICO', 'RESUELTO'})
        self.assertIsInstance(tickets[0]['fecha_creacion'], str)
        self.assertEqual(repo.tickets_de_dispositivo('No existe'), [])

        AuditLog.objects.create(method='GET', path='/api/v1/tickets', status_code=404, severity='WARN')
        logs = repo.consultar_logs('/api/v1/tickets', 'WARNING', None, None)
        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0]['severity'], 'WARNING')
        self.assertIsInstance(logs[0]['timestamp'], str)

    def test_no_escribe_en_la_base(self):
        antes = (Ticket.objects.count(), Dispositivo.objects.count())
        repo = RepositorioDjango()
        repo.contar_tickets(None, None, None, None)
        repo.listar_dispositivos(None, None)
        repo.tickets_de_dispositivo('Router Piso 2')
        self.assertEqual((Ticket.objects.count(), Dispositivo.objects.count()), antes)


class PruebasIncidencias(BaseAsistente):
    """La ruta de incidencias con el clasificador REAL del primer parcial (artifacts/pipeline.joblib)."""

    def test_incidencia_usa_el_modelo_del_primer_parcial(self):
        cliente_llm = ClienteGuion([
            Ruta(tipo='incidencia', confianza=0.9, motivo='falla de red'),
            Decision(accion='responder', motivo='síntoma claro', pregunta_al_usuario=''),
            respuesta_texto('## Respuesta\nSe detectó una falla; sigue el procedimiento.'),
        ])
        texto = 'Los equipos del laboratorio no obtienen direccion IP del servidor DHCP'
        respuesta, _ = self.consultar(texto, cliente_llm)

        self.assertEqual(respuesta.status_code, 200, respuesta.content)
        datos = respuesta.json()['data']
        self.assertEqual(datos['ruta'], 'incidencia')
        # El resultado es el del modelo real: el mismo que da el adaptador del módulo NLP.
        esperado = ClasificadorDjango().clasificar_incidencia(texto)
        self.assertEqual(datos['clasificacion']['categoria'], esperado['categoria'])
        self.assertEqual(datos['clasificacion']['probabilidad'], esperado['probabilidad'])
        self.assertIn(datos['clasificacion']['relevancia']['nivel'], {'adecuada', 'baja_confianza', 'sin_relacion'})
        # La categoría real entró a la decisión del modelo.
        self.assertIn(esperado['categoria'], cliente_llm.llamadas[1]['mensajes'])
        self.assertIn('clasificar_incidencia', respuesta.json()['meta']['herramientas'])

    @override_settings(NLP_PIPELINE_PATH='C:/no-existe/pipeline.joblib')
    def test_fallo_del_servicio_de_prediccion(self):
        cliente_llm = ClienteGuion([Ruta(tipo='incidencia', confianza=0.9, motivo='falla de red')])
        respuesta, _ = self.consultar('No hay internet en el laboratorio', cliente_llm)

        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.json()['data']
        self.assertEqual(datos['ruta'], 'servicio_no_disponible')
        self.assertEqual(datos['respuesta'], RESPUESTA_SERVICIO_NO_DISPONIBLE)
        self.assertFalse(datos['completa'])
        ejecucion = EjecucionAgente.objects.get(pk=respuesta.json()['meta']['ejecucion_id'])
        self.assertTrue(any(e['evento'] == 'error_herramienta' for e in ejecucion.eventos))

    def test_fuera_de_alcance(self):
        cliente_llm = ClienteGuion([Ruta(tipo='fuera_de_alcance', confianza=0.95, motivo='receta')])
        respuesta, _ = self.consultar('Dame una receta de pan', cliente_llm)
        self.assertEqual(respuesta.json()['data']['ruta'], 'fuera_de_alcance')
        self.assertEqual(respuesta.json()['meta']['herramientas'], [])


class PruebasEjecuciones(BaseAsistente):
    def test_lista_solo_las_propias_y_el_admin_ve_todas(self):
        EjecucionAgente.objects.create(usuario='otro', pregunta='ajena', ruta='consulta')
        self.consultar('hola', ClienteGuion([Ruta(tipo='general', confianza=0.9, motivo='saludo')]))

        propias = self.cliente.get('/api/v1/asistente/ejecuciones/').json()['data']
        self.assertEqual([e['pregunta'] for e in propias], ['hola'])
        detalle = self.cliente.get(f"/api/v1/asistente/ejecuciones/{propias[0]['id']}/").json()['data']
        self.assertEqual(detalle['ruta'], 'general')
        self.assertTrue(any(e['evento'] == 'ruta' for e in detalle['eventos']))
        ajena = EjecucionAgente.objects.get(usuario='otro')
        self.assertEqual(self.cliente.get(f'/api/v1/asistente/ejecuciones/{ajena.pk}/').status_code, 404)

        admin = get_user_model().objects.create_superuser('jefe', password='clave-de-prueba')
        cliente_admin = APIClient()
        cliente_admin.force_authenticate(admin)
        self.assertEqual(len(cliente_admin.get('/api/v1/asistente/ejecuciones/').json()['data']), 2)


class PruebasAccesoLogs(BaseAsistente):
    """consultar_logs queda tan restringida como /api/v1/logs/ (IsAdminRole)."""

    PREGUNTA_LOGS = '¿Qué errores hubo en /api/v1/tickets?'

    def setUp(self):
        super().setUp()
        AuditLog.objects.create(method='GET', path='/api/v1/tickets', status_code=500, severity='ERROR',
                                user_identifier='usuario-secreto', ip_address='10.9.8.7',
                                message='mensaje-de-auditoria-secreto')
        admin = get_user_model().objects.create_user(username='jefa', password='clave-de-prueba')
        UserProfile.objects.create(user=admin, role='ADMIN')
        self.admin = admin
        self.cliente_admin = APIClient()
        self.cliente_admin.force_authenticate(admin)

    def consultar_como(self, cliente_api, pregunta, cliente_llm):
        with mock.patch(CREAR_CLIENTE, return_value=cliente_llm):
            return cliente_api.post(URL, {'pregunta': pregunta}, format='json')

    @staticmethod
    def herramientas_ofrecidas(cliente_llm):
        """Nombres de las herramientas que el agente declaró al modelo en la primera llamada ReAct."""
        llamada = next(ll for ll in cliente_llm.llamadas if ll.get('herramientas'))
        return {h['name'] for h in llamada['herramientas']}

    def test_admin_tiene_consultar_logs_y_recibe_registros(self):
        cliente_llm = ClienteGuion([
            Ruta(tipo='accesos', confianza=0.9, motivo='errores en una ruta'),
            respuesta_herramienta('consultar_logs', {'ruta': '/api/v1/tickets', 'severidad': 'ERROR'}),
            respuesta_texto('Hubo **1 error** en /api/v1/tickets.'),
        ])
        respuesta = self.consultar_como(self.cliente_admin, self.PREGUNTA_LOGS, cliente_llm)

        self.assertEqual(respuesta.status_code, 200, respuesta.content)
        self.assertIn('consultar_logs', self.herramientas_ofrecidas(cliente_llm))
        self.assertEqual(respuesta.json()['meta']['herramientas'], ['consultar_logs'])
        resultado = cliente_llm.llamadas[-1]['mensajes'][-1].parts[0].function_response.response
        self.assertIn('output', resultado)
        self.assertIn('usuario-secreto', resultado['output'])
        self.assertIn('mensaje-de-auditoria-secreto', resultado['output'])

        disponibles = self.cliente_admin.get('/api/v1/asistente/herramientas/').json()['data']
        self.assertIn('consultar_logs', disponibles)

    def test_no_admin_que_pide_logs_no_recibe_registros(self):
        # El modelo intenta la herramienta aunque no se le ofreció: debe recibir un error controlado.
        cliente_llm = ClienteGuion([
            Ruta(tipo='accesos', confianza=0.9, motivo='errores en una ruta'),
            respuesta_herramienta('consultar_logs', {'ruta': '/api/v1/tickets'}),
            respuesta_texto('Esa consulta está reservada a administradores.'),
        ])
        respuesta = self.consultar_como(self.cliente, self.PREGUNTA_LOGS, cliente_llm)

        self.assertEqual(respuesta.status_code, 200, respuesta.content)
        self.assertNotIn('consultar_logs', self.herramientas_ofrecidas(cliente_llm))
        resultado = cliente_llm.llamadas[-1]['mensajes'][-1].parts[0].function_response.response
        self.assertIn('error', resultado)
        self.assertNotIn('output', resultado)
        self.assertIn('no existe', resultado['error'])

        # Nada del registro de auditoría sale en la respuesta, en lo que vio el modelo ni en la ejecución guardada.
        cuerpo = respuesta.content.decode()
        visto_por_modelo = str(cliente_llm.llamadas)
        ejecucion = EjecucionAgente.objects.get(pk=respuesta.json()['meta']['ejecucion_id'])
        guardado = f'{ejecucion.respuesta} {ejecucion.eventos}'
        for secreto in ['usuario-secreto', '10.9.8.7', 'mensaje-de-auditoria-secreto']:
            self.assertNotIn(secreto, cuerpo)
            self.assertNotIn(secreto, visto_por_modelo)
            self.assertNotIn(secreto, guardado)

        disponibles = self.cliente.get('/api/v1/asistente/herramientas/').json()['data']
        self.assertNotIn('consultar_logs', disponibles)
        self.assertTrue({'contar_tickets', 'listar_dispositivos', 'tickets_de_dispositivo'} <= set(disponibles))

    def test_no_admin_sigue_consultando_tickets(self):
        cliente_llm = ClienteGuion([
            Ruta(tipo='tickets', confianza=0.9, motivo='historial de un equipo'),
            respuesta_herramienta('tickets_de_dispositivo', {'nombre_dispositivo': 'Router Piso 2'}),
            respuesta_texto('El Router Piso 2 tiene **2 tickets**.'),
        ])
        respuesta = self.consultar_como(self.cliente, '¿Qué tickets tiene el Router Piso 2?', cliente_llm)

        self.assertEqual(respuesta.status_code, 200, respuesta.content)
        self.assertEqual(respuesta.json()['meta']['herramientas'], ['tickets_de_dispositivo'])
        resultado = cliente_llm.llamadas[-1]['mensajes'][-1].parts[0].function_response.response
        self.assertIn('Sin enlace', resultado['output'])
        self.assertIn('Lentitud', resultado['output'])

    def test_adaptador_rechaza_logs_sin_usuario_admin(self):
        for usuario in [self.usuario, None]:
            with self.assertRaises(PermissionDenied):
                RepositorioDjango(usuario).consultar_logs(None, None, None, None)
        self.assertEqual(len(RepositorioDjango(self.admin).consultar_logs(None, None, None, None)), 1)


class PruebasAclaracion(BaseAsistente):
    """Respuesta a una aclaración: el backend combina la pregunta original con el tema elegido."""

    @staticmethod
    def texto_recibido_por_el_enrutador(cliente_llm):
        return cliente_llm.llamadas[0]['mensajes']

    def test_formato_del_texto_combinado(self):
        self.assertEqual(views.combinar_aclaracion('tengo un problema', 'tickets'),
                         'Pregunta original: tengo un problema. Tema elegido por el usuario: tickets.')

    def test_aclaracion_valida_llega_combinada_al_agente(self):
        cliente_llm = ClienteGuion([
            Ruta(tipo='tickets', confianza=0.9, motivo='tema elegido: tickets'),
            respuesta_herramienta('contar_tickets', {'estado': 'PENDIENTE_DIAGNOSTICO'}),
            respuesta_texto('Hay **1 ticket pendiente**.'),
        ])
        with mock.patch(CREAR_CLIENTE, return_value=cliente_llm):
            respuesta = self.cliente.post(URL, {'pregunta': 'tengo un problema', 'aclaracion': 'Tickets'},
                                          format='json')

        self.assertEqual(respuesta.status_code, 200, respuesta.content)
        esperado = 'Pregunta original: tengo un problema. Tema elegido por el usuario: tickets.'
        self.assertIn(esperado, self.texto_recibido_por_el_enrutador(cliente_llm))
        # El agente ReAct también recibe el texto combinado como pregunta.
        self.assertEqual(cliente_llm.llamadas[1]['mensajes'][0].parts[0].text, esperado)
        self.assertEqual(respuesta.json()['data']['pregunta'], esperado)
        ejecucion = EjecucionAgente.objects.get(pk=respuesta.json()['meta']['ejecucion_id'])
        self.assertEqual(ejecucion.pregunta, esperado)

    def test_aclaracion_invalida_devuelve_400(self):
        for aclaracion in ['estado_accesos', 'muéstrame todo', '', 5, ['tickets']]:
            respuesta, crear = self.consultar_con(aclaracion)
            self.assertEqual(respuesta.status_code, 400, aclaracion)
            self.assertEqual(respuesta.json()['error']['code'], 'ACLARACION_INVALIDA')
            crear.assert_not_called()

    def test_consulta_normal_sin_aclaracion_no_cambia(self):
        cliente_llm = ClienteGuion([Ruta(tipo='general', confianza=0.9, motivo='saludo')])
        respuesta, _ = self.consultar('hola', cliente_llm)
        self.assertEqual(respuesta.status_code, 200)
        enviado = self.texto_recibido_por_el_enrutador(cliente_llm)
        self.assertTrue(enviado.endswith('\nhola'), enviado)
        self.assertNotIn('Tema elegido', enviado)
        self.assertEqual(respuesta.json()['data']['pregunta'], 'hola')

    def test_pregunta_vacia_con_aclaracion_devuelve_400(self):
        for pregunta in ['', '   ']:
            with mock.patch(CREAR_CLIENTE) as crear:
                respuesta = self.cliente.post(URL, {'pregunta': pregunta, 'aclaracion': 'tickets'}, format='json')
            self.assertEqual(respuesta.status_code, 400)
            self.assertEqual(respuesta.json()['error']['code'], 'PREGUNTA_VACIA')
            crear.assert_not_called()

    def consultar_con(self, aclaracion):
        with mock.patch(CREAR_CLIENTE) as crear:
            respuesta = self.cliente.post(URL, {'pregunta': 'tengo un problema', 'aclaracion': aclaracion},
                                          format='json')
        return respuesta, crear
