from rest_framework import serializers
import re
from modules.tickets.domain.models import (
    Dispositivo, DispositivoDetalle, DispositivoEstado, Ticket, TIPOS_DISPOSITIVO, Usuario,
)

DESCRIPCION_MIN = 10
DESCRIPCION_MAX = 2000

MAC_PATRON = re.compile(r'^[0-9A-F]{2}([:-]?)[0-9A-F]{2}(\1[0-9A-F]{2}){4}$')


def _detalle(dispositivo):
    """Detalle de inventario o None para dispositivos registrados antes de existir la tabla."""
    try:
        return dispositivo.detalle
    except DispositivoDetalle.DoesNotExist:
        return None


class DispositivoSerializer(serializers.ModelSerializer):
    """Lectura del catálogo: datos base más el detalle de inventario si existe."""
    ip = serializers.SerializerMethodField()
    mac = serializers.SerializerMethodField()
    estado = serializers.SerializerMethodField()
    notas = serializers.SerializerMethodField()
    fechaRegistro = serializers.SerializerMethodField()

    class Meta:
        model = Dispositivo
        fields = ['id', 'nombre', 'tipo', 'ubicacion', 'ip', 'mac', 'estado', 'notas', 'fechaRegistro']

    def get_ip(self, obj):
        detalle = _detalle(obj)
        return detalle.direccion_ip if detalle else None

    def get_mac(self, obj):
        detalle = _detalle(obj)
        return detalle.direccion_mac if detalle else None

    def get_estado(self, obj):
        detalle = _detalle(obj)
        return detalle.estado if detalle else None

    def get_notas(self, obj):
        detalle = _detalle(obj)
        return detalle.notas if detalle else ''

    def get_fechaRegistro(self, obj):
        detalle = _detalle(obj)
        return serializers.DateTimeField().to_representation(detalle.fecha_registro) if detalle else None


class RegistroDispositivoSerializer(serializers.Serializer):
    """Entrada del alta de un dispositivo desde el inventario."""
    nombre = serializers.CharField(max_length=100, trim_whitespace=True)
    tipo = serializers.ChoiceField(choices=TIPOS_DISPOSITIVO)
    estado = serializers.ChoiceField(choices=DispositivoEstado.choices, default=DispositivoEstado.OPERATIVO)
    ip = serializers.IPAddressField(required=False, allow_null=True, allow_blank=True)
    mac = serializers.CharField(required=False, allow_null=True, allow_blank=True, max_length=17)
    ubicacion = serializers.CharField(required=False, allow_null=True, allow_blank=True, max_length=100)
    notas = serializers.CharField(required=False, allow_blank=True, max_length=1000, default='')

    def validate_nombre(self, value: str) -> str:
        if Dispositivo.objects.filter(nombre__iexact=value).exists():
            raise serializers.ValidationError('Ya existe un dispositivo con ese nombre.')
        return value

    def validate_ip(self, value):
        if not value:
            return None
        if DispositivoDetalle.objects.filter(direccion_ip=value).exists():
            raise serializers.ValidationError('La dirección IP ya está asignada a otro dispositivo.')
        return value

    def validate_mac(self, value):
        if not value or not value.strip():
            return None
        limpio = value.strip().upper()
        if not MAC_PATRON.match(limpio):
            raise serializers.ValidationError('Formato de MAC inválido. Usa 00:1A:2B:3C:4D:5E.')
        hexadecimal = re.sub(r'[^0-9A-F]', '', limpio)
        normalizada = ':'.join(hexadecimal[i:i + 2] for i in range(0, 12, 2))
        if DispositivoDetalle.objects.filter(direccion_mac=normalizada).exists():
            raise serializers.ValidationError('La dirección MAC ya está registrada en otro dispositivo.')
        return normalizada

    def validate_ubicacion(self, value):
        return value.strip() or None if value else None

    def validate_notas(self, value: str) -> str:
        return value.strip()

