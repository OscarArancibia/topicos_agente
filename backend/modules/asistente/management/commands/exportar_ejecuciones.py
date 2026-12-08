"""Exporta ejecuciones del asistente a JSON (evidencia reproducible de las pruebas).

    python manage.py exportar_ejecuciones --ids 1 2 3 --salida ../docs/agente/evidencias/ejecuciones.json
    python manage.py exportar_ejecuciones --ultimas 10
"""
import json
from pathlib import Path

from django.core.management.base import BaseCommand

from modules.asistente.models import EjecucionAgente


class Command(BaseCommand):
    help = 'Exporta ejecuciones del asistente (ruta, herramientas, resultados y errores) a JSON.'

    def add_arguments(self, parser):
        parser.add_argument('--ids', nargs='*', type=int, help='Ids de las ejecuciones a exportar.')
        parser.add_argument('--ultimas', type=int, default=20, help='Si no se dan ids: cuántas recientes.')
        parser.add_argument('--salida', help='Archivo de salida; si se omite, se imprime en consola.')

    def handle(self, *args, ids=None, ultimas=20, salida=None, **opciones):
        consulta = EjecucionAgente.objects.order_by('id')
        consulta = consulta.filter(pk__in=ids) if ids else consulta.order_by('-id')[:ultimas]
        datos = [
            {
                'id': e.pk, 'fecha': e.fecha.isoformat(), 'pregunta': e.pregunta, 'estado': e.estado,
                'ruta': e.ruta, 'tipo': e.tipo, 'confianza': e.confianza, 'clasificacion': e.clasificacion,
                'respuesta': e.respuesta, 'completa': e.completa, 'aclaracion': e.aclaracion,
                'llamadas': e.llamadas, 'costo_total': e.costo_total, 'duracion_ms': e.duracion_ms,
                'error': e.error, 'modelos': e.modelos, 'eventos': e.eventos,
            }
            for e in sorted(consulta, key=lambda e: e.pk)
        ]
        texto = json.dumps(datos, ensure_ascii=False, indent=2)
        if salida:
            ruta = Path(salida)
            ruta.parent.mkdir(parents=True, exist_ok=True)
            ruta.write_text(texto, encoding='utf-8')
            self.stdout.write(self.style.SUCCESS(f'{len(datos)} ejecuciones exportadas a {ruta}'))
        else:
            self.stdout.write(texto)
