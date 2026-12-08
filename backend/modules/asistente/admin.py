from django.contrib import admin

from modules.asistente.models import EjecucionAgente


@admin.register(EjecucionAgente)
class EjecucionAgenteAdmin(admin.ModelAdmin):
    list_display = ('id', 'fecha', 'usuario', 'ruta', 'estado', 'completa', 'aclaracion', 'llamadas', 'duracion_ms')
    list_filter = ('ruta', 'estado', 'completa', 'aclaracion')
    search_fields = ('pregunta', 'usuario')
    readonly_fields = [campo.name for campo in EjecucionAgente._meta.fields]