class EdicionDispositivoSerializer(serializers.Serializer):
    """
    Edición parcial de un dispositivo. Editables: nombre, estado, IP, ubicación y notas.
    La MAC identifica el hardware y el tipo clasifica el equipo: no se pueden cambiar.
    """
    CAMPOS_FIJOS = {'mac': 'La dirección MAC no se puede modificar.', 'tipo': 'El tipo de equipo no se puede modificar.'}

    nombre = serializers.CharField(max_length=100, trim_whitespace=True, required=False)
    estado = serializers.ChoiceField(choices=DispositivoEstado.choices, required=False)
    ip = serializers.IPAddressField(required=False, allow_null=True, allow_blank=True)
    ubicacion = serializers.CharField(required=False, allow_null=True, allow_blank=True, max_length=100)
    notas = serializers.CharField(required=False, allow_blank=True, max_length=1000)

    def to_internal_value(self, data):
        actual = self.instance
        errores = {}
        for campo, mensaje in self.CAMPOS_FIJOS.items():
            if campo in data:
                valor_actual = (actual.tipo if campo == 'tipo' else getattr(_detalle(actual), 'direccion_mac', None)) if actual else None
                enviado = data[campo]
                if campo == 'mac' and enviado:
                    enviado = ':'.join(re.findall('..', re.sub(r'[^0-9A-Fa-f]', '', str(enviado)).upper()))
                if (enviado or None) != (valor_actual or None):
                    errores[campo] = [mensaje]
        if errores:
            raise serializers.ValidationError(errores)
        return super().to_internal_value(data)

    def validate_nombre(self, value: str) -> str:
        if Dispositivo.objects.filter(nombre__iexact=value).exclude(pk=self.instance.pk).exists():
            raise serializers.ValidationError('Ya existe un dispositivo con ese nombre.')
        return value

    def validate_ip(self, value):
        if not value:
            return None
        if DispositivoDetalle.objects.filter(direccion_ip=value).exclude(dispositivo_id=self.instance.pk).exists():
            raise serializers.ValidationError('La dirección IP ya está asignada a otro dispositivo.')
        return value

    def validate_ubicacion(self, value):
        return value.strip() or None if value else None

    def validate_notas(self, value: str) -> str:
        return value.strip()


class TicketSerializer(serializers.ModelSerializer):
    dispositivoId = serializers.PrimaryKeyRelatedField(source='dispositivo', queryset=Dispositivo.objects.all())
    # Opcional: si no se envía, se usa el usuario autenticado (ver TicketListCreateView)
    usuarioId = serializers.PrimaryKeyRelatedField(source='usuario', queryset=Usuario.objects.all(), required=False)
    dispositivoNombre = serializers.CharField(source='dispositivo.nombre', read_only=True, default=None)
    usuarioNombre = serializers.CharField(source='usuario.username', read_only=True, default=None)
    fechaCreacion = serializers.DateTimeField(source='fecha_creacion', read_only=True)
    # Diagnóstico de ML: lo asigna la inferencia, no el cliente
    categoria = serializers.CharField(source='categoria_predecida', read_only=True)
    probabilidad = serializers.DecimalField(max_digits=4, decimal_places=3, coerce_to_string=False, read_only=True)
    tiempoInferenciaMs = serializers.IntegerField(source='tiempo_inferencia_ms', read_only=True)

    class Meta:
        model = Ticket
        fields = [
            'id', 'titulo', 'descripcion', 'dispositivoId', 'dispositivoNombre', 'usuarioId', 'usuarioNombre',
            'estado', 'categoria', 'probabilidad', 'prioridad', 'tiempoInferenciaMs', 'fechaCreacion',
        ]
        read_only_fields = ['id', 'estado', 'prioridad']

    def validate_descripcion(self, value: str) -> str:
        longitud = len(value.strip())
        if longitud < DESCRIPCION_MIN or longitud > DESCRIPCION_MAX:
            raise serializers.ValidationError(
                f"La descripción debe tener entre {DESCRIPCION_MIN} y {DESCRIPCION_MAX} caracteres (actual: {longitud})."
            )
        return value.strip()
