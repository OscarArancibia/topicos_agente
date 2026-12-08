"""Registro persistente de cada ejecución del asistente (para reproducir la demostración)."""
from django.db import models


class EjecucionAgente(models.Model):
    """Una pregunta atendida: ruta elegida, herramientas con sus resultados, errores y costo."""

    class Estado(models.TextChoices):
        OK = 'OK', 'Respondida'
        ERROR_MODELO = 'ERROR_MODELO', 'Falló el modelo de lenguaje'
        SIN_CONFIGURAR = 'SIN_CONFIGURAR', 'Asistente sin configurar'

    fecha = models.DateTimeField(auto_now_add=True, db_index=True)
    usuario = models.CharField(max_length=150, db_index=True)
    pregunta = models.TextField()
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.OK)
    ruta = models.CharField(max_length=30, blank=True, default='')
    tipo = models.CharField(max_length=30, blank=True, default='')
    confianza = models.FloatField(null=True, blank=True)
    clasificacion = models.JSONField(null=True, blank=True)
    respuesta = models.TextField(blank=True, default='')
    completa = models.BooleanField(default=False)
    aclaracion = models.BooleanField(default=False)
    llamadas = models.PositiveIntegerField(default=0)
    costo_total = models.FloatField(default=0.0)
    duracion_ms = models.PositiveIntegerField(default=0)
    error = models.CharField(max_length=200, blank=True, default='')
    modelos = models.JSONField(default=dict, blank=True)  # {"modelo": ..., "modelo_rapido": ...}
    eventos = models.JSONField(default=list, blank=True)

    class Meta:
        db_table = 'asistente_ejecuciones'
        ordering = ['-fecha', '-id']

    def __str__(self):
        return f'#{self.pk} {self.ruta or self.estado} · {self.pregunta[:40]}'
